"""Sprint 07: relatório de movimentações, exportação CSV do histórico e da auditoria, busca global e dashboard."""
import csv
import io

from tests.helpers import criar_requisicao, processar


async def _movimentar(client, contas):
    """Entrada de 50 e ajuste de -5 sobre o material da conta (que já nasce com 100)."""
    a = contas["almox"]
    mid, obra = contas["material"]["id"], contas["obra_a"]["id"]
    assert (await client.post("/movimentacoes/entrada", headers=a, json={"material_id": mid, "quantidade": 50, "observacao": "NF 777"})).status_code == 201
    assert (await client.post("/movimentacoes/ajuste", headers=a, json={"material_id": mid, "quantidade": -5, "observacao": "contagem"})).status_code == 201
    return mid, obra


async def _saida_e_devolucao(client, contas, SessionTeste):
    mid, obra = await _movimentar(client, contas)
    rid = await criar_requisicao(SessionTeste, obra, mid, 30)   # saída de 30 gravada pelo mesmo caminho dos workers
    await processar(SessionTeste, rid)
    r = await client.post("/movimentacoes/devolucao", headers=contas["almox"], json={
        "material_id": mid, "obra_id": obra, "quantidade": 10, "observacao": "sobra da obra"})
    assert r.status_code == 201, r.text
    return mid, obra


def _csv(resposta):
    assert resposta.status_code == 200, resposta.text
    assert resposta.headers["content-type"].startswith("text/csv")
    return list(csv.reader(io.StringIO(resposta.content.decode("utf-8-sig")), delimiter=";"))


# ---------------------------------------------------------------- relatório de movimentações

async def test_relatorio_movimentacoes_consolida_por_tipo(client, contas, SessionTeste):
    await _saida_e_devolucao(client, contas, SessionTeste)
    r = await client.get("/relatorios/movimentacoes", headers=contas["gestor"])
    assert r.status_code == 200, r.text
    t = r.json()
    linha = next(i for i in t["itens"] if i["material"] == "Cabo 10mm2")
    # entradas: 100 inicial + 50; saída 30; devolução 10; ajuste -5; estoque = 100+50-5-30+10 = 125
    assert (linha["entradas"], linha["saidas"], linha["devolucoes"], linha["ajustes"]) == (150, 30, 10, -5)
    assert linha["variacao_liquida"] == 125 and linha["estoque_atual"] == 125 and linha["movimentacoes"] == 5
    assert [c["chave"] for c in t["colunas"]][:2] == ["material", "unidade"]


async def test_relatorio_movimentacoes_filtros_e_permissoes(client, contas, SessionTeste):
    await _saida_e_devolucao(client, contas, SessionTeste)
    g = contas["gestor"]
    assert (await client.get("/relatorios/movimentacoes", headers=g, params={"busca": "inexistente"})).json()["total"] == 0
    assert (await client.get("/relatorios/movimentacoes", headers=g, params={"de": "2999-01-01"})).json()["total"] == 0
    assert (await client.get("/relatorios/movimentacoes", headers=g, params={"material_id": contas["material"]["id"]})).json()["total"] == 1
    assert (await client.get("/relatorios/movimentacoes", headers=contas["almox"])).status_code == 200
    assert (await client.get("/relatorios/movimentacoes", headers=contas["eng"])).status_code == 403


async def test_relatorio_movimentacoes_csv(client, contas, SessionTeste):
    await _saida_e_devolucao(client, contas, SessionTeste)
    linhas = _csv(await client.get("/relatorios/movimentacoes", headers=contas["gestor"], params={"formato": "csv"}))
    assert linhas[0][:4] == ["Material", "Unidade", "Entradas", "Saídas"]
    assert linhas[1][0] == "Cabo 10mm2" and linhas[1][2] == "150" and linhas[1][4] == "10"


# ---------------------------------------------------------------- CSV do histórico e da auditoria

async def test_historico_exporta_csv_com_os_filtros(client, contas, SessionTeste):
    await _saida_e_devolucao(client, contas, SessionTeste)
    todas = _csv(await client.get("/movimentacoes", headers=contas["almox"], params={"formato": "csv"}))
    assert todas[0] == ["Data", "Material", "Unidade", "Tipo", "Quantidade", "Saldo após", "Responsável", "Obra", "Observação"]
    assert len(todas) == 1 + 5                                   # entrada inicial, entrada, ajuste, saída, devolução
    so_dev = _csv(await client.get("/movimentacoes", headers=contas["almox"], params={"formato": "csv", "tipo": "devolucao"}))
    assert len(so_dev) == 2 and so_dev[1][3] == "Devolução" and so_dev[1][7] == "Obra A" and so_dev[1][8] == "sobra da obra"
    busca = _csv(await client.get("/movimentacoes", headers=contas["almox"], params={"formato": "csv", "busca": "NF 777"}))
    assert len(busca) == 2 and busca[1][3] == "Entrada"


async def test_historico_csv_nao_e_para_engenheiro(client, contas):
    assert (await client.get("/movimentacoes", headers=contas["eng"], params={"formato": "csv"})).status_code == 403


