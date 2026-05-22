from coordinator import run_coordinator

if __name__ == "__main__":
    # Multi-concern request — requires both subagents
    request = {
        "topic": "renewable energy investment trends",
        "document": "Global Energy Policy Review 2024"
    }

    print("=" * 60)
    print("DOMAIN 1 EXERCISE — Multi-Agent Research System")
    print("=" * 60)

    result = run_coordinator(request)

    print("\n" + "=" * 60)
    print("FINAL SYNTHESISED REPORT")
    print("=" * 60)
    print(result)
