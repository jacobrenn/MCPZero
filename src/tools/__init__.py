from typing import Any, Callable, Dict, Optional, Tuple

from src.tools.filesystem_tool import FilesystemTool
from src.tools.postgres_tool import PostgresTool
from src.tools.shell_tool import ShellTool

postgres_tool = PostgresTool()
filesystem_tool = FilesystemTool()
shell_tool = ShellTool()

ToolHandler = Tuple[Any, Callable[..., Any]]

# Maps policy action strings to concrete tool instances and callable handlers.
TOOL_REGISTRY: Dict[str, ToolHandler] = {
    "postgres_tool.query_read": (postgres_tool, postgres_tool.query_read),
    "postgres_tool.query_write": (postgres_tool, postgres_tool.query_write),
    "postgres_tool.list_tables": (postgres_tool, postgres_tool.list_tables),
    "filesystem_tool.read": (filesystem_tool, filesystem_tool.read),
    "filesystem_tool.write": (filesystem_tool, filesystem_tool.write),
    "filesystem_tool.list": (filesystem_tool, filesystem_tool.list_files),
    "shell_tool.execute": (shell_tool, shell_tool.execute_command),
}


def get_tool_by_action(action: str) -> Optional[ToolHandler]:
    return TOOL_REGISTRY.get(action)
