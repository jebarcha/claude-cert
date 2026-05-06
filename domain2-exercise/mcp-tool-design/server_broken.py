from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
import asyncio
import json

# Create the MCP server instance
app = Server("tool-design-demo")

# ---- INTENTIONALLY VAGUE DESCRIPTIONS ----
# These are the broken versions. Notice both descriptions
# say almost the same thing. Claude cannot differentiate them.


@app.list_tools()
async def list_tools():
    return [
        types.Tool(
            name="get_customer",
            description="Retrieves customer information",  # VAGUE
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "The customer ID"
                    }
                },
                "required": ["customer_id"]
            }
        ),
        types.Tool(
            name="lookup_order",
            description="Retrieves order information",  # VAGUE
            inputSchema={
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID"
                    }
                },
                "required": ["order_id"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "get_customer":
        # Simulate returning customer data
        customer_id = arguments.get("customer_id")
        result = {
            "customer_id": customer_id,
            "name": "Jane Smith",
            "email": "jane@example.com",
            "account_tier": "premium"
        }
        return [types.TextContent(
            type="text",
            text=json.dumps(result)
        )]

    elif name == "lookup_order":
        # Simulate returning order data
        order_id = arguments.get("order_id")
        result = {
            "order_id": order_id,
            "status": "shipped",
            "item": "Laptop Stand",
            "delivery_date": "2026-05-08"
        }
        return [types.TextContent(
            type="text",
            text=json.dumps(result)
        )]

# Run the server


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