async def test_auditoria_exporta_csv_e_filtra_por_registro(client, contas, SessionTeste):
    mid, _ = await _saida_e_devolucao(client, contas, SessionTeste)
    g = contas["gestor"]
    linhas = _csv(await client.get("/auditoria", headers=g, params={"formato": "csv"}))
    assert linhas[0] == ["Quando", "Quem", "Ação", "Entidade", "Código", "Detalhes"]
    assert any(l[2] == "devolucao_estoque" for l in linhas[1:])
    # histórico de um registro só: tudo o que foi feito com este material
    r = await client.get("/auditoria", headers=g, params={"entidade": "material", "entidade_id": str(mid)})
    acoes = {i["acao"] for i in r.json()["itens"]}
    assert {"entrada_estoque", "ajuste_estoque", "devolucao_estoque"} <= acoes
    assert all(i["entidade_id"] == str(mid) for i in r.json()["itens"])
    assert (await client.get("/auditoria", headers=contas["almox"], params={"formato": "csv"})).status_code == 403


async def test_csv_neutraliza_formula_na_observacao(client, contas):
    mid = contas["material"]["id"]
    await client.post("/movimentacoes/entrada", headers=contas["almox"], json={"material_id": mid, "quantidade": 1, "observacao": "=1+1"})
    linhas = _csv(await client.get("/movimentacoes", headers=contas["almox"], params={"formato": "csv", "busca": "=1+1"}))
    assert linhas[1][8] == "'=1+1"


# ---------------------------------------------------------------- busca global

async def test_busca_global_gestor_acha_de_tudo(client, contas, SessionTeste):
    await _saida_e_devolucao(client, contas, SessionTeste)
    d = (await client.get("/busca", headers=contas["gestor"], params={"q": "obra"})).json()
    assert {o["nome"] for o in d["obras"]} == {"Obra A", "Obra B"}
    assert d["requisicoes"] and d["requisicoes"][0]["obra"] == "Obra A"
    d2 = (await client.get("/busca", headers=contas["gestor"], params={"q": "cabo"})).json()
    assert [m["nome"] for m in d2["materiais"]] == ["Cabo 10mm2"] and d2["movimentacoes"]
    d3 = (await client.get("/busca", headers=contas["gestor"], params={"q": "almox@"})).json()
    assert [u["email"] for u in d3["usuarios"]] == ["almox@teste.com"]
    assert d["total"] == len(d["materiais"]) + len(d["obras"]) + len(d["requisicoes"]) + len(d["movimentacoes"]) + len(d["usuarios"])


async def test_busca_respeita_o_perfil(client, contas, SessionTeste):
    await _saida_e_devolucao(client, contas, SessionTeste)
    eng = (await client.get("/busca", headers=contas["eng"], params={"q": "obra"})).json()
    assert [o["nome"] for o in eng["obras"]] == ["Obra A"]          # só a própria obra
    assert eng["movimentacoes"] == [] and eng["usuarios"] == []
    assert all(r["obra"] == "Obra A" for r in eng["requisicoes"])
    almox = (await client.get("/busca", headers=contas["almox"], params={"q": "almox@"})).json()
    assert almox["usuarios"] == []                                  # almoxarife não pesquisa usuários


async def test_busca_validacao_e_curingas(client, contas):
    g = contas["gestor"]
    assert (await client.get("/busca", headers=g, params={"q": "a"})).status_code == 422           # mínimo de 2 caracteres
    assert (await client.get("/busca", headers=g)).status_code == 422
    assert (await client.get("/busca", params={"q": "obra"})).status_code == 401                   # sem login
    # «%» e «_» são texto, não curinga: nenhum nome contém «%%» nem «_____»
    assert (await client.get("/busca", headers=g, params={"q": "%%"})).json()["total"] == 0
    assert (await client.get("/busca", headers=g, params={"q": "_____"})).json()["total"] == 0


async def test_busca_por_codigo_do_pedido(client, contas, SessionTeste):
    mid, obra = contas["material"]["id"], contas["obra_a"]["id"]
    rid = await criar_requisicao(SessionTeste, obra, mid, 5)
    d = (await client.get("/busca", headers=contas["gestor"], params={"q": rid[:8]})).json()
    assert [r["id"] for r in d["requisicoes"]] == [rid]


async def test_busca_ignora_inativos(client, contas):
    mid = contas["material"]["id"]
    await client.delete(f"/materiais/{mid}", headers=contas["gestor"])
    assert (await client.get("/busca", headers=contas["gestor"], params={"q": "cabo"})).json()["materiais"] == []


# ---------------------------------------------------------------- dashboard

async def test_dashboard_traz_devolucoes_e_atividade_recente(client, contas, SessionTeste):
    await _saida_e_devolucao(client, contas, SessionTeste)
    d = (await client.get("/dashboard/completo", headers=contas["almox"], params={"periodo": "todos"})).json()
    assert d["cards"]["devolucoes_periodo"] == 1
    assert d["movimentacoes_por_tipo"] == {"entrada": 2, "saida": 1, "ajuste": 1, "devolucao": 1}
    assert d["atividade_recente"][0]["tipo"] == "devolucao" and len(d["atividade_recente"]) == 5
    assert d["atividade_recente"][0]["responsavel"] == "Alma"


async def test_dashboard_do_engenheiro_nao_expoe_movimentacoes(client, contas, SessionTeste):
    await _saida_e_devolucao(client, contas, SessionTeste)
    d = (await client.get("/dashboard/completo", headers=contas["eng"])).json()
    assert d["movimentacoes_por_tipo"] is None and d["atividade_recente"] is None and d["cards"]["devolucoes_periodo"] is None
