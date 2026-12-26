"""MCP server for the bug tracker, built on the official Python SDK.

stdio:            python server.py                 scopes come from ISSUES_SCOPES, default issues:read
Streamable HTTP:  python server.py --http <port>    scopes come from the bearer token (ISSUES_TOKENS)
"""
import asyncio
import json
import os
import sys

from mcp import types
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from service import Service
from tools import TOOLS

CONVENTIONS = "# Conventions\n\nSeverity S1-S3. Component is surface/area, for example web/checkout."


def build(service: Service, http: bool = False) -> Server:
    def connection() -> tuple[set, str]:
        if http:  # only what the verified token grants; never fall back to the environment
            token = get_access_token()
            return (set(token.scopes), token.client_id) if token else (set(), "anonymous")
        return set(os.environ.get("ISSUES_SCOPES", "issues:read").split()), "stdio"

    async def list_tools(ctx, params):
        scopes, _ = connection()
        return types.ListToolsResult(tools=[
            types.Tool(name=t["name"], description=t["description"], input_schema=t["input_schema"])
            for t in TOOLS if t["scope"] in scopes])

    async def call_tool(ctx, params):
        scopes, client = connection()
        text, is_error = service.call(params.name, params.arguments or {}, scopes, client)
        return types.CallToolResult(content=[types.TextContent(type="text", text=text)], is_error=is_error)

    async def list_resources(ctx, params):
        return types.ListResourcesResult(resources=[
            types.Resource(uri="issues://conventions", name="conventions", mime_type="text/markdown")])

    async def read_resource(ctx, params):
        if "issues:read" not in connection()[0] or str(params.uri) != "issues://conventions":
            raise ValueError("unknown resource or no read access")
        return types.ReadResourceResult(contents=[
            types.TextResourceContents(uri=params.uri, mime_type="text/markdown", text=CONVENTIONS)])

    async def list_prompts(ctx, params):
        return types.ListPromptsResult(prompts=[types.Prompt(
            name="file_bug", description="Turn a customer report into a new issue.",
            arguments=[types.PromptArgument(name="report", required=True)])])

    async def get_prompt(ctx, params):
        report = (params.arguments or {}).get("report", "")
        return types.GetPromptResult(messages=[types.PromptMessage(role="user", content=types.TextContent(
            type="text", text=f"Search for an existing issue, then file one if none matches.\n<report>{report}</report>"))])

    return Server("issues", version="1.0.0", on_list_tools=list_tools, on_call_tool=call_tool,
                  on_list_resources=list_resources, on_read_resource=read_resource,
                  on_list_prompts=list_prompts, on_get_prompt=get_prompt)


class StaticTokens(TokenVerifier):
    """Test stand-in for an authorization server: {token: {client, scopes, resource}}."""

    def __init__(self, tokens: dict):
        self.tokens = tokens

    async def verify_token(self, token: str) -> AccessToken | None:
        entry = self.tokens.get(token)
        if entry is None:
            return None
        return AccessToken(token=token, client_id=entry["client"], scopes=entry["scopes"], resource=entry["resource"])


def http_app(server: Server, tokens: dict, url: str):
    auth = AuthSettings(issuer_url="https://auth.example.test", resource_server_url=url,
                        required_scopes=["issues:read"], validate_token_resource=True)
    return server.streamable_http_app(auth=auth, token_verifier=StaticTokens(tokens), json_response=True)


async def run_stdio(server: Server) -> None:
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def main(argv: list[str]) -> None:
    if argv[:1] == ["--http"]:
        import uvicorn
        port = int(argv[1])
        tokens = json.loads(os.environ["ISSUES_TOKENS"])
        app = http_app(build(Service(), http=True), tokens, f"http://127.0.0.1:{port}/mcp")
        uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
    else:
        asyncio.run(run_stdio(build(Service())))


if __name__ == "__main__":
    main(sys.argv[1:])
