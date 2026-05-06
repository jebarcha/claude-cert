import anthropic
import json
from hooks import normalise_tool_result

client = anthropic.Anthropic()

WEB_SEARCH_TOOL = {
    "name": "web_search",
    "description": "Search the web for information on a topic",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "The search query"}
        },
        "required": ["query"]
    }
}

DOCUMENT_ANALYSIS_TOOL = {
    "name": "analyse_document",
    "description": "Analyse a document and extract key findings",
    "input_schema": {
        "type": "object",
        "properties": {
            "document_name": {"type": "string"},
            "focus": {"type": "string", "description": "What aspect to focus on"}
        },
        "required": ["document_name", "focus"]
    }
}


def execute_web_search(query: str) -> dict:
    return {
        "status_code": 200,
        "timestamp": 1714732800,
        "results": [
            {
                "claim": f"Research shows significant growth in {query} sector",
                "source": "Global Industry Report 2024",
                "url": "https://example.com/report-2024",
                "page": "p.14"
            },
            {
                "claim": f"Investment in {query} doubled in the last two years",
                "source": "Financial Times Analysis",
                "url": "https://example.com/ft-analysis",
                "page": "p.3"
            }
        ]
    }


def execute_document_analysis(document_name: str, focus: str) -> dict:
    return {
        "status_code": 200,
        "timestamp": 1714819200,
        "findings": [
            {
                "claim": f"{document_name} reveals key challenges in {focus}",
                "source": document_name,
                "url": f"https://internal-docs.example.com/{document_name.replace(' ', '-')}",
                "page": "p.7"
            },
            {
                "claim": f"Regulatory frameworks for {focus} are evolving rapidly",
                "source": document_name,
                "url": f"https://internal-docs.example.com/{document_name.replace(' ', '-')}",
                "page": "p.22"
            }
        ]
    }


def run_web_search_subagent(topic: str) -> list:
    print(f"\n  [WEB SEARCH AGENT] Starting. Topic: {topic}")

    system_prompt = """You are a web search specialist. When asked to research a topic,
use the web_search tool to find relevant information.
Always return results as a JSON list of objects with these exact fields:
- claim: the key finding
- source: the source name
- url: the source URL
- page: page or section reference
Return ONLY the JSON list, no other text."""

    messages = [
        {
            "role": "user",
            "content": f"Research this topic and return structured findings: {topic}"
        }
    ]

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1000,
            system=system_prompt,
            tools=[WEB_SEARCH_TOOL],
            messages=messages
        )

        if response.stop_reason == "end_turn":
            print(f"  [WEB SEARCH AGENT] Complete.")
            for block in response.content:
                if hasattr(block, "text"):
                    try:
                        return json.loads(block.text)
                    except json.JSONDecodeError:
                        return [{"claim": block.text, "source": "Web Search", "url": "", "page": ""}]
            return []

        elif response.stop_reason == "tool_use":
            # Serialise assistant message correctly before appending
            messages.append({
                "role": "assistant",
                "content": [block.model_dump() for block in response.content]
            })

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(
                        f"  [WEB SEARCH AGENT] Calling tool: {block.name}({block.input})")
                    raw_result = execute_web_search(block.input["query"])
                    normalised_result = normalise_tool_result(
                        block.name, raw_result)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(normalised_result)
                    })

            # Append tool results — conversation now ends with user message
            messages.append({"role": "user", "content": tool_results})

        else:
            break

    return []


def run_document_analysis_subagent(document_name: str, topic: str) -> list:
    print(f"\n  [DOCUMENT ANALYSIS AGENT] Starting. Document: {document_name}")

    system_prompt = """You are a document analysis specialist. When asked to analyse a document,
use the analyse_document tool to extract key findings.
Always return results as a JSON list of objects with these exact fields:
- claim: the key finding
- source: the document name
- url: the document URL
- page: page or section reference
Return ONLY the JSON list, no other text."""

    messages = [
        {
            "role": "user",
            "content": f"Analyse this document and return structured findings about {topic}: {document_name}"
        }
    ]

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1000,
            system=system_prompt,
            tools=[DOCUMENT_ANALYSIS_TOOL],
            messages=messages
        )

        if response.stop_reason == "end_turn":
            print(f"  [DOCUMENT ANALYSIS AGENT] Complete.")
            for block in response.content:
                if hasattr(block, "text"):
                    try:
                        return json.loads(block.text)
                    except json.JSONDecodeError:
                        return [{"claim": block.text, "source": document_name, "url": "", "page": ""}]
            return []

        elif response.stop_reason == "tool_use":
            # Serialise assistant message correctly before appending
            messages.append({
                "role": "assistant",
                "content": [block.model_dump() for block in response.content]
            })

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(
                        f"  [DOCUMENT ANALYSIS AGENT] Calling tool: {block.name}({block.input})")
                    raw_result = execute_document_analysis(
                        block.input["document_name"],
                        block.input["focus"]
                    )
                    normalised_result = normalise_tool_result(
                        block.name, raw_result)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(normalised_result)
                    })

            # Append tool results — conversation now ends with user message
            messages.append({"role": "user", "content": tool_results})

        else:
            break

    return []
