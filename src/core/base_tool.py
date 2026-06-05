from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

class BaseTool(ABC):
    """
    Abstract Base Class for all MCP tools.
    Any new tool must inherit from this class.
    """
    
    def __init__(self):
        self.name = self.__class__.__name__.lower().replace('tool', '')
        self.description = "No description provided."

    @abstractmethod
    def execute(self, identity: str, arguments: Dict[str, Any]) -> Any:
        """
        Execute the tool's primary logic.
        
        Args:
            identity: The identity of the agent calling the tool.
            arguments: The parameters passed to the tool.
        """
        pass

    def get_schema(self) -> Dict[str, Any]:
        """
        Returns the JSON schema for the tool's arguments.
        Override this in subclasses to provide a specific schema.
        """
        return {
            "type": "object",
            "properties": {},
            "required": []
        }
