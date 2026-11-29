"""
Enkel MCP-klient uten språkmodell.

Kobler til serveren, lister verktøyene og kaller hvert av dem.
Viser at serveren svarer, og hvordan et MCP-kall ser ut.

Start serveren først (docker compose up), og kjør så:
    python client/demo_client.py
"""

import asyncio

from mcp import Client

MCP_URL = "http://localhost:8000/mcp"

# Verktøyene som skal kalles, og argumentene de får
CALLS = [
    ("most_fuel_efficient", {"x": 3}),
    ("most_horsepower", {"x": 3}),
    ("origin_statistics", {}),
    ("better_than_expected", {"x": 3}),
    ("search_cars", {"name": "volvo"}),
    ("car_highlights", {"car_id": 360}),
]


async def main():
    async with Client(MCP_URL) as client:
        # 1. Spør serveren hvilke verktøy den har (MCP-metoden tools/list)
        tools = await client.list_tools()
        print("Verktøy på serveren:")
        for tool in tools.tools:
            print(f"  - {tool.name}")

        # 2. Kall hvert verktøy (MCP-metoden tools/call) og skriv ut svaret
        for name, args in CALLS:
            print(f"\n=== {name}({args}) ===")
            result = await client.call_tool(name, args)
            for block in result.content:
                print(" ".join(block.text.split()))  # én linje per bil


asyncio.run(main())
