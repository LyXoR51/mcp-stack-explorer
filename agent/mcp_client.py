import json
import sys
from pathlib import Path
from subprocess import PIPE, Popen

root = Path(__file__).resolve().parent.parent


class McpClient:
    def __init__(self):
        self.proc = Popen(
            [sys.executable, "-m", "mcp_server"],
            stdin=PIPE,
            stdout=PIPE,
            stderr=None,
            text=True,
            encoding="utf-8",
            cwd=root,
        )
        self.next_id = 1
        self._meta = {
            "io.modelcontextprotocol/protocolVersion": "2026-07-28",
            "io.modelcontextprotocol/clientCapabilities": {},
        }

    def request(self, method, params=None) -> dict:
        request_id = self.next_id
        self.next_id += 1
        res = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            res["params"] = params
        self.proc.stdin.write(json.dumps(res) + "\n")
        self.proc.stdin.flush()
        reponse = json.loads(self.proc.stdout.readline())
        assert reponse["id"] == request_id
        return reponse

    def list_tools(self) -> list[dict]:
        res = self.request("tools/list", {"_meta": self._meta})
        if "error" in res:
            raise RuntimeError(res["error"]["message"])
        tools = res["result"]["tools"]
        list_tool = []
        for tool in tools:
            ollama_tool = {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                    "parameters": tool["inputSchema"],
                },
            }
            list_tool.append(ollama_tool)
        return list_tool

    def execute_tool(self, name, arguments) -> dict:
        response = self.request(
            "tools/call",
            {"_meta": self._meta, "name": name, "arguments": arguments},
        )

        if "error" in response:
            return {
                "ok": False,
                "error_type": "protocol_error",
                "content": response["error"]["message"],
            }

        result = response["result"]
        text = "\n".join(
            block["text"] for block in result["content"] if block.get("type") == "text"
        )

        if result.get("isError", False):
            return {"ok": False, "error_type": "tool_error", "content": text}

        try:
            content = json.loads(text)
        except ValueError:
            content = text  # le tool a renvoyé du texte brut
        return {"ok": True, "error_type": None, "content": content}

    def close(self) -> int:
        self.proc.stdin.close()
        return self.proc.wait()
