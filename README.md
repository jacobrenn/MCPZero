# MCP Zero Trust Gateway

A prototype **Model Context Protocol (MCP) Zero Trust Gateway** for safely brokering AI-agent access to tools such as SQL, filesystem operations, and restricted shell commands.

The core idea is simple:

```text
agent token -> identity lookup -> policy authorization -> registered tool execution -> audited response
```

Agents do **not** call tools directly. They submit requests to the gateway, the gateway authenticates them, checks policy, and only then executes a registered tool action.

This is an MVP/security prototype, not a hardened production service. It is intentionally small and readable so the security model is easy to inspect.

---

## Features

- Token-based agent identity
- Capability-based authorization
- Explicit tool registry
- FastAPI HTTP interface
- Local CLI/demo runner
- SQLite-backed SQL tool with read/write separation
- Restricted filesystem tool sandboxed to `sandbox/`
- Restricted shell tool with command allowlist
- Hot-reloaded YAML identity and policy config
- Basic logging for requests, denials, and execution results

---

## Project structure

```text
./
├── api_server.py                  # Backward-compatible FastAPI entrypoint
├── main.py                        # Primary server runner
├── README.md
├── configs/
│   ├── identities.yaml            # Agent token -> identity mapping
│   └── policies.yaml              # Capabilities and agent policy mappings
├── data/
│   └── mcp_mock_db.sqlite         # Runtime SQLite database
├── sandbox/                       # Filesystem and shell sandbox
├── src/
│   ├── paths.py                   # Shared project paths
│   ├── core/
│   │   ├── base_resource.py
│   │   └── base_tool.py
│   ├── gateway/
│   │   ├── api.py                 # Canonical FastAPI app factory
│   │   ├── identity_manager.py    # Token authentication
│   │   ├── policy_engine.py       # Capability/policy resolution
│   │   └── server.py              # Main request pipeline
│   └── tools/
│       ├── __init__.py            # Tool registry
│       ├── filesystem_tool.py
│       ├── postgres_tool.py       # SQLite-backed mock Postgres tool
│       └── shell_tool.py
└── tests/                         # Placeholder for future tests
```

---

## Requirements

- Python 3.10+
- `pip`
- Recommended: virtual environment

Python package dependencies:

```text
fastapi
uvicorn
pydantic
PyYAML
```

There is currently no `requirements.txt` in the repo, so install them manually for now. Yes, glamorous.

---

## Quick start

From the repository root, create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install fastapi uvicorn pydantic PyYAML
```

Run the API server:

```bash
python main.py
```

Optional server flags include `--host`, `--port`, `--reload`, `--log-level`, `--identities`, and `--policies`.

---

## Running the API server

Start the FastAPI server:

```bash
python main.py
```

Or run it directly with Uvicorn:

```bash
uvicorn src.gateway.api:app --reload --host 0.0.0.0 --port 8000
```

`api_server.py` remains as a backward-compatible entrypoint if older commands depend on it.

The API will be available at:

```text
http://localhost:8000
```

Interactive API docs are available at:

```text
http://localhost:8000/docs
```

Health check:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "online",
  "gateway": "zero-trust-active"
}
```

---

## Demo identities

Configured in [`configs/identities.yaml`](configs/identities.yaml):

| Agent | Token | Description |
|---|---|---|
| `agent_alpha` | `token-alpha-123` | Data Analyst Agent |
| `agent_beta` | `token-beta-456` | System Admin Agent |
| `agent_gamma` | `token-gamma-789` | Auditor Agent |

Example config:

```yaml
identities:
  agent_alpha:
    token: "token-alpha-123"
    description: "Data Analyst Agent"
  agent_beta:
    token: "token-beta-456"
    description: "System Admin Agent"
  agent_gamma:
    token: "token-gamma-789"
    description: "Auditor Agent"
```

Tokens are sent using the `X-MCP-Token` HTTP header.

---

## Policy model

Configured in [`configs/policies.yaml`](configs/policies.yaml):

