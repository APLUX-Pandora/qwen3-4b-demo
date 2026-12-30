"""Two-turn tool calling with DynamicCache KV reuse and json_schema structured output."""
import json
from pathlib import Path

from pandora_qwen3_4b import DynamicCache, LanguageModel

MODEL_FILE = Path(__file__).resolve().parents[2] / "models" / "targets" / "pnpu" / "Qwen3-4B-Q4_K_M.pnpu"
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
    with LanguageModel.from_pretrained(MODEL_FILE) as model:
        print("=== Part 1: Two-turn tool calling (DynamicCache) ===")
        with DynamicCache() as cache:
            print(f"User: {TOOL_QUESTION}")
            with model.generate_stream(
                [{"role": "user", "content": TOOL_QUESTION}],
                tools=TOOLS,
                tool_choice="auto",
                max_new_tokens=256,
                do_sample=True,
                temperature=0.7,
                top_p=0.8,
                top_k=20,
                past_key_values=cache,
            ) as stream:
                for update in stream:
                    for tc_delta in update.tool_call_deltas:
                        print(f"Tool delta: {tc_delta}")
                turn1 = stream.result
            print(f"Turn 1 finish_reason: {turn1.finish_reason}")
            print(f"Turn 1 tool_calls: {list(turn1.tool_calls)}")

            if turn1.tool_calls:
                tool_messages = []
                for tc in turn1.tool_calls:
                    output = run_tool(tc["name"], tc["arguments"])
                    print(f"Tool result ({tc['name']}): {output}")
                    tool_messages.append({"role": "tool", "tool_call_id": tc["id"], "content": output})
                turn2 = model.generate(
                    tool_messages,
                    tools=TOOLS,
                    max_new_tokens=256,
                    do_sample=True,
                    temperature=0.7,
                    top_p=0.8,
                    top_k=20,
                    past_key_values=cache,
                )
                stats = turn2.statistics
                print(f"Assistant: {turn2.text}")
                print(
                    f"Turn 2 finish_reason: {turn2.finish_reason} "
                    f"(cached {stats['cached_tokens']}, new {stats['new_prefill_tokens']})"
                )

        print("\n=== Part 2: Structured output (json_schema) ===")
        print(f"User: {SCHEMA_QUESTION}")
        structured = model.generate(
            [{"role": "user", "content": SCHEMA_QUESTION}],
            response_format=CITY_SCHEMA,
            max_new_tokens=128,
            do_sample=True,
            temperature=0.7,
            top_p=0.8,
            top_k=20,
        )
        parsed = json.loads(structured.text)
        print(f"JSON: {structured.text}")
        print(f"Parsed: {parsed} [{structured.finish_reason}]")


if __name__ == "__main__":
    main()
