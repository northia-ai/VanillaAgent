from langchain_core.tools import tool


# =========================
# Tool (Docstring Otimizada)
# =========================
@tool("get_profession")
def get_profession(name: str) -> str:
    """
    Returns the profession of a person given their name.

    Args
    ----
    name : str
        The person's name.

    Returns
    -------
    str
        The profession associated with the given name.
    """
    professions = {
        "Danilo": "Engenheiro",
        "Marina": "Empresária",
    }
    return professions.get(name, "Desconhecida")
