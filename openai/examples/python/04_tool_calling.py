"""Two-turn tool calling and json_schema structured output with the OpenAI Python client.

Start the server first:
    sh openai/start.sh --model-file models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu
"""
import json
import os

from openai import OpenAI

MODEL = "qwen3-4b"
TOOL_QUESTION = "What is the current weather in Shanghai in celsius?"
SCHEMA_QUESTION = "Extract the city, country, and population_millions for Tokyo."

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather for a city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name"},
                    "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
                },
                "required": ["city"],
            },
        },
    }
]

CITY_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "city_info",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string"},
                "country": {"type": "string"},
                "population_millions": {"type": "number"},
            },
            "required": ["city", "country", "population_millions"],
            "additionalProperties": False,
        },
    },
}


def run_tool(name, arguments_json):
    args = json.loads(arguments_json) if arguments_json else {}
    if name == "get_weather":
        return json.dumps({
            "city": args.get("city", "Shanghai"),
            "temperature": 22,
            "unit": args.get("unit", "celsius"),
            "condition": "sunny",
        })
    return json.dumps({"error": f"unknown tool: {name}"})


def main():
    client = OpenAI(
        base_url=os.environ.get("OPENAI_BASE_URL", "http://localhost:7860/v1"),
        api_key=os.environ.get("OPENAI_API_KEY", "not-needed-on-localhost"),
    )

    print("=== Part 1: Two-turn tool calling ===")
    messages = [{"role": "user", "content": TOOL_QUESTION}]
    print(f"User: {TOOL_QUESTION}")
    turn1 = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
        max_tokens=256,
        temperature=0.7,
        top_p=0.8,
        extra_body={"top_k": 20},
    )
    choice = turn1.choices[0]
    print(f"Turn 1 finish_reason: {choice.finish_reason}")
    tool_calls = choice.message.tool_calls or []
    print("Turn 1 tool_calls:", [{"id": c.id, "name": c.function.name, "arguments": c.function.arguments} for c in tool_calls])

    if tool_calls:
        messages.append({
            "role": "assistant",
            "content": choice.message.content or "",
            "tool_calls": [
                {
                    "id": c.id,
                    "type": "function",
                    "function": {"name": c.function.name, "arguments": c.function.arguments},
                }
                for c in tool_calls
            ],
        })
        for c in tool_calls:
            output = run_tool(c.function.name, c.function.arguments)
            print(f"Tool result ({c.function.name}): {output}")
            messages.append({"role": "tool", "tool_call_id": c.id, "content": output})
        turn2 = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            max_tokens=256,
            temperature=0.7,
            top_p=0.8,
            extra_body={"top_k": 20},
        )
        print(f"Assistant: {turn2.choices[0].message.content}")
        print(f"Turn 2 finish_reason: {turn2.choices[0].finish_reason}")

    print("\n=== Part 2: Structured output (json_schema) ===")
    print(f"User: {SCHEMA_QUESTION}")
    structured = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": SCHEMA_QUESTION}],
        response_format=CITY_SCHEMA,
        max_tokens=128,
        temperature=0.7,
        top_p=0.8,
        extra_body={"top_k": 20},
    )
    text = structured.choices[0].message.content
    parsed = json.loads(text)
    print(f"JSON: {text}")
    print(f"Parsed: {parsed} [{structured.choices[0].finish_reason}]")


if __name__ == "__main__":
    main()
