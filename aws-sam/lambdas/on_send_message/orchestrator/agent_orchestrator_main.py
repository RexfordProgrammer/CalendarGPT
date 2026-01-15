'''Orchestrator for Bedrock Converse loop with Parallel Tool Execution'''
import os
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import boto3
import botocore

from .db_tools import (
    build_history_messages, 
    save_assistant_message, 
    append_message_entry_to_db
)
from .pydantic_types.pydantic_models import (
    ConversePayload, 
    ConverseResponse, 
    Message,
    ToolUse, 
    FullToolSpec, 
    ToolConfig,
    ToolSpecsBundle,
    ToolResultContentBlock,
    ToolResult,
    TextContentBlock
)
from .tools import tool_specs, output_tool_specs, dispatch
from .emitter import Emitter
from .system_prompt_builder import build_system_prompt

# Standard AWS setup
bedrock = boto3.client(
    "bedrock-runtime",
    region_name=os.getenv("AWS_REGION", "us-east-1"),
    config=botocore.config.Config(connect_timeout=5, read_timeout=15),
)

MAX_TURNS = int(os.getenv("MAX_TURNS", "5"))

def call_orchestrator(connection_id: str, apigw, debug=True, user_id="rex") -> None:
    """
    Orchestrates the conversation loop. 
    Handles parallel tool calls and ensures conversational state is preserved.
    """
    emitter = Emitter(apigw, connection_id, debug)
    
    # 1. Load context and specs
    history: List[Message] = build_history_messages(connection_id)
    tool_specs_list: List[FullToolSpec] = tool_specs()
    # print ("\n\nTools specs list", tool_specs_list)
    tool_info_blocks: ToolSpecsBundle = output_tool_specs()
    # print ("\n\noutput tools specs", tool_info_blocks)

    tool_config: ToolConfig = tool_info_blocks.tool_config

    for turn in range(MAX_TURNS):
        emitter.debug_emit(f"Turn {turn + 1} Logic Start", f"History items: {len(history)}")
        
        # Build fresh system prompt (handles turn-based logic and date context)
        system_prompt = build_system_prompt(tool_specs_list, turn, MAX_TURNS) 
        
        payload = ConversePayload(
            modelId="amazon.nova-lite-v1:0",
            # modelId="ai21.jamba-1-5-large-v1:0",
            system=[system_prompt],
            messages=history,
            inferenceConfig={"temperature": 0.4, "maxTokens": 2048},
            toolConfig=tool_config
        )

        try:
            # Call Bedrock
            resp = bedrock.converse(**payload.to_api_dict())
            response = ConverseResponse.model_validate(resp)
        except Exception as e:
            emitter.emit(f"⚠️ Model call failed: {str(e)}")
            break

        # 2. Process Assistant Output
        assistant_msg = response.output.message
        tool_uses: List[ToolUse] = response.get_tool_uses()
        
        # Save Assistant Message immediately to maintain turn order
        history.append(assistant_msg)
        save_assistant_message(connection_id, response) 
        
        # Emit text to user if present (Latency Masking)
        combined_text = response.get_text_no_thinking().strip()
        if combined_text:
            emitter.emit(combined_text)

        # 3. Check for completion
        # If no tools were called and the model is done, exit loop
        if not tool_uses and response.stopReason == 'end_turn':
            emitter.debug_emit("Flow Complete", "No further tools requested.")
            break

        # 4. Parallel Tool Execution Phase
        emitter.debug_emit("[TOOL USE BLOCKS]",tool_uses)
        if tool_uses:
            tool_result_blocks: List[ToolResultContentBlock] = []
            
            with ThreadPoolExecutor(max_workers=10) as executor:
                # Map futures to tool IDs to handle failures gracefully
                # Bedrock requires a ToolResult for EVERY ToolUse ID emitted
                future_to_tool_id = {
                    executor.submit(
                        dispatch, 
                        tu.name, connection_id, tu.input, tu.toolUseId, 
                        bedrock, debug, user_id, emitter
                    ): tu.toolUseId for tu in tool_uses
                }

                for future in as_completed(future_to_tool_id):
                    t_id = future_to_tool_id[future]
                    try:
                        result_block = future.result()
                        tool_result_blocks.append(result_block)
                    except Exception as e:
                        # Fallback: Send error back to model so it doesn't crash the conversation
                        error_fallback = ToolResultContentBlock(
                            toolResult=ToolResult(
                                toolUseId=t_id,
                                content=[TextContentBlock(text=f"Tool Error: {str(e)}")]
                            )
                        )
                        tool_result_blocks.append(error_fallback)
                        emitter.debug_emit(f"Tool {t_id} Exception", str(e))

            # 5. Feed Results back as a NEW User message
            if tool_result_blocks:
                # Construct the "User" message containing all parallel tool results
                user_tool_result_entry = Message(role="user", content=tool_result_blocks)
                emitter.debug_emit("Tool entries: ", user_tool_result_entry)
                # Update DB and local history for the next iteration of the loop
                append_message_entry_to_db(connection_id, user_tool_result_entry)
                history.append(user_tool_result_entry)
                
                # emitter.debug_emit("Parallel Results Injected", f"Count: {len(tool_result_blocks)}")
                # The loop continues to the next 'turn', sending these results back to Jamba