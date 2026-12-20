import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    serveur = StdioServerParameters(command=sys.executable,
                                  args=[str(Path(__file__).with_name("serveur_mcp.py"))])
    async with stdio_client(serveur) as (lecture, ecriture):
        async with ClientSession(lecture, ecriture) as client:
            await client.initialize()
            print([outil.name for outil in (await client.list_tools()).tools])
            retour = await client.call_tool("consulter_notes", {"question":"Moyenne de Lina en calcul"})
            assert not retour.isError and "13/20" in retour.content[0].text
            print(retour.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
