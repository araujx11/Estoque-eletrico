"""Regras de negócio compartilhadas entre as rotas (Sprint 08).

RN25 — Unidades que se contam por inteiros (un, cx, rolo, barra, pç, par) só aceitam quantidades inteiras;
m, kg e L aceitam até 3 casas decimais. Vale para estoque, entradas, ajustes, devoluções e pedidos.
"""
from decimal import Decimal

from fastapi import HTTPException

UNIDADES_INTEIRAS = frozenset({"un", "cx", "rolo", "barra", "pç", "par"})


def eh_inteira(quantidade: Decimal) -> bool:
    return quantidade == quantidade.to_integral_value()


def mensagem_inteira(unidade: str, campo: str = "Quantidade") -> str:
    return f"{campo}: a unidade «{unidade}» só aceita quantidades inteiras (sem casas decimais)"


def exigir_quantidade_da_unidade(unidade: str, quantidade: Decimal, campo: str = "Quantidade") -> None:
    """422 quando a unidade é contada em inteiros e a quantidade tem fração."""
    if unidade in UNIDADES_INTEIRAS and not eh_inteira(quantidade):
        raise HTTPException(422, mensagem_inteira(unidade, campo))
