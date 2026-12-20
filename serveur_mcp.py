"""Bonus. Serveur local sur entrée et sortie standard, limité à la lecture des notes."""
from mcp.server.fastmcp import FastMCP
from base import rechercher_notes

mcp = FastMCP("Atelier Python")


@mcp.tool()
def consulter_notes(question: str) -> dict:
    """Donne les résultats fictifs de l'atelier Python. Exemple : moyenne de Lina en calcul."""
    return rechercher_notes(question)


if __name__ == "__main__":
    mcp.run(transport="stdio")
