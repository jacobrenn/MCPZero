import yaml
import os
from typing import List, Set

class PolicyEngine:
    """The Bouncer: Decides if an identity is allowed to perform an action."""
    
    def __init__(self, policies_path: str):
        self.policies_path = policies_path
        self.policies = self._load_config()

    def _load_config(self):
        if not os.path.exists(self.policies_path):
            return {"capabilities": {}, "mappings": {}}
        with open(self.policies_path, 'r') as f:
            return yaml.safe_load(f)

    def resolve_permissions(self, agent_id: str) -> Set[str]:
        """Resolves all allowed actions for a given agent identity."""
        self.policies = self._load_config() # Hot-reload
        
        mappings = self.policies.get('mappings', {})
        capabilities_def = self.policies.get('capabilities', {})
        
        agent_caps = mappings.get(agent_id, [])
        allowed_actions = set()
        
        for cap_name in agent_caps:
            actions = capabilities_def.get(cap_name, [])
            allowed_actions.update(actions)
            
        return allowed_actions

    def is_allowed(self, agent_id: str, action: str) -> bool:
        """Checks if a specific action is permitted for the identity."""
        permissions = self.resolve_permissions(agent_id)
        return action in permissions
