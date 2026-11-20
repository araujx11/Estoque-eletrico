"""Fuso horário do negócio (achado 9).

O banco guarda todos os horários em UTC (datetime sem fuso). A empresa trabalha em Recife (UTC-3, sem horário de verão),
então «o dia 18» do usuário vai das 03h00 UTC do dia 18 às 03h00 UTC do dia 19. Este módulo converte nos três pontos em que o
«dia» importa: filtros de data, agrupamento por dia nos relatórios e no dashboard, e os horários dos arquivos CSV.
O deslocamento vem de `FUSO_HORAS` (padrão -3).
"""
from datetime import date, datetime, time, timedelta, timezone

from app.core.config import FUSO_HORAS

DESLOCAMENTO = timedelta(hours=FUSO_HORAS)


def utc_para_local(valor: datetime) -> datetime:
    """Horário gravado (UTC sem fuso) -> horário do negócio (sem fuso)."""
    return valor + DESLOCAMENTO


def hoje_local() -> date:
    return utc_para_local(datetime.now(timezone.utc).replace(tzinfo=None)).date()


def inicio_do_dia_em_utc(dia: date) -> datetime:
    """Meia-noite do dia do negócio, expressa em UTC (é o que se compara com as colunas do banco)."""
    return datetime.combine(dia, time.min) - DESLOCAMENTO


def coluna_local(coluna):
    """Expressão SQL: a coluna em UTC deslocada para o horário do negócio (usada em date_trunc)."""
    return coluna + DESLOCAMENTO
