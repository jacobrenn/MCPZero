from pathlib import Path
from typing import Any, Dict

from src.core.base_tool import BaseTool
from src.paths import SANDBOX_DIR, ensure_runtime_dirs


class FilesystemTool(BaseTool):
    """Restricted filesystem access inside a sandbox directory."""

    def __init__(self, base_dir: str | Path = SANDBOX_DIR):
        super().__init__()
        ensure_runtime_dirs()
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.name = "filesystem"
        self.description = "Read and write files within the sandbox."

    def execute(self, identity: str, arguments: Dict[str, Any]) -> Any:
        action = arguments.get("action")
        if action == "read":
            return self.read(identity, **arguments)
        if action == "write":
            return self.write(identity, **arguments)
        if action == "list":
            return self.list_files(identity, **arguments)
        raise ValueError(f"Unsupported action: {action}")

    def read(self, identity: str, filename: str, **_: Any) -> str:
        path = self._safe_path(filename)
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f"File not found: {filename}")
        return path.read_text(encoding="utf-8")

    def write(self, identity: str, filename: str, content: str = "", **_: Any) -> Dict[str, Any]:
        path = self._safe_path(filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content or "", encoding="utf-8")
        return {"status": "success", "path": str(path.relative_to(self.base_dir)), "bytes": len(content or "")}

    def list_files(self, identity: str, directory: str = ".", **_: Any) -> Dict[str, Any]:
        path = self._safe_path(directory)
        if not path.exists():
            return {"files": []}
        if not path.is_dir():
            raise NotADirectoryError(directory)
        return {
            "files": sorted(
                str(child.relative_to(self.base_dir)) + ("/" if child.is_dir() else "")
                for child in path.iterdir()
            )
        }

    def _safe_path(self, relative_path: str) -> Path:
        if not isinstance(relative_path, str) or not relative_path.strip():
            raise ValueError("A non-empty filename or directory is required.")
        candidate = (self.base_dir / relative_path).resolve()
        if candidate != self.base_dir and self.base_dir not in candidate.parents:
            raise PermissionError("Path traversal outside the sandbox is not allowed. Nice try.")
        return candidate

    def get_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "filename": {"type": "string"},
                "directory": {"type": "string"},
                "content": {"type": "string"},
            },
            "additionalProperties": False,
        }
