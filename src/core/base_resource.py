from abc import ABC, abstractmethod
from typing import Any

class BaseResource(ABC):
    """
    Abstract Base Class for all MCP resources.
    Resources are generally read-only data sources.
    """
    
    def __init__(self):
        self.uri_scheme = self.__class__.__name__.lower().replace('resource', '')

    @abstractmethod
    def read(self, identity: str, uri: str) -> Any:
        """
        Read the content of the resource.
        
        Args:
            identity: The identity of the agent calling the resource.
            uri: The specific URI of the resource to read.
        """
        pass