```yaml
capabilities:
  read_only_sql:
    - "postgres_tool.query_read"
    - "postgres_tool.list_tables"
  full_sql:
    - "postgres_tool.query_read"
    - "postgres_tool.query_write"
    - "postgres_tool.list_tables"
  system_access:
    - "shell_tool.execute"
    - "filesystem_tool.read"
    - "filesystem_tool.write"
  audit_access:
    - "filesystem_tool.read"
    - "postgres_tool.query_read"

mappings:
  agent_alpha: ["read_only_sql"]
  agent_beta: ["full_sql", "system_access"]
  agent_gamma: ["audit_access"]
```

Policy resolution works like this:

```text
agent -> capabilities -> allowed action strings
```

For example:

- `agent_alpha` can run read-only SQL actions.
- `agent_beta` can run full SQL, filesystem, and restricted shell actions.
- `agent_gamma` can read filesystem data and run read-only SQL.

---

## Available API endpoints

### `GET /health`

Returns service health.

```bash
curl http://localhost:8000/health
```

---

### `GET /tools`

Returns the actions allowed for the authenticated agent.

```bash
curl \
  -H "X-MCP-Token: token-alpha-123" \
  http://localhost:8000/tools
```

Example response:

```json
{
  "allowed_tools": [
    "postgres_tool.list_tables",
    "postgres_tool.query_read"
  ]
}
```

---

### `POST /execute`

Executes a tool action if the token is valid and policy allows the action.

Request shape:

```json
{
  "action": "tool_name.action_name",
  "arguments": {
    "key": "value"
  }
}
```

Required header:

```text
X-MCP-Token: <agent-token>
```

---

## Tool examples

### List database tables

Allowed for agents with `postgres_tool.list_tables`.

```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -H "X-MCP-Token: token-alpha-123" \
  -d '{
    "action": "postgres_tool.list_tables",
    "arguments": {}
  }'
```

Example response:

```json
{
  "result": {
    "columns": ["name"],
    "rows": [["users"]]
  },
  "code": 200
}
```

---

### Run a read-only SQL query

Allowed for `agent_alpha`, `agent_beta`, and `agent_gamma`.

```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -H "X-MCP-Token: token-alpha-123" \
  -d '{
    "action": "postgres_tool.query_read",
    "arguments": {
      "query": "SELECT * FROM users"
    }
  }'
```

Example response:

```json
{
  "result": {
    "columns": ["id", "name", "role"],
    "rows": [
      [1, "Admin", "Superuser"],
      [2, "Guest", "Viewer"]
    ]
  },
  "code": 200
}
```

---

### Attempt an unauthorized write

`agent_alpha` does not have `postgres_tool.query_write`, so this should be rejected.

```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -H "X-MCP-Token: token-alpha-123" \
  -d '{
    "action": "postgres_tool.query_write",
    "arguments": {
      "query": "DELETE FROM users"
    }
  }'
```

Expected result: `403 Forbidden`.

The gateway blocks the request before tool execution because policy denies the action. Astounding concept: permission checks before damage.

---

### Run an authorized write

`agent_beta` has `full_sql`, so this is allowed.

```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -H "X-MCP-Token: token-beta-456" \
  -d '{
    "action": "postgres_tool.query_write",
    "arguments": {
      "query": "UPDATE users SET role = '\''God Mode'\'' WHERE id = 1"
    }
  }'
```

Example response:

```json
{
  "result": {
    "status": "success",
    "changes": 1
  },
  "code": 200
}
```

---

### Write a sandboxed file

Allowed for `agent_beta` via `system_access`.

```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -H "X-MCP-Token: token-beta-456" \
  -d '{
    "action": "filesystem_tool.write",
    "arguments": {
      "filename": "notes/hello.txt",
      "content": "Hello from inside the sandbox."
    }
  }'
```

The file is written under:

```text
sandbox/notes/hello.txt
```

---

### Read a sandboxed file

```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -H "X-MCP-Token: token-beta-456" \
  -d '{
    "action": "filesystem_tool.read",
    "arguments": {
      "filename": "notes/hello.txt"
    }
  }'
```

---

### Run a restricted shell command

Only `agent_beta` can run `shell_tool.execute` by default.

Allowed commands are currently:

```text
pwd, ls, cat, echo
```

Example:

