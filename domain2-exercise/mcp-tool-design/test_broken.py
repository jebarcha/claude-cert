import json

# Simulate the broken tool handlers directly from server_broken.py

def call_get_customer(customer_id):
    """Simulate get_customer tool from broken version"""
    # Simulate returning customer data
    result = {
        "customer_id": customer_id,
        "name": "Jane Smith",
        "email": "jane@example.com",
        "account_tier": "premium"
    }
    return result

def call_lookup_order(order_id):
    """Simulate lookup_order tool from broken version"""
    # Simulate returning order data
    result = {
        "order_id": order_id,
        "status": "shipped",
        "item": "Laptop Stand",
        "delivery_date": "2026-05-08"
    }
    return result

def run_tests():
    print("=" * 70)
    print("BROKEN VERSION - Tool Descriptions")
    print("=" * 70)
    print("\nget_customer description: 'Retrieves customer information'")
    print("lookup_order description: 'Retrieves order information'")
    print("\nPROBLEM: Both descriptions are nearly identical.")
    print("Claude cannot clearly differentiate which tool to use.\n")

    print("=" * 70)
    print("EXERCISE 1: Tool Differentiation Tests (BROKEN)")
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
        print("WARNING: With vague descriptions, Claude might call get_customer instead!")
        result = call_lookup_order(order_id)
        print(f"Response: {json.dumps(result, indent=2)}")

    print("\n" + "=" * 70)
    print("EXERCISE 2: Error Handling Tests (BROKEN)")
    print("=" * 70)

    exercise2_tests = [
        ("get_customer", "CUST-TIMEOUT", "TRANSIENT: timeout"),
        ("get_customer", "12345", "VALIDATION: format error"),
        ("get_customer", "CUST-RESTRICTED", "PERMISSION: access denied"),
        ("get_customer", "CUST-NOTFOUND", "VALID EMPTY: no record"),
        ("lookup_order", "ORD-SHIPPED", "BUSINESS ERROR: cannot cancel"),
    ]

    for tool_name, input_id, description in exercise2_tests:
        print(f"\n{description}")
        print(f"Input: {input_id}")

        if tool_name == "get_customer":
            result = call_get_customer(input_id)
        else:
            result = call_lookup_order(input_id)

        print(f"Response: {json.dumps(result, indent=2)}")

        # Show the problem
        print("\nPROBLEM: Broken version does NOT handle errors at all!")
        if "errorCategory" not in result and "isRetryable" not in result:
            print("[FAIL] No error categorization - Claude won't know how to respond")
            print("[FAIL] No retry guidance - Claude can't determine if retry is safe")

if __name__ == "__main__":
    run_tests()
