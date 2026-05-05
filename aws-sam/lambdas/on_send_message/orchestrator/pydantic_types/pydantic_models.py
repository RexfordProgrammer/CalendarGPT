"""
This is where the highest level of the payloads
(return and transmit) are defined.
"""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, Union
import json as pyjson
import re

THINKING_BLOCK_RE = re.compile(
    r"<thinking>.*?</thinking>",
    flags=re.DOTALL | re.IGNORECASE,
)
RESPONSE_BLOCK_RE = re.compile(
    r"<response>.*?</response>",
    flags=re.DOTALL | re.IGNORECASE,
)

from pydantic import BaseModel, model_serializer, ConfigDict, Field


# ==========================================================
# Shared stringification mixin
# ==========================================================

class StringifyMixin:
    """Provides sane string output for logging/debugging."""

    def to_text(self) -> str:
        return str(self.model_dump())

    def __str__(self) -> str:
        return self.to_text()


# ==========================================================
# System prompt
# ==========================================================

class SystemPrompt(StringifyMixin, BaseModel):
    """A system prompt content block."""
    text: str

    def to_text(self) -> str:
        return self.text


# ==========================================================
# Tool specification models (Bedrock strict)
# ==========================================================

class ToolInputSchema(BaseModel):
    """
    Internal field: datajson
    Bedrock wire format: { "json": {...} }
    """
    datajson: Dict[str, Any]

    model_config = ConfigDict(extra="forbid")

    @model_serializer(mode="plain")
    def serialize(self) -> Dict[str, Any]:
        return {"json": self.datajson}


class ToolSpec(BaseModel):
    """The core specification for a single tool."""
    name: str
    description: Optional[str] = None
    inputSchema: ToolInputSchema


class FullToolSpec(BaseModel):
    """Complete tool specification wrapper."""
    toolSpec: ToolSpec


class ToolConfigItem(BaseModel):
    """Bedrock requires each tool to be wrapped in toolSpec."""
    toolSpec: ToolSpec


class ToolConfig(BaseModel):
    """Tool configuration passed to Bedrock."""
    tools: List[ToolConfigItem]


class ToolSpecsBundle(BaseModel):
    """
    Bundle used internally for:
    - toolConfig (Bedrock)
    - specs (prompting / introspection)
    """
    tool_config: ToolConfig
    specs: List[FullToolSpec]


# ==========================================================
# Tool result content blocks
# ==========================================================

class JsonContent(StringifyMixin, BaseModel):
    """
    JSON payload for a tool result.
    Bedrock wire format: { "json": {...} }
    """
    datajson: Dict[str, Any] = Field(..., alias="json")

    model_config = ConfigDict(populate_by_name=True)

    @model_serializer(mode="plain")
    def serialize(self) -> Dict[str, Any]:
        # This ensures it goes out to Bedrock as {"json": {...}}
        return {"json": self.datajson}

    def to_text(self) -> str:
        return pyjson.dumps(self.datajson, indent=2, ensure_ascii=False)

class TextContentBlock(StringifyMixin, BaseModel):
    """Simple text block."""
    text: str

    def to_text(self) -> str:
        return self.text


ToolResultContentType = Union[
    JsonContent,
    TextContentBlock,
]


class ToolResult(StringifyMixin, BaseModel):
    """Result of a tool execution."""
    toolUseId: str
    content: List[ToolResultContentType]

    def to_text(self) -> str:
        rendered: List[str] = []
        for block in self.content:
            if isinstance(block, dict):
                rendered.append(pyjson.dumps(block, indent=2, ensure_ascii=False))
            else:
                rendered.append(str(block))
        return "\n".join(rendered)


class ToolResultContentBlock(StringifyMixin, BaseModel):
    """Block wrapper for a tool result."""
    toolResult: ToolResult

    def to_text(self) -> str:
        return self.toolResult.to_text()


# ==========================================================
# Inference configuration
# ==========================================================

class InferenceConfig(BaseModel):
    """Configuration for inference."""
    maxTokens: Optional[int] = None
    temperature: Optional[float] = None
    topP: Optional[float] = None
    stopSequences: Optional[List[str]] = None


# ==========================================================
# Tool use request blocks
# ==========================================================

class ToolUse(StringifyMixin, BaseModel):
    """The model's request to use a tool."""
    toolUseId: str
    name: str
    input: Dict[str, Any]

    def to_text(self) -> str:
        return (
            f"[TOOL USE] {self.name}\n"
            f"id={self.toolUseId}\n"
            f"input={pyjson.dumps(self.input, indent=2, ensure_ascii=False)}"
        )


class ToolUseContentBlock(StringifyMixin, BaseModel):
    """Block wrapper for a tool use request."""
    toolUse: ToolUse

    def to_text(self) -> str:
        return self.toolUse.to_text()


# ==========================================================
# Usage metrics
# ==========================================================

class Usage(BaseModel):
    """Token usage metrics."""
    inputTokens: int
    outputTokens: int


# ==========================================================
# Message + content blocks
# ==========================================================

ContentBlock = Union[
    TextContentBlock,
    ToolUseContentBlock,
    ToolResultContentBlock,
]


class Message(StringifyMixin, BaseModel):
    """A single User or Assistant message."""
    role: Literal["user", "assistant"]
    content: List[ContentBlock]

    def remove_tool_use_blocks(self) -> None:
        self.content = [
            c for c in self.content
            if not isinstance(c, ToolUseContentBlock)
        ]
        if len(self.content) < 1:
            self.content = [TextContentBlock(text="Tool Called During Turn")]
        
    def to_text(self) -> str:
        return "\n".join(str(block) for block in self.content)


class Output(BaseModel):
    """The 'output' part of the response."""
    message: Message


# ==========================================================
# Converse API response
# ==========================================================

class ConverseResponse(StringifyMixin, BaseModel):
    """The main response object from the Converse API."""
    output: Output
    stopReason: Literal["end_turn", "tool_use", "max_tokens", "stop_sequence"]
    usage: Usage

    @property
    def message(self) -> Message:
        return self.output.message

    def get_text_blocks(self) -> str:
        textblocks:TextContentBlock = []
        for cont in self.message.content:
            if isinstance(cont, TextContentBlock):
                textblocks.append(cont)
        return str(self.message)
    
    def get_text(self) -> str:
        text = ""
        for cont in self.message.content:
            if isinstance(cont, TextContentBlock):
                text+= str(cont) + "\n"
        if text == "":
            return None
        return text

    def get_text_no_thinking(self) -> str:
        raw_text = self.get_text()
        if not raw_text:
            return None
        
        clean_text = THINKING_BLOCK_RE.sub("", raw_text)
        
        response_match = re.search(r"<response>(.*?)</response>", clean_text, re.DOTALL | re.IGNORECASE)
        if response_match:
            return response_match.group(1).strip()
            
        return clean_text.strip()
    
    def get_tool_uses(self) -> List[ToolUse]:
        return [
            block.toolUse
            for block in self.message.content
            if isinstance(block, ToolUseContentBlock)
        ]

# ==========================================================
# Converse API request payload
# ==========================================================

class ConversePayload(BaseModel):
    """The main request payload for the Converse API."""
    modelId: str
    messages: List[Message]

    system: Optional[List[SystemPrompt]] = None
    inferenceConfig: Optional[InferenceConfig] = None
    toolConfig: Optional[ToolConfig] = None

    def to_api_json(self) -> str:
        return self.model_dump_json(exclude_none=True)

    def to_api_dict(self) -> Dict[str, Any]:
        return self.model_dump(exclude_none=True, mode="json")