```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -H "X-MCP-Token: token-beta-456" \
  -d '{
    "action": "shell_tool.execute",
    "arguments": {
      "cmd": "echo hello"
    }
  }'
```

Example response:

```json
{
  "result": {
    "returncode": 0,
    "stdout": "hello\n",
    "stderr": ""
  },
  "code": 200
}
```

A non-allowlisted command is rejected:

```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -H "X-MCP-Token: token-beta-456" \
  -d '{
    "action": "shell_tool.execute",
    "arguments": {
      "cmd": "rm -rf /"
    }
  }'
```

Expected result: rejected. The system is reckless, but not that reckless.

---

## How the request pipeline works

The main server logic lives in [`src/gateway/server.py`](src/gateway/server.py).

Flow:

```text
1. Receive token, action, and arguments
2. Resolve token to agent identity using IdentityManager
3. Resolve agent capabilities using PolicyEngine
4. Check whether requested action is allowed
5. Look up action in the explicit tool registry
6. Execute the registered handler
7. Return result or error
```

Simplified version:

```python
agent_id = identity_manager.get_identity_by_token(token)
if not agent_id:
    return {"error": "Authentication failed", "code": 401}

if not policy_engine.is_allowed(agent_id, tool_action):
    return {"error": "Forbidden", "code": 403}

tool_entry = get_tool_by_action(tool_action)
result = handler(agent_id, **arguments)
```

---

## Tool registry

Tools are registered in [`src/tools/__init__.py`](src/tools/__init__.py).

The registry maps public action names to Python handlers:

```python
TOOL_REGISTRY = {
    "postgres_tool.query_read": (postgres_tool, postgres_tool.query_read),
    "postgres_tool.query_write": (postgres_tool, postgres_tool.query_write),
    "postgres_tool.list_tables": (postgres_tool, postgres_tool.list_tables),
    "filesystem_tool.read": (filesystem_tool, filesystem_tool.read),
    "filesystem_tool.write": (filesystem_tool, filesystem_tool.write),
    "filesystem_tool.list": (filesystem_tool, filesystem_tool.list_files),
    "shell_tool.execute": (shell_tool, shell_tool.execute_command),
}
```

Only registered actions can execute. Policy can grant permissions only to these action strings.

---

## Adding a new tool

To add a new tool:

1. Create a tool class under `src/tools/`
2. Implement one or more handler methods
3. Register the action in `src/tools/__init__.py`
4. Add the action to `configs/policies.yaml`
5. Call it through `/execute`

Example: `src/tools/weather_tool.py`

```python
from typing import Any, Dict

from src.core.base_tool import BaseTool


class WeatherTool(BaseTool):
    def __init__(self):
        super().__init__()
        self.name = "weather"
        self.description = "Demo weather lookup tool."

    def get_forecast(self, identity: str, city: str, **_: Any) -> Dict[str, Any]:
        if not isinstance(city, str) or not city.strip():
            raise ValueError("A non-empty city is required.")

        return {
            "city": city,
            "forecast": "Sunny with a chance of prototype architecture."
        }

    def get_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "city": {"type": "string"}
            },
            "required": ["city"],
            "additionalProperties": False,
        }
```

Register it in `src/tools/__init__.py`:

```python
from src.tools.weather_tool import WeatherTool

weather_tool = WeatherTool()

TOOL_REGISTRY = {
    # existing actions...
    "weather_tool.get_forecast": (weather_tool, weather_tool.get_forecast),
}
```

Add a capability in `configs/policies.yaml`:

```yaml
capabilities:
  weather_access:
    - "weather_tool.get_forecast"

mappings:
  agent_alpha: ["read_only_sql", "weather_access"]
```

Call it:

```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -H "X-MCP-Token: token-alpha-123" \
  -d '{
    "action": "weather_tool.get_forecast",
    "arguments": {
      "city": "Dublin"
    }
  }'
```

---

## Runtime files and directories

The project uses paths defined in [`src/paths.py`](src/paths.py):

| Path | Purpose |
|---|---|
| `configs/identities.yaml` | Agent identity config |
| `configs/policies.yaml` | Policy config |
| `data/mcp_mock_db.sqlite` | SQLite database used by the SQL tool |
| `sandbox/` | Restricted directory for filesystem and shell tools |

