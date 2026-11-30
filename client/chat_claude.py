"""
MCP-klient med språkmodell (Claude via Anthropic API).

Dette er den "ekte" bruken av MCP: brukeren stiller et spørsmål på vanlig
språk, språkmodellen bestemmer selv hvilke verktøy den vil bruke, og
klienten utfører kallene mot MCP-serveren.

Krever en API-nøkkel:
    export ANTHROPIC_API_KEY=...
    python client/chat_claude.py
"""

import asyncio
import json
import os

from anthropic import AsyncAnthropic
from mcp import Client

MCP_URL = os.environ.get("MCP_URL", "http://localhost:8000/mcp")
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")

SYSTEM_PROMPT = (
    "You are an assistant for a car salesperson. Use the available tools to answer. "
    "Highlight the positive properties of the cars, but never make up numbers: "
    "only use values returned by the tools. Answer in Norwegian."
)


async def main():
    llm = AsyncAnthropic()  # leser ANTHROPIC_API_KEY fra miljøvariabler

    async with Client(MCP_URL) as mcp_client:
        # Hent verktøyene fra MCP-serveren og oversett til formatet Anthropic API forventer
        mcp_tools = await mcp_client.list_tools()
        tools = [
            {"name": t.name, "description": t.description, "input_schema": t.input_schema}
            for t in mcp_tools.tools
        ]
        print(f"Koblet til {MCP_URL}. Verktøy: {[t['name'] for t in tools]}")
        print("Skriv et spørsmål (tom linje for å avslutte).\n")

        messages = []
        while True:
            question = input("Du: ").strip()
            if not question:
                break
            messages.append({"role": "user", "content": question})

            # Agent-løkke: modellen kan be om flere verktøykall før den svarer
            while True:
                response = await llm.messages.create(
                    model=MODEL,
                    max_tokens=2000,
                    system=SYSTEM_PROMPT,
                    tools=tools,
                    messages=messages,
                )
                messages.append({"role": "assistant", "content": response.content})

                if response.stop_reason != "tool_use":
                    break

                # Utfør hvert verktøykall modellen ba om, mot MCP-serveren
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        print(f"  [MCP-kall] {block.name}({json.dumps(block.input, ensure_ascii=False)})")
                        result = await mcp_client.call_tool(block.name, block.input)
                        text = "\n".join(c.text for c in result.content if c.type == "text")
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": text,
                            "is_error": result.is_error,
                        })
                messages.append({"role": "user", "content": tool_results})

            answer = "".join(b.text for b in response.content if b.type == "text")
            print(f"\nAssistent: {answer}\n")


asyncio.run(main())
