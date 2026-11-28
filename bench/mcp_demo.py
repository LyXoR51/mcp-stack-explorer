from agent import client as ollama
from agent import mcp_client
from agent.loop import run_agent

mcp = mcp_client.McpClient()
tools = mcp.list_tools()
options = {"num_ctx": 16384, "temperature": 0.5}


def chat(messages):
    return ollama.chat(
        "http://localhost:11434", "qwen3.5:9b", messages, tools, options, False
    )


result = run_agent(
    "Combien de lignes dans pieces_stock ?",
    "répondre en français, utiliser les outils pour lire la base, "
    "ne rien inventer, signaler une erreur d'outil.",
    chat,
    mcp.execute_tool,
)
print(result["stop_reason"], result["answer"])
mcp.close()
