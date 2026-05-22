# run.py
# Entry point. Run this file.
# Toggle simulate_timeout to test error propagation.

import coordinator
import json

print("\n" + "="*60)
print("TEST 1: Normal run (both sources available)")
print("="*60)
result_normal = coordinator.run(simulate_timeout=False)

print("\n" + "="*60)
print("TEST 2: Timeout simulation (Source B unavailable)")
print("="*60)
result_timeout = coordinator.run(simulate_timeout=True)

# Save full outputs for inspection
with open("output_normal.json", "w") as f:
    json.dump(result_normal, f, indent=2)

with open("output_timeout.json", "w") as f:
    json.dump(result_timeout, f, indent=2)

print("\n" + "="*60)
print("DONE. Full outputs saved to:")
print("  output_normal.json")
print("  output_timeout.json")
print("="*60)
