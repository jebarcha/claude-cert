# case_facts.py
# This module owns the case facts block.
# It is NEVER summarised. It is injected verbatim into every agent prompt.

CASE_FACTS = {
    "customer": "Jane Doe",
    "email": "jane@example.com",
    "account_id": "ACC-00412",
    "query": "What is the current global EV market share figure?",
    "session_id": "SESSION-2024-001",
    "priority": "high"
}


def get_case_facts_block() -> str:
    """
    Returns the case facts as a formatted block for injection into prompts.
    This function is called by every agent. The block never changes.
    """
    return f"""
=== CASE FACTS (do not modify or summarise) ===
Customer:   {CASE_FACTS['customer']}
Email:      {CASE_FACTS['email']}
Account:    {CASE_FACTS['account_id']}
Query:      {CASE_FACTS['query']}
Session:    {CASE_FACTS['session_id']}
Priority:   {CASE_FACTS['priority']}
================================================
"""
