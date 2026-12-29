# Tapir MCP server (tapir-archicad-MCP)

Community MCP server by SzamosiMate, the one archicad-api.com/ai/ recommends and the base of all
forks: <https://github.com/SzamosiMate/tapir-archicad-MCP>, PyPI package `tapir-archicad-mcp`,
entry point `archicad-server`. It talks to the same Tapir commands on port 19723+ through
`multiconn_archicad`; it is not part of Tapir. State checked 2026-12-04: release 0.7.2
(multiconn 0.10.2, targets Tapir 2.0.2, 848 registered commands; Tapir 2.1.0
adds no command). Newest on PyPI 2026-12-29: 1.0.0 (multiconn 0.11.4, targets Tapir 3.1.0; not run live).
Discovery warns when the installed Tapir differs from the targeted one.

## Install (the client starts the server; needs `uv` on the Archicad machine)

| Client | Where |
|---|---|
| Claude Desktop | `claude_desktop_config.json` (Windows `%APPDATA%\Claude\`, macOS `~/Library/Application Support/Claude/`): `"mcpServers": {"ArchicadTapir": {"command": "uvx", "args": ["--from", "tapir-archicad-mcp", "archicad-server"]}}` — keep other servers. |
| Claude Desktop, Microsoft Store build | Does not read that file. Open `tapir-archicad.mcpb` from the latest release instead (MCP bundle; `uv` must be on PATH). |
| Claude Code | `claude mcp add --scope user archicad-tapir -- uvx --from tapir-archicad-mcp archicad-server` |
| Codex (app, CLI, editor) | `codex mcp add archicad-tapir -- uvx --from tapir-archicad-mcp archicad-server` or `[mcp_servers.archicad-tapir]` in `~/.codex/config.toml` |
| Antigravity, LM Studio (≥ 0.3.17), Cursor (`~/.cursor/mcp.json`), Gemini CLI (`~/.gemini/settings.json`) | Same `mcpServers` block as Claude Desktop. |
| VS Code (Copilot) | "MCP: Add Server", stdio; in VS Code's `mcp.json` the key is `servers`, not `mcpServers`. |
| Open WebUI (≥ 0.6.31, HTTP only) | Start `uvx --from tapir-archicad-mcp archicad-server --transport streamable-http`, add server type "MCP (Streamable HTTP)" at `http://127.0.0.1:8000/mcp` (from Docker: `host.docker.internal`). |
| ChatGPT web chats | Reach only internet MCP servers — let it write a script instead (below). |

Restart the client completely after editing (Windows: quit from the tray icon). First start takes
a minute while uv downloads. First test prompt: "What Archicad projects do I have open?"

Troubleshooting: GUI apps may not find `uvx` on PATH → absolute path (`where uvx` / `which uvx`,
JSON backslashes doubled). "No ready Archicad" → project open? Tapir in *Options › Add-On Manager*?
Server log `~/.tapir_mcp/logs/tapir_mcp_server.log`; Claude Desktop log
`%APPDATA%\Claude\logs\mcp-server-Archicad (Tapir).log` (Store build:
`%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\logs\…`).

## The five tools

1. `discovery_list_active_archicads` — call first (a fresh server rejects calls before discovery);
   ready instances with project name and port, unavailable ones separately (no Tapir, no answer).
   Several open → address by port, identify by project.
2. `archicad_list_commands` — lexical + WordNet-synonym search. Batch one phrase per workflow step
   in `keywords`, narrow with `groups` (ids in the tool description), e.g.
   `{"groups":["navigator"],"keywords":["find configured publisher sets","publish a publisher set"]}`.
   Returns up to 12 commands round-robin across phrases; exact names land in `exact_matches`. Pass
   the latest `query_id` on every follow-up for the same request (snapshot expires after 30 min
   idle or a restart; omit it to start fresh).
3. `archicad_get_command_schema` — verify arguments before calling.
4. `archicad_call_tool(name, arguments)` — runs the command (MCP name: snake_case with group
   prefix, e.g. `project_resolve_names`, `elements_delete_elements`).
5. `archicad_get_job(job_handle=None)` — commands running longer than 45 s (default) return
   `{"status":"running","jobHandle":"job:…"}`; poll until `completed`/`failed`. **A lost response
   is not a failed command:** call `archicad_get_job()` without a handle to list recent jobs before
   repeating anything that changes the project — cancelling does not stop a started command, a
   retry duplicates. Jobs survive HTTP reconnects, not a server restart; kept 24 h, max 128.

**Pagination:** a result with `next_page_token` → call `archicad_call_tool` again with the same
command and arguments plus `page_token`, until no token comes back. Pages share the job retention
and are lost on server restart.

**`elements_query`** (custom, Tapir ≥ 2.0.0): nested AND/OR conditions on type, property values,
classification, layer; searches the floor plan unless `params.elements` gives candidates (order
and duplicates kept, empty list → no matches). Direct call: `params.query.schema_version = "1.0"`;
property GUIDs from `properties_search_properties`; enum values via `includeEnumValues: true`,
then pass the exact, case-sensitive labels. Resolve the user's words with `project_resolve_names`
first (SKILL.md, operating sequence step 4).

## HTTP transport and server options

`archicad-server --transport streamable-http|sse` (default stdio). Flags / env:
`--host` `TAPIR_MCP_HOST` (127.0.0.1), `--port` `TAPIR_MCP_PORT` (8000, unrelated to the Archicad
port), `--streamable-http-path` (`/mcp`), `--mount-path` (SSE), `--token` `TAPIR_MCP_TOKEN`
(bearer token, HTTP only, off by default), `--async-threshold-seconds` (45; lower it when the client
times out sooner), `--job-ttl-seconds` (86400), `--max-completed-jobs` (128).
An agent on another machine (e.g. Linux next to a Windows Archicad) could reach the server over
HTTP bound to a VPN address with a token — not tried here; without it, use the host-side HTTP
scripts of `tapir-http-direct-protocol.md`.

## Local models

LM Studio connects to MCP itself; Ollama does not (`ollama launch claude` / `ollama launch codex`
starts those agents on a local model, set context ≥ 64 000 tokens). Pick a tool-capable model of
about 20 B parameters or more (gpt-oss:20b, qwen3); small models call the tools wrongly or not at
all. The project data then stays on the machine.

## When the AI writes a script instead

Give it the command reference and a working standard-library example on port 19723 (the
`tapir_call` sketch in SKILL.md → Protocol). Machine-readable sources from Tapir's site, generated
from the repo (`tools/generate_llm_files.py`): `https://archicad-api.com/llms.txt` (overview, how a
command is sent), `llms-full.txt` (~0.5 MB, everything), `commands.md` / `commands.json` (one file
per command group under `commands/<group>.md`, with parameters, results, examples). Prefer
`ac_lookup.py cmd` for the schema of the exact connected release. Read the script before running
it; changing scripts first on a copy of the project. Same rules as with MCP: `ResolveNames` first
(stop on `notFound`), `dryRun` first where available.

## Prompts from archicad-api.com/ai/ worth reusing

- Read-only first contact: list stories with names and levels, count walls/slabs/columns/doors/
  windows per story as one table, name the Tapir commands used, change nothing.
- Then ask for a change in the same words and say exactly which elements it may touch ("set
  property X to Y on the selected walls only").
- Pattern of the site's example: read → report and select the found elements in Archicad → ask →
  change only after the user allows it → report what changed.