Runtime directories are created automatically by `ensure_runtime_dirs()`.

---

## Database notes

Despite the tool name `postgres_tool`, the current implementation uses SQLite.

The database is initialized with a simple `users` table:

```sql
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  role TEXT NOT NULL
);
```

Seed rows:

```text
1 | Admin | Superuser
2 | Guest | Viewer
```

Read mode blocks obvious write/admin SQL keywords such as:

```text
INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, REPLACE, TRUNCATE, VACUUM, PRAGMA, ATTACH, DETACH
```

This is acceptable for a prototype. For production, use query templates, database roles, read replicas, table allowlists, row limits, and proper SQL parsing. Regex is not a database firewall; it is a speed bump wearing sunglasses.

---

## Security model

Current controls:

- Token authentication through `X-MCP-Token`
- Agent-to-capability policy mapping
- Explicit action allowlist via the tool registry
- Filesystem path traversal protection
- Shell command allowlist
- Shell execution uses `shell=False`
- Shell runs inside `sandbox/`
- Shell timeout enforced
- Read/write split for SQL actions

Known limitations:

- Tokens are stored in plaintext YAML
- No token expiration or rotation
- No rate limiting
- No request size or response size caps
- No structured audit log format
- No production-grade secret management
- No resource-level authorization
- No automated tests yet
- SQL protection is prototype-grade
- Shell access should not be enabled in serious production environments without stronger isolation

Recommended production hardening:

- Use JWT/OIDC, mTLS, or hashed short-lived tokens
- Add rate limits and request limits
- Add structured JSON audit logs
- Add request IDs
- Validate tool arguments against schemas
- Use database roles and query templates
- Disable shell by default
- Run tools in isolated containers or sandboxes
- Add tests for every security boundary
- Add dependency pinning and CI

---

## Troubleshooting

### `ModuleNotFoundError: No module named 'fastapi'`

Install dependencies:

```bash
pip install fastapi uvicorn pydantic PyYAML
```

---

### `ModuleNotFoundError: No module named 'yaml'`

Install PyYAML:

```bash
pip install PyYAML
```

---

### `401 Unauthorized`

Your token is missing or invalid.

Make sure requests include:

```text
X-MCP-Token: token-alpha-123
```

Available demo tokens are in `configs/identities.yaml`.

---

### `403 Forbidden`

Authentication succeeded, but policy denied the requested action.

Check:

- requested `action`
- agent identity associated with the token
- capabilities in `configs/policies.yaml`
- mappings in `configs/policies.yaml`

---

### `500 Internal Server Error: tool action is not registered`

Policy allowed an action that does not exist in the tool registry.

Fix one of these:

- remove the action from `configs/policies.yaml`
- add the action to `src/tools/__init__.py`

Policy and registry must agree. Diplomacy, but for strings.

---

### SQLite data looks stale or unexpected

The active database lives at:

```text
data/mcp_mock_db.sqlite
```

You can delete it and restart the app to reinitialize the mock database:

```bash
rm data/mcp_mock_db.sqlite
python main.py
```

---

## Development notes

Run the local demo:

```bash
python main.py
```

Run the API server with reload:

```bash
uvicorn api_server:app --reload
```

Format/lint/test tooling has not been added yet. A sensible next step would be:

```bash
pip install pytest ruff mypy httpx
```

Then add tests for:

- valid token authentication
- invalid token rejection
- policy allow/deny decisions
- SQL read/write separation
- filesystem sandbox traversal prevention
- shell command allowlist enforcement
- FastAPI endpoint behavior

---

## Current maturity

This project is best treated as:

| Use case | Status |
|---|---|
| Local demo | Good |
| Internal prototype | Good |
| Controlled internal MVP | Needs hardening |
| Internet-facing production | Not ready |

It demonstrates the architecture clearly, but production needs the usual boring armor: tests, secrets management, structured auditing, rate limits, deployment packaging, and sharper policy controls.

---

## License

No license file is currently included. Add one before distributing or publishing the project.
