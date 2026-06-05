import yaml
import os
from typing import Optional

class IdentityManager:
    """Handles verification of tokens and mapping them to identities."""
    
    def __init__(self, identities_path: str):
        self.identities_path = identities_path
        self.identities = self._load_config()

    def _load_config(self):
        if not os.path.exists(self.identities_path):
            return {}
        with open(self.identities_path, 'r') as f:
            config = yaml.safe_load(f)
            return config.get('identities', {})

    def get_identity_by_token(self, token: str) -> Optional[str]:
        """Returns the agent_id if the token is valid, else None."""
        # Hot-reload config for the MVP
        self.identities = self._load_config()
        for agent_id, data in self.identities.items():
            if data.get('token') == token:
                return agent_id
        return None

    def get_agent_details(self, agent_id: str) -> Optional[dict]:
        return self.identities.get(agent_id)
