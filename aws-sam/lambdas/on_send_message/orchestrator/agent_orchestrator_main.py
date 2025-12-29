'''Caller of Bedrock converse loop'''
import os
from typing import List
from concurrent.futures import ThreadPoolExecutor, as_completed
import boto3
import botocore


#TODO ADD A PART WHERE THIS SHOOTS THE HISTROY TEXT AT THE FRONTED VIA A DIFFERENT EMITTER SO IT 
# CAN BE VISIBLE only when wanted 
from .db_tools import (build_history_messages, save_assistant_message, append_message_entry_to_db)

from .pydantic_types.pydantic_models import (ConversePayload, ConverseResponse, Message,
                                             ToolUse,FullToolSpec, ToolConfig,
                                                 ToolSpecsBundle,TextContentBlock,
                                                 ToolResultContentBlock)
from .tools import tool_specs, output_tool_specs, dispatch
from .emitter import Emitter
from .system_prompt_builder import build_system_prompt
from .prune_history import prune_history

bedrock = boto3.client(
    "bedrock-runtime",
    region_name=os.getenv("AWS_REGION", "us-east-1"),
    config=botocore.config.Config(connect_timeout=5, read_timeout=15),
)

MAX_TURNS = int(os.getenv("MAX_TURNS", "4"))

def call_orchestrator(connection_id: str, apigw, debug = True, user_id = None) -> None:
    """Entry point called from Lambda — orchestrates one round using only transcript memory."""
    emitter = Emitter(apigw, connection_id,debug)
    history: List[Message] = build_history_messages(connection_id)
    ### this begins upon message sent from frontend
    ### Tool specs dont change between turns
    tool_specs_list:  List[FullToolSpec] = tool_specs()
    tool_info_blocks: ToolSpecsBundle = output_tool_specs()
    tool_config: ToolConfig = tool_info_blocks.tool_config
    # print(tool_specs_list)
    for turn in range(MAX_TURNS):
        # print(history)
        history = prune_history(history)
        emitter.debug_emit(f"Turn {turn+1} history: ", history)
        #TODO small optimiation splitting full prompt and last turn logic
        system_prompt = build_system_prompt(tool_specs_list, turn, MAX_TURNS) ## turn aware prompt builder
        payload = ConversePayload(modelId="ai21.jamba-1-5-large-v1:0",
                                  system=[system_prompt],
                                  messages=history,
                                  inferenceConfig={"temperature": 0.5},
                                  toolConfig=tool_config)
        try:
            resp = bedrock.converse(**payload.to_api_dict())
            response = ConverseResponse.model_validate(resp)
        except Exception as e: #pylint: disable=broad-exception-caught
            err = f"Model call failed: {e}"
            emitter.emit(err)
            break
        tool_uses: List[ToolUse] = response.get_tool_uses()
        # emitter.debug_emit("tool_uses", tool_uses)
        history.append(response.output.message)
        response.output.message.remove_tool_use_blocks()
        save_assistant_message(connection_id, response) # persists and returns message
        assistant_text = response.get_text()
        
        # if not tool_uses: # If no tools, it's either the final answer or a nudge
        #     stopReason: Literal["end_turn", "tool_use", "max_tokens", "stop_sequence"]
        if response.stopReason == 'end_turn': #or response.stopReason == 'stop_sequence':
            reply = "".join(assistant_text).strip()
            if reply or turn == MAX_TURNS - 1: # If we have a reply, or we've hit max turns, emit and break
                if reply:
                    emitter.emit(reply)
                break

        ####  TOOL USES 
        if tool_uses:
            with ThreadPoolExecutor(max_workers=10) as executor:
                futures = [
                    executor.submit(dispatch,tu.name,connection_id,tu.input,tu.toolUseId,bedrock,debug, user_id,emitter)
                    for tu in tool_uses
                ]
                
                for tu in tool_uses:
                    # emitter.emit(f"Calling tool: {tu.name}") #TODO: add friendly name
                    emitter.debug_emit(f"Tool Call ", tu)

                # tool_result_blocks: List[ToolResultContentBlock] = []
                tool_result_blocks = []
                for future in as_completed(futures, timeout=30):
                    try:
                        result = future.result()
                        tool_result_blocks.append(result)
                    except Exception as e:
                        emitter.emit(f"Tool failed: {e}")
                        raise

        ###################### THIS WILL RETURN TOOL USE BLOCKS
        print ("checking for tool result blocks\n\n")
        if tool_result_blocks:
            tool_results = ""
            for results in tool_result_blocks:
                for cont in results.toolResult.content:
                    tool_results+=cont.to_text()
            cont  = TextContentBlock(text=tool_results)
            user_tool_result_entry = Message(role="user", content=[cont])
            print ("saving blocks: ",user_tool_result_entry )
            append_message_entry_to_db(connection_id, user_tool_result_entry)#tool_result_blocks)
            history.append(user_tool_result_entry)
            emitter.debug_emit("Tool Results Ready. Re-calling model.",user_tool_result_entry)
