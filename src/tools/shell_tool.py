import shlex
import subprocess
from pathlib import Path
from typing import Any, Dict

from src.core.base_tool import BaseTool
from src.paths import SANDBOX_DIR, ensure_runtime_dirs


class ShellTool(BaseTool):
    """
    Highly restricted shell command runner.

    Only allowlisted commands execute, inside the sandbox, with a short timeout.
    This is a demo gateway, not a complimentary remote-root buffet.
    """

    DEFAULT_ALLOWED_COMMANDS = {"pwd", "ls", "cat", "echo"}

    def __init__(self, base_dir: str | Path = SANDBOX_DIR, timeout_seconds: int = 5):
        super().__init__()
        ensure_runtime_dirs()
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.timeout_seconds = timeout_seconds
        self.name = "shell"
        self.description = "Run restricted shell commands in the sandbox."

    def execute(self, identity: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        action = arguments.get("action")
        if action != "execute":
            raise ValueError(f"Unsupported action: {action}")
        return self.execute_command(identity, **arguments)

    def execute_command(self, identity: str, cmd: str, **_: Any) -> Dict[str, Any]:
        if not isinstance(cmd, str) or not cmd.strip():
            raise ValueError("A non-empty command is required.")

        argv = shlex.split(cmd)
        if not argv:
            raise ValueError("A non-empty command is required.")

        executable = argv[0]
        if executable not in self.DEFAULT_ALLOWED_COMMANDS:
            raise PermissionError(f"Command '{executable}' is not allowlisted.")

        completed = subprocess.run(
            argv,
            shell=False,
            cwd=self.base_dir,
            text=True,
            capture_output=True,
            timeout=self.timeout_seconds,
            check=False,
        )
        return {
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }

    def get_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "cmd": {
                    "type": "string",
                    "description": "Allowlisted shell command: pwd, ls, cat, or echo",
                }
            },
            "required": ["cmd"],
            "additionalProperties": False,
        }
