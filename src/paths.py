from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = PROJECT_ROOT / "configs"
DATA_DIR = PROJECT_ROOT / "data"
SANDBOX_DIR = PROJECT_ROOT / "sandbox"

IDENTITIES_PATH = CONFIG_DIR / "identities.yaml"
POLICIES_PATH = CONFIG_DIR / "policies.yaml"
DB_PATH = DATA_DIR / "mcp_mock_db.sqlite"


def ensure_runtime_dirs() -> None:
    """Create runtime directories used by local tools."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SANDBOX_DIR.mkdir(parents=True, exist_ok=True)
