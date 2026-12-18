"""Probe official MCP endpoints with public inputs and no local credentials."""
import concurrent.futures
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ENDPOINTS = {
    "github": "https://api.githubcopilot.com/mcp/readonly",
    "context7": "https://mcp.context7.com/mcp",
    "huggingface": "https://huggingface.co/mcp",
}


class Client:
    def __init__(self, url):
        self.url = url
        self.headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        self.counter = 0

    def request(self, method, params=None, notification=False):
        payload = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            payload["params"] = params
        if not notification:
            self.counter += 1
            payload["id"] = self.counter
        request = Request(self.url, json.dumps(payload).encode(), self.headers)
        with urlopen(request, timeout=20) as response:
            session = response.headers.get("Mcp-Session-Id")
            if session:
                self.headers["Mcp-Session-Id"] = session
            if notification:
                return None
            if response.headers.get_content_type() == "text/event-stream":
                for line in response:
                    if line.startswith(b"data:"):
                        msg = json.loads(line[5:])
                        if msg.get("id") == self.counter:
                            break
                else:
                    raise ValueError("Missing matching SSE response")
            else:
                msg = json.load(response)
        return msg["result"]

    def call(self, tool, arguments):
        return self.request("tools/call", dict(name=tool, arguments=arguments))


def probe(item):
    provider, url = item
    out = {"url": url, "status": "BLOCKED"}
    client = Client(url)
    try:
        init = client.request("initialize", {"protocolVersion": "2025-03-26",
                              "capabilities": {}, "clientInfo": {"name": "public-toolchain-audit", "version": "1.0"}})
        out.update(status="CONNECTED", server=init.get("serverInfo"))
        client.headers["MCP-Protocol-Version"] = init["protocolVersion"]
        client.request("notifications/initialized", notification=True)
        tools = client.request("tools/list")["tools"]
        out.update(status="TOOLS_DISCOVERED", tools={t["name"]: t.get("inputSchema", {}) for t in tools})
        calls = []
        out["calls"] = calls
        if provider == "context7" and {"resolve-library-id", "query-docs"} <= out["tools"].keys():
            for label, library, query in (
                    ("PyTorch", "/pytorch/pytorch", "torch.no_grad and torch.inference_mode API reference"),
                    ("DuckDB", "/duckdb/duckdb-web", "Read Parquet files with DuckDB SQL read_parquet"),
                    ("pytest", "/pytest-dev/pytest", "strict xfail pytest marker documentation"),
                    ("LeRobot", "/huggingface/lerobot", "LeRobotDataset metadata and episode indices")):
                calls.append({"library":label, "resolution":client.call("resolve-library-id", {
                    "libraryName":label,"query":query}), "docs":client.call("query-docs", {"libraryId":library,"query":query})})
        if provider == "huggingface" and "hub_repo_details" in out["tools"]:
            for repo_type, repos in (
                    ("model", ["lerobot/smolvla_base", "polrolnik2/smolvla_roarm_m3_candy_pick_place"]),
                    ("dataset", ["rtrtwrw/roarm_m3_candy_pick_place"])):
                calls.append({"repositories": repos, "data": client.call("hub_repo_details", {
                    "repo_ids": repos, "repo_type": repo_type, "operations": ["overview"]})})
            if "hf_fs" in out["tools"]:
                calls.append({"kind":"public_file_listing","data": client.call("hf_fs", {"operations": [
                    {"cmd":"ls","args":[f"hf://{group}/{repo}"]}
                    for group, repo in (
                        ("models","lerobot/smolvla_base"),
                        ("models","polrolnik2/smolvla_roarm_m3_candy_pick_place"),
                        ("datasets","rtrtwrw/roarm_m3_candy_pick_place"))]})})
        if calls and all(not call.get("data", call.get("docs", {})).get("isError", False) for call in calls):
            out["status"] = "TOOL_CALL_VERIFIED"
    except HTTPError as error:
        out.update(http_status=error.code,
                   status="PENDING_AUTH" if error.code in (401, 403) else out["status"])
    except (URLError, OSError, ValueError, KeyError) as error:
        out["failure"] = type(error).__name__
    return provider, out


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor() as pool:
        print(json.dumps(dict(pool.map(probe, ENDPOINTS.items())), indent=2, ensure_ascii=False))
