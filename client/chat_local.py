"""
Chat med en lokal språkmodell (Ollama) som bruker MCP-serveren.

Modellen kjører på din egen maskin. Det koster ingenting per spørsmål,
og ingen data sendes ut av maskinen.

Forutsetninger:
    1. MCP-serveren kjører (docker compose up)
    2. Ollama kjører, og en modell som støtter verktøy er lastet ned,
       f.eks.:  ollama pull qwen3:4b

Kjør:
    python client/chat_local.py
"""

import asyncio
import os

import ollama
from mcp import Client

MCP_URL = "http://localhost:8000/mcp"
MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:4b")

SYSTEM_PROMPT = (
    "You are an assistant for a car salesperson. Always use the tools to find facts about cars. "
    "Never make up numbers: only use values returned by the tools. Answer in Norwegian."
)


async def main():
    async with Client(MCP_URL) as mcp_client:
        # Hent verktøyene fra MCP-serveren og gjør dem om til formatet Ollama forventer
        mcp_tools = await mcp_client.list_tools()
        tools = []
        for tool in mcp_tools.tools:
            tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            })

        llm = ollama.AsyncClient()
        print(f"Modell: {MODEL}. Skriv et spørsmål (tom linje avslutter).\n")
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        while True:
            # input() og modellen kan bruke lang tid. De kjøres med await, slik at
            # forbindelsen til MCP-serveren holdes ved like mens vi venter.
            question = (await asyncio.to_thread(input, "Du: ")).strip()
            if not question:
                break
            messages.append({"role": "user", "content": question})

            # Modellen kan be om flere verktøykall før den svarer
            while True:
                response = await llm.chat(model=MODEL, messages=messages, tools=tools)
                messages.append(response.message)

                if not response.message.tool_calls:
                    break

                for call in response.message.tool_calls:
                    name = call.function.name
                    args = dict(call.function.arguments)
                    print(f"  [MCP-kall] {name}({args})")

                    result = await mcp_client.call_tool(name, args)
                    text = "\n".join(block.text for block in result.content)
                    messages.append({"role": "tool", "tool_name": name, "content": text})

            print(f"\nAssistent: {response.message.content}\n")


asyncio.run(main())
