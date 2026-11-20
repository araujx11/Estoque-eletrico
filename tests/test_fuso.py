"""Sprint 09 — achado 9: o «dia» do usuário é o do fuso do negócio (UTC-3), não o do UTC.

Cenário: um pedido criado às 22h30 de 10/03 em Recife é gravado como 01h30 de 11/03 em UTC. Antes da correção ele
aparecia no dia 11 nos filtros, nos relatórios por dia e nos CSVs.
"""
import csv
import io
from datetime import datetime

from app.core.fuso import inicio_do_dia_em_utc, utc_para_local
from app.models import StatusRequisicao as S
from tests.helpers import criar_requisicao

NOITE_LOCAL = datetime(2026, 3, 11, 1, 30)        # 22h30 do dia 10, em UTC-3


def test_conversoes_de_fuso():
    assert utc_para_local(NOITE_LOCAL) == datetime(2026, 3, 10, 22, 30)
    assert inicio_do_dia_em_utc(datetime(2026, 3, 10).date()) == datetime(2026, 3, 10, 3, 0)


async def _pedido_da_noite(contas, SessionTeste):
    return await criar_requisicao(SessionTeste, contas["obra_a"]["id"], contas["material"]["id"], 5, atendida=5,
                                  status=S.APROVADA, criado_em=NOITE_LOCAL, processado_em=NOITE_LOCAL)


async def test_relatorio_por_dia_usa_o_dia_do_negocio(client, contas, SessionTeste):
    await _pedido_da_noite(contas, SessionTeste)
    r = await client.get("/relatorios/requisicoes-por-periodo", headers=contas["gestor"])
    assert [i["periodo"] for i in r.json()["itens"]] == ["2026-03-10"]


async def test_filtro_de_data_inclui_a_noite_do_dia_local(client, contas, SessionTeste):
    await _pedido_da_noite(contas, SessionTeste)
    g = contas["gestor"]
    dia10 = await client.get("/relatorios/consumo", headers=g, params={"de": "2026-03-10", "ate": "2026-03-10"})
    dia11 = await client.get("/relatorios/consumo", headers=g, params={"de": "2026-03-11", "ate": "2026-03-11"})
    assert dia10.json()["total"] == 1 and dia11.json()["total"] == 0


async def test_historico_de_movimentacoes_respeita_o_dia_local(client, contas, SessionTeste):
    from sqlalchemy import update
    from app.models import MovimentacaoEstoque
    async with SessionTeste() as db:
        await db.execute(update(MovimentacaoEstoque).values(criado_em=NOITE_LOCAL))
        await db.commit()
    a = contas["almox"]
    assert (await client.get("/movimentacoes", headers=a, params={"de": "2026-03-10", "ate": "2026-03-10"})).json()["total"] == 1
    assert (await client.get("/movimentacoes", headers=a, params={"de": "2026-03-11", "ate": "2026-03-11"})).json()["total"] == 0


async def test_csv_mostra_o_horario_local(client, contas, SessionTeste):
    from sqlalchemy import update
    from app.models import MovimentacaoEstoque
    async with SessionTeste() as db:
        await db.execute(update(MovimentacaoEstoque).values(criado_em=NOITE_LOCAL))
        await db.commit()
    r = await client.get("/movimentacoes", headers=contas["almox"], params={"formato": "csv"})
    linhas = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig")), delimiter=";"))
    assert linhas[1][0] == "10/03/2026 22:30"                 # antes da correção: 11/03/2026 01:30


async def test_dashboard_agrupa_pelo_dia_local(client, contas, SessionTeste):
    await _pedido_da_noite(contas, SessionTeste)
    d = (await client.get("/dashboard/completo", headers=contas["gestor"], params={"periodo": "todos"})).json()
    assert [x["data"] for x in d["por_dia"]] == ["2026-03-10"]
