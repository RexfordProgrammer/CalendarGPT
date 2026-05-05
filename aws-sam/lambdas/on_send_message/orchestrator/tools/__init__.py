"""The package declaration of tools"""
# TODO: Refactoring here would probably be ensuring all tools respond never as as dict
## then removing the dict option as a dict return object in the declations of pydantic models 
import json
from pydantic import ValidationError
from typing import List,Any

from ..pydantic_types.pydantic_models import (
    ToolConfig,
    ToolResultContentBlock,
    ToolSpecsBundle,
    FullToolSpec,
    ToolConfigItem,
)

from . import (
    put_calendar_event,
    delete_calendar_event,
    get_calendar_events,
    get_user_info,
    save_user_info,
    resolve_date_reference,
    edit_calendar_event,
    mark_calendar_event_completed
)

ALL_TOOLS = [
    put_calendar_event,
    delete_calendar_event,
    get_calendar_events,
    get_user_info,
    save_user_info,
    resolve_date_reference,
    edit_calendar_event,
    mark_calendar_event_completed
]

_tool_names: List[str] = [t.SPEC.toolSpec.name for t in ALL_TOOLS]
if len(_tool_names) != len(set(_tool_names)):
    raise RuntimeError(f"Duplicate tool names detected: {_tool_names}")


def tool_specs() -> List[FullToolSpec]:
    """Gathers Tool Specs as List[FullToolSpec]"""
    return [FullToolSpec.model_validate(t.SPEC) for t in ALL_TOOLS]



def dispatch(
    name: str,
    connection_id: str,
    tool_input: dict,
    tool_use_id: str,
    bedrock,
    debug: bool = True,
    user_id: str = "rex",
    emitter=None,
) -> ToolResultContentBlock:
    """
    Dispatch a tool by its exact name, execute it, and enforce return type:
    MUST return ToolResultContentBlock or die loudly.
    """
    
    executed_tool = next((t for t in ALL_TOOLS if name == t.SPEC.toolSpec.name), None)
    if executed_tool is None:
        raise ValueError(f"Unknown tool: {name}")
    emitter.emit(executed_tool.COMMON_LANGUAGE_ACTION)
    result: Any = executed_tool.handle(connection_id, tool_input, tool_use_id, user_id)

    # 1) Already correct type
    if isinstance(result, ToolResultContentBlock):
        return result

    # 2) Dict-like: attempt strict coercion ONCE (then still enforce)
    if isinstance(result, dict):
        try:
            coerced = ToolResultContentBlock.model_validate(result)
        except ValidationError as e:
            raise TypeError(
                f"Tool '{name}' returned dict that is NOT ToolResultContentBlock-valid.\n"
                f"tool_use_id={tool_use_id}\n"
                f"dict={json.dumps(result, default=str)[:4000]}"
            ) from e
        return coerced

    # 3) Anything else: hard fail (this is what you want)
    raise TypeError(
        f"Tool '{name}' returned invalid type: {type(result).__name__}. "
        f"Expected ToolResultContentBlock.\n"
        f"tool_use_id={tool_use_id}\n"
        f"value={repr(result)[:2000]}"
    )

def output_tool_specs() -> ToolSpecsBundle:
    """Bundles the Tool Specs into a single returned object"""
    validated_specs: List[FullToolSpec] = [
        FullToolSpec.model_validate(t.SPEC) for t in ALL_TOOLS
    ]

    tool_config_items = [
        ToolConfigItem(toolSpec=spec.toolSpec)
        for spec in validated_specs
    ]

    return ToolSpecsBundle(
        tool_config=ToolConfig(tools=tool_config_items),
        specs=[spec for spec in validated_specs],
    )
