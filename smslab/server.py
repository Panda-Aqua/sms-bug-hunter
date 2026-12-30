"""MCP server: gives Claude tools for using the fake gateway.

Claude Code starts this for you (see .mcp.json). agent.py uses the same tools.
"""

import os

from mcp.server.mcpserver import MCPServer

from .gateway import Gateway


def build_server(gateway: Gateway) -> MCPServer:
    server = MCPServer("smslab")

    @server.tool()
    def send_sms(to: str, body: str) -> dict:
        """Send a text from the business to a customer. Numbers look like +12705550101."""
        return gateway.send(to, body)

    @server.tool()
    def customer_texts(sender: str, body: str) -> dict:
        """Pretend a customer texted the business, for example with STOP or HELP."""
        return gateway.receive(sender, body)

    @server.tool()
    def get_history(number: str) -> dict:
        """List every message to and from one customer number."""
        return gateway.history(number)

    @server.tool()
    def reset_gateway() -> dict:
        """Clear all messages and opt-outs so the next test starts fresh."""
        return gateway.reset()

    return server


if __name__ == "__main__":
    build_server(Gateway(bug=os.environ.get("SMSLAB_BUG") or None)).run()
