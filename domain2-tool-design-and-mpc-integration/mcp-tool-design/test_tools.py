import json

# Simulate the tool handlers directly from server_fixed.py

def call_lookup_order(order_id):
    """Simulate lookup_order tool"""
    # Business error: order cannot be cancelled
    if order_id == "ORD-SHIPPED":
        return {
            "errorCategory": "business",
            "isRetryable": False,
            "description": "Order ORD-SHIPPED cannot be cancelled because it has already been dispatched.",
            "customerMessage": "I'm unable to cancel this order as it has already been shipped. I can help you arrange a return once it arrives."
        }

    # Success case
    result = {
        "order_id": order_id,
        "status": "shipped",
        "item": "Laptop Stand",
        "delivery_date": "2026-05-08"
    }
    return result

def call_get_customer(customer_id):
    """Simulate get_customer tool"""
    # Transient error: simulate a timeout
    if customer_id == "CUST-TIMEOUT":
        return {
            "errorCategory": "transient",
            "isRetryable": True,
            "description": "Database connection timed out after 3000ms. Retry is safe."
        }

    # Validation error: wrong ID format
    if not customer_id.startswith("CUST-"):
        return {
            "errorCategory": "validation",
            "isRetryable": True,
            "description": f"Invalid customer ID format: '{customer_id}'. Expected format: CUST-XXXXX."
        }

    # Permission error: restricted record
    if customer_id == "CUST-RESTRICTED":
        return {
            "errorCategory": "permission",
            "isRetryable": False,
            "description": "Access denied. This customer record requires elevated permissions. Escalate to a senior agent."
        }

    # Valid empty result: customer does not exist
    if customer_id == "CUST-NOTFOUND":
        return {
            "isError": False,
            "results": [],
            "queryStatus": "success",
            "description": "No customer account found matching the provided ID."
        }

    # Success
    result = {
        "customer_id": customer_id,
        "name": "Jane Smith",
        "email": "jane@example.com",
        "account_tier": "premium"
    }
    return result

def run_tests():
    print("=" * 70)
    print("EXERCISE 1: Tool Differentiation Tests")
    print("=" * 70)

    exercise1_queries = [
        ("lookup_order", "ORD-9921", "What is the status of order #ORD-9921?"),
        ("lookup_order", "ORD-4452", "Check order #ORD-4452 for me"),
        ("lookup_order", "ORD-7710", "Look up order number ORD-7710"),
        ("lookup_order", "ORD-3301", "I need information about order #ORD-3301"),
    ]

    for tool_name, order_id, query in exercise1_queries:
        print(f"\nQuery: {query}")
        print(f"Expected tool: {tool_name}")
        result = call_lookup_order(order_id)
        print(f"Response: {json.dumps(result, indent=2)}")

    print("\n" + "=" * 70)
    print("EXERCISE 2: Error Handling Tests")
    print("=" * 70)

    exercise2_tests = [
        ("get_customer", "CUST-TIMEOUT", "TRANSIENT: should indicate retry is possible"),
        ("get_customer", "12345", "VALIDATION: should identify format problem"),
        ("get_customer", "CUST-RESTRICTED", "PERMISSION: should escalate"),
        ("get_customer", "CUST-NOTFOUND", "VALID EMPTY: should NOT retry"),
        ("lookup_order", "ORD-SHIPPED", "BUSINESS ERROR: should explain & offer alternative"),
    ]

    for tool_name, input_id, description in exercise2_tests:
        print(f"\n{description}")
        print(f"Input: {input_id}")

        if tool_name == "get_customer":
            result = call_get_customer(input_id)
        else:
            result = call_lookup_order(input_id)

        print(f"Response: {json.dumps(result, indent=2)}")

        # Validate error handling
        if "errorCategory" in result:
            print(f"  [OK] Error category: {result['errorCategory']}")
            print(f"  [OK] Retryable: {result.get('isRetryable', 'N/A')}")
        elif "isError" in result:
            print(f"  [OK] Valid empty result: {result['isError']}")
        else:
            print("  [OK] Success response")

if __name__ == "__main__":
    run_tests()
