# Hand-written implementation (archived)

**Status: archived, not maintained.** Imports are no longer valid after the move into `archive/`. To run the code, check out the tag `handmade-v1`.

This folder holds the first phase of the project, built without any agent framework or MCP SDK: a tool-calling benchmark, an agent loop, and an MCP server and client written from scratch. It was a learning exercise; the project continues with Ollama and the official MCP SDK.

## What is here

| Folder | Content |
|---|---|
| `bench/` | Single-turn benchmark (cases 1 to 4), fictional database, replay script, case 5 runner, reference results in `bench/results/` |
| `agent/` | Ollama HTTP client (`httpx`), agent loop (`run_agent`), MCP client |
| `mcp_server/` | MCP server over stdio, revision 2026-07-28, exposes one tool (`count_rows`) |

## Results

Setup: Ollama 0.40.10, RTX 4060 (8 GB), Q4_K_M quantization, temperature 0.5, no seed.

**Single turn** (cases 1 to 4, 20 runs per case, `think=False`, `num_ctx` 8192):
`qwen3.5:9b` 117/120, `nemotron-3.5-bolt:e4b` 118/120. The gap is not significant. This test did not separate the two models.

**Chained calls** (case 5: "which client has the most expensive intervention?", 10 runs per config, `max_turns` 8, `num_ctx` 16384):

| Config | Passed |
|---|---|
| qwen3.5:9b, `think=False` | 10/10 |
| nemotron, `think=False` | 0/10 (8 loops, 2 honest refusals) |
| qwen3.5:9b, `think=True` | 10/10 |
| nemotron, `think=True` | 10/10 |

Without thinking, nemotron reads one row, then repeats the same call instead of raising `limit`. With thinking, its speed advantage disappears (median about 20 s, same as qwen).

**Choice for the next phase:** `qwen3.5:9b`, `think=False`, `num_ctx` 16384 (about 6.8 GB of VRAM measured with `nvidia-smi`, 100 % GPU).

Rejected before the chained test: `llama3.1:8b` (tool calls written as text, `limit` sent as a string), `deepseek-r1:8b` (unexplained timeout, not diagnosed), `llama3.2` (no tool calling).

Reference files: `bench/results/bench_20261102_001142.jsonl` (single turn), `agent_20261108_202457.jsonl` and `agent_20261108_203550.jsonl` (case 5).

## Limits

- **One chaining question**, 10 runs per config. 10/10 only gives a lower bound of about 69 % (95 % interval). It separates the configs, it does not give a success rate.
- **`query_rows` has no filter**, so case 5 partly measures how a model works around that. The nemotron failure is not a general verdict on the model.
- **String-matching judge** with one known false positive. All failures were read by hand. Cases 6 (unknown table) and 7 (French answer) were checked by manual reading only, and that verdict is not recorded anywhere.
- **Lenient bench**: error messages tell the model what to do (`use list_tables`). A real MCP server would be less explicit.
- **Untested variables**: system prompt wording, the `Error: ` prefix, English tool descriptions, no `tool_name` in tool messages.
- **Latency**: prefix cache and run order were not neutralized. Only `think=False` was tested for single-turn cases.
- `ollama ps` under-reports memory use; rely on `nvidia-smi`.

## MCP server and client

- Written against revision 2026-07-28 (no `initialize` handshake, `_meta` on every request). The `server/discover` and versioning pages were not read on the official site; fields were cross-checked against schema mirrors.
- `ttlMs` (0) and `cacheScope` (`public`) are arbitrary values.
- The server imports `bench.*` (temporary reuse of the fictional tools).
- Client limits: an `assert` on the response id (the "never raises" contract is not held), `readline()` without timeout, no handling of a dead server or non-JSON lines. `list_tools()` raises on a JSON-RPC error while `execute_tool()` converts it to `ok=False`.
- End-to-end demo (`bench/mcp_demo.py`): the question "How many rows in pieces_stock?" goes through the loop and the MCP server and returns 5. The failure path (unknown table) was unit-tested but not played through the loop.

## Note on dependencies

`pyproject.toml` lists the `mcp` SDK. This code does not use it; it was added for the next phase.