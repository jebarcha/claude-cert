# Excercise 1
Open Claude Desktop or the Claude CLI and ask these queries one at a time. Write down which tool Claude calls each time:
```
"What is the status of order #ORD-9921?"
"Check order #ORD-4452 for me"
"Look up order number ORD-7710"
"I need information about order #ORD-3301"
```

# Excercise 2
Run these queries and observe how Claude handles each response:
```
# Transient — should indicate retry is possible
"Look up customer CUST-TIMEOUT"

# Validation — should identify the format problem
"Look up customer 12345"

# Permission — should escalate
"Look up customer CUST-RESTRICTED"

# Valid empty result — should NOT retry
"Look up customer CUST-NOTFOUND"

# Business error — should explain and offer alternative
"Cancel order ORD-SHIPPED"
```