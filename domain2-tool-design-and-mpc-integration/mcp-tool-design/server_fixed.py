from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
import asyncio
import json

app = Server("tool-design-demo-fixed")

# ---- FIXED DESCRIPTIONS ----
# Notice each description now includes:
# 1. Primary purpose
# 2. Input expectations
# 3. Example queries it handles
# 4. Explicit boundary: when NOT to use this tool

@app.list_tools()
async def list_tools():
    return [
        types.Tool(
            name="get_customer",
            description="""Retrieves account details, contact information, 
and purchase history for a customer account. Use when the user asks 
about their profile, account tier, email address, or overall purchase 
history in aggregate. Expects a customer ID in format CUST-XXXXX. 
Do NOT use when the user provides an order number or asks about a 
specific order status — use lookup_order for that.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "string",
                        "description": "Customer ID in format CUST-XXXXX"
                    }
                },
                "required": ["customer_id"]
            }
        ),
        types.Tool(
            name="lookup_order",
            description="""Retrieves the current status, shipping details, 
and line items for a specific order. Use when the user provides an order 
number or asks about delivery, shipment tracking, or the status of a 
specific purchase. Expects an order ID in format ORD-XXXXX. 
Do NOT use for account or profile questions — use get_customer for those.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Order ID in format ORD-XXXXX"
                    }
                },
                "required": ["order_id"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "get_customer":
        customer_id = arguments.get("customer_id")

        # Simulate the four error categories based on input
        # In production these would be real conditions

        # Transient error: simulate a timeout
        if customer_id == "CUST-TIMEOUT":
            return [types.TextContent(
                type="text",
                text=json.dumps({
                    "errorCategory": "transient",
                    "isRetryable": True,
                    "description": "Database connection timed out after 3000ms. Retry is safe."
                })
            )]

        # Validation error: wrong ID format
        if not customer_id.startswith("CUST-"):
            return [types.TextContent(
                type="text",
                text=json.dumps({
                    "errorCategory": "validation",
                    "isRetryable": True,
                    "description": f"Invalid customer ID format: '{customer_id}'. Expected format: CUST-XXXXX."
                })
            )]

        # Permission error: restricted record
        if customer_id == "CUST-RESTRICTED":
            return [types.TextContent(
                type="text",
                text=json.dumps({
                    "errorCategory": "permission",
                    "isRetryable": False,
                    "description": "Access denied. This customer record requires elevated permissions. Escalate to a senior agent."
                })
            )]

        # Valid empty result: customer does not exist
        # NOTE: isError is False — this is a successful query with no results
        if customer_id == "CUST-NOTFOUND":
            return [types.TextContent(
                type="text",
                text=json.dumps({
                    "isError": False,
                    "results": [],
                    "queryStatus": "success",
                    "description": "No customer account found matching the provided ID."
                })
            )]

        # Success
        result = {
            "customer_id": customer_id,
            "name": "Jane Smith",
            "email": "jane@example.com",
            "account_tier": "premium"
        }
        return [types.TextContent(type="text", text=json.dumps(result))]

    elif name == "lookup_order":
        order_id = arguments.get("order_id")

        # Business error: order cannot be cancelled
        if order_id == "ORD-SHIPPED":
            return [types.TextContent(
                type="text",
                text=json.dumps({
                    "errorCategory": "business",
                    "isRetryable": False,
                    "description": "Order ORD-SHIPPED cannot be cancelled because it has already been dispatched.",
                    "customerMessage": "I'm unable to cancel this order as it has already been shipped. I can help you arrange a return once it arrives."
                })
            )]

        result = {
            "order_id": order_id,
            "status": "shipped",
            "item": "Laptop Stand",
            "delivery_date": "2026-05-08"
        }
        return [types.TextContent(type="text", text=json.dumps(result))]

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())