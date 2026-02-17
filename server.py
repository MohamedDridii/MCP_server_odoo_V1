from starlette.applications import Starlette
from starlette.requests import Request
from starlette.routing import Route, Mount
import uvicorn

from mcp.server.fastmcp import FastMCP
from mcp.server.sse import SseServerTransport

import odoorpc

# ----------------------------
# 🔌 Odoo Connection
# ----------------------------

ODOO_HOST = "localhost"
ODOO_PORT = 8069
ODOO_DB = "app_one"
ODOO_USER = "admin"
ODOO_PASSWORD = "mohamed2004"

odoo = odoorpc.ODOO(ODOO_HOST, port=ODOO_PORT)
odoo.login(ODOO_DB, ODOO_USER, ODOO_PASSWORD)

# ----------------------------
# Create MCP server
# ----------------------------

mcp = FastMCP("odoo-test-server")

# ----------------------------
# 🧪 TEST TOOLS
# ----------------------------

@mcp.tool()
def get_product_by_name(name: str) -> list:
    """Get products by name."""
    products = odoo.env["product.product"].search_read(
        [("name", "ilike", name)],
        ["name", "list_price", "categ_id"]
    )
    return products


@mcp.tool()
def get_product_by_type(product_type: str) -> list:
    """Get products by type: product, consu, or service."""
    products = odoo.env["product.product"].search_read(
        [("detailed_type", "=", product_type)],
        ["name", "list_price", "detailed_type"]
    )
    return products


# ----------------------------
# 🌐 SSE Transport Setup
# ----------------------------

sse = SseServerTransport("/messages/")


async def handle_sse(request: Request):
    async with sse.connect_sse(
        request.scope,
        request.receive,
        request._send,
    ) as (reader, writer):

        await mcp._mcp_server.run(
            reader,
            writer,
            mcp._mcp_server.create_initialization_options(),
        )


# ----------------------------
# Starlette App
# ----------------------------

app = Starlette(
    debug=True,
    routes=[
        Route("/sse", endpoint=handle_sse),
        Mount("/messages/", app=sse.handle_post_message),
    ],
)


if __name__ == "__main__":
    uvicorn.run(app, host="localhost", port=8001)
