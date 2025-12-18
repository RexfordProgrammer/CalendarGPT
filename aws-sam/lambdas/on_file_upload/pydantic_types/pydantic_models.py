"""
This is where the highest level of the payloads
(return and transmit) are defined.
"""

from typing import Any, Dict, List, Literal, Optional, Union
import json
from pydantic import BaseModel, Field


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
# Tool specification models
# ==========================================================

class ToolInputSchema(BaseModel):
    """Models the 'inputSchema' part of the tool specification."""
    json: Dict[str, Any] = Field(..., alias="json")


class ToolSpec(BaseModel):
    """The core specification for a single tool."""
    name: str
    description: Optional[str] = None
    inputSchema: ToolInputSchema


class FullToolSpec(BaseModel):
    """Models the complete SPEC object required by the tool modules."""
    toolSpec: ToolSpec


class ToolConfigItem(BaseModel):
    """The Bedrock API requires each tool spec to be wrapped in a 'toolSpec' key."""
    toolSpec: ToolSpec


class ToolConfig(BaseModel):
    """List of tool specifications."""
    tools: List[ToolConfigItem]


class ToolSpecsBundle(BaseModel):
    """Output structure of the tool_specs() function."""
    tool_config: ToolConfig
    specs: List[Dict[str, Any]]


# ==========================================================
# Tool result content blocks
# ==========================================================

class JsonContent(StringifyMixin, BaseModel):
    """JSON payload for a tool result."""
    json: Dict[str, Any]

    def to_text(self) -> str:
        return json.dumps(self.json, indent=2, ensure_ascii=False)


class TextContentBlock(StringifyMixin, BaseModel):
    """Simple text block."""
    text: str

    def to_text(self) -> str:
        return self.text


ToolResultContentType = Union[
    JsonContent,
    TextContentBlock,
    Dict[str, Any],  # legacy / fallback
]


class ToolResult(StringifyMixin, BaseModel):
    """Result of a tool execution."""
    toolUseId: str
    content: List[ToolResultContentType]

    def to_text(self) -> str:
        rendered: List[str] = []
        for block in self.content:
            if isinstance(block, dict):
                rendered.append(json.dumps(block, indent=2))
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
            f"input={json.dumps(self.input, indent=2)}"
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

    def get_text(self) -> str:
        """Flatten all content blocks into readable text."""
        return str(self.message)

    def get_tool_uses(self) -> List[ToolUse]:
        tools: List[ToolUse] = []
        for block in self.message.content:
            if isinstance(block, ToolUseContentBlock):
                tools.append(block.toolUse)
        return tools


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
