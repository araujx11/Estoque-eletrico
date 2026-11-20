"""Sprint 08: revisão das regras de negócio (RN24 a RN28) e os itens de escopo concluídos (categorias, dados da obra)."""
from tests.helpers import criar_requisicao, processar


async def _material(client, headers, nome, unidade="m", estoque=0, critico=0, **extra):
    r = await client.post("/materiais", headers=headers, json={"nome": nome, "unidade": unidade, "quantidade_estoque": estoque,
                                                               "estoque_critico": critico, **extra})
    return r


# ---------------------------------------------------------------- RN24: nome do material único (sem caixa nem espaços)

async def test_rn24_nome_repetido_com_outra_caixa_ou_espacos_e_recusado(client, contas):
    g = contas["gestor"]                                   # a conta já tem «Cabo 10mm2»
    for nome in ("cabo 10mm2", "CABO 10MM2", "  Cabo 10mm2  "):
        r = await _material(client, g, nome)
        assert r.status_code == 409 and "Já existe um material com esse nome" in r.json()["detail"], nome


async def test_rn24_nome_e_gravado_sem_espacos_nas_pontas(client, contas):
    r = await _material(client, contas["gestor"], "   Fita isolante  ", unidade="rolo")
    assert r.status_code == 200 and r.json()["nome"] == "Fita isolante"
    assert (await _material(client, contas["gestor"], "   ")).status_code == 422


async def test_rn24_renomear_para_nome_de_outro_e_recusado(client, contas):
    g = contas["gestor"]
    outro = (await _material(client, g, "Fio 2,5 mm")).json()
    r = await client.put(f"/materiais/{outro['id']}", headers=g, json={"nome": "CABO 10MM2", "unidade": "m", "quantidade_estoque": 0, "estoque_critico": 0})
    assert r.status_code == 409
    mesmo = await client.put(f"/materiais/{outro['id']}", headers=g, json={"nome": "fio 2,5 MM", "unidade": "m", "quantidade_estoque": 0, "estoque_critico": 0})
    assert mesmo.status_code == 200                       # mudar só a caixa do próprio nome é permitido


# ---------------------------------------------------------------- RN25: unidades inteiras

async def test_rn25_unidade_inteira_recusa_fracao_em_toda_operacao(client, contas):
    g, a = contas["gestor"], contas["almox"]
    obra = contas["obra_a"]["id"]
    assert (await _material(client, g, "Tomada", "un", estoque=2.5)).status_code == 422           # criação
    assert (await _material(client, g, "Tomada", "un", estoque=2, critico=0.5)).status_code == 422  # estoque crítico
    un = (await _material(client, g, "Disjuntor", "un", estoque=10)).json()
    r = await client.post("/movimentacoes/entrada", headers=a, json={"material_id": un["id"], "quantidade": 0.5})
    assert r.status_code == 422 and "só aceita quantidades inteiras" in r.json()["detail"] and "un" in r.json()["detail"]
    r = await client.post("/movimentacoes/ajuste", headers=a, json={"material_id": un["id"], "quantidade": -0.5, "observacao": "teste"})
    assert r.status_code == 422
    r = await client.post("/movimentacoes/devolucao", headers=a, json={"material_id": un["id"], "obra_id": obra, "quantidade": 0.5, "observacao": "teste"})
    assert r.status_code == 422
    r = await client.post("/pedidos", headers=g, json={"obra_id": obra, "itens": [{"material_id": un["id"], "quantidade_solicitada": 0.5}]})
    assert r.status_code == 422 and "Disjuntor" in r.json()["detail"]
    r = await client.post("/requisicoes", headers=g, json={"obra_id": obra, "material_id": un["id"], "quantidade_solicitada": 1.5})
    assert r.status_code == 422
    # nada foi gravado: o estoque continua 10 e o histórico só tem o saldo inicial
    estoque = [m for m in (await client.get("/materiais", headers=g)).json() if m["id"] == un["id"]][0]["quantidade_estoque"]
    assert estoque == 10


async def test_rn25_inteiros_e_unidades_fracionaveis_continuam_funcionando(client, contas):
    g, a = contas["gestor"], contas["almox"]
    un = (await _material(client, g, "Disjuntor", "un", estoque=10)).json()
    assert (await client.post("/movimentacoes/entrada", headers=a, json={"material_id": un["id"], "quantidade": 5.0})).status_code == 201   # 5,0 é inteiro
    metro = (await _material(client, g, "Cabo flex", "m", estoque=2.5)).json()
    assert (await client.post("/movimentacoes/entrada", headers=a, json={"material_id": metro["id"], "quantidade": 0.125})).status_code == 201
    for unidade in ("kg", "L"):
        assert (await _material(client, g, f"Item {unidade}", unidade, estoque=1.5)).status_code == 200
    for unidade in ("cx", "rolo", "barra", "pç", "par"):
        assert (await _material(client, g, f"Item {unidade}", unidade, estoque=1.5)).status_code == 422, unidade


async def test_rn25_editar_material_para_unidade_inteira_com_saldo_fracionado_e_recusado(client, contas):
    g = contas["gestor"]
    m = (await _material(client, g, "Fio", "m", estoque=0)).json()          # sem histórico: pode trocar a unidade
    ok = await client.put(f"/materiais/{m['id']}", headers=g, json={"nome": "Fio", "unidade": "rolo", "quantidade_estoque": 3, "estoque_critico": 1})
    assert ok.status_code == 200
    ruim = await client.put(f"/materiais/{m['id']}", headers=g, json={"nome": "Fio", "unidade": "rolo", "quantidade_estoque": 3.5, "estoque_critico": 1})
    assert ruim.status_code == 422


# ---------------------------------------------------------------- RN26: unidade não muda com histórico

async def test_rn26_unidade_nao_muda_quando_ha_historico(client, contas):
    g = contas["gestor"]
    mid = contas["material"]["id"]                          # nasce com 100 m e tem a entrada «Estoque inicial»
    r = await client.put(f"/materiais/{mid}", headers=g, json={"nome": "Cabo 10mm2", "unidade": "un", "quantidade_estoque": 100, "estoque_critico": 10})
    assert r.status_code == 409 and "A unidade não pode ser trocada" in r.json()["detail"]
    atual = [m for m in (await client.get("/materiais", headers=g)).json() if m["id"] == mid][0]
    assert atual["unidade"] == "m"
    # mantendo a unidade, a edição segue normal
    ok = await client.put(f"/materiais/{mid}", headers=g, json={"nome": "Cabo 10mm2", "unidade": "m", "quantidade_estoque": 100, "estoque_critico": 20})
    assert ok.status_code == 200


async def test_rn26_unidade_nao_muda_quando_so_ha_requisicao(client, contas, SessionTeste):
    g = contas["gestor"]
    m = (await _material(client, g, "Barra", "barra", estoque=0)).json()            # sem movimentação...
    await criar_requisicao(SessionTeste, contas["obra_a"]["id"], m["id"], 3)       # ...mas com um pedido
    r = await client.put(f"/materiais/{m['id']}", headers=g, json={"nome": "Barra", "unidade": "m", "quantidade_estoque": 0, "estoque_critico": 0})
    assert r.status_code == 409


# ---------------------------------------------------------------- RN27: obra única por nome e cidade

async def test_rn27_obra_repetida_na_mesma_cidade_e_recusada(client, contas):
    g = contas["gestor"]                                    # a conta já tem «Obra A» em Recife
    for nome, cidade in (("Obra A", "Recife"), ("obra a", "RECIFE"), ("  Obra A ", " Recife ")):
        r = await client.post("/obras", headers=g, json={"nome": nome, "cidade": cidade})
        assert r.status_code == 409 and "mesmo nome" not in r.json()["detail"] and "nesta cidade" in r.json()["detail"], (nome, cidade)
    assert (await client.post("/obras", headers=g, json={"nome": "Obra A", "cidade": "Olinda"})).status_code == 200   # outra cidade pode


async def test_rn27_nome_e_cidade_sao_gravados_sem_espacos(client, contas):
    r = await client.post("/obras", headers=contas["gestor"], json={"nome": "  Galpão Norte ", "cidade": " Paulista  "})
    assert (r.json()["nome"], r.json()["cidade"]) == ("Galpão Norte", "Paulista")


# ---------------------------------------------------------------- RF10: dados do contrato da obra

async def test_rf10_obra_guarda_cliente_responsavel_e_data_de_inicio(client, contas):
    g = contas["gestor"]
    r = await client.post("/obras", headers=g, json={
        "nome": "Subestação Norte", "cidade": "Recife", "cliente": " Celpe ", "responsavel": "Eng. Marta",
        "data_inicio": "2026-03-01T00:00:00", "prazo_entrega": "2026-12-01T00:00:00"})
    assert r.status_code == 200, r.text
    o = r.json()
    assert (o["cliente"], o["responsavel"], o["data_inicio"]) == ("Celpe", "Eng. Marta", "2026-03-01T00:00:00")
    lista = (await client.get("/obras", headers=g)).json()
    assert [x["cliente"] for x in lista if x["id"] == o["id"]] == ["Celpe"]
    vazio = (await client.post("/obras", headers=g, json={"nome": "Sem dados", "cidade": "Recife", "cliente": "  ", "responsavel": ""})).json()
    assert vazio["cliente"] is None and vazio["responsavel"] is None and vazio["data_inicio"] is None


async def test_rf10_inicio_nao_pode_ser_depois_do_prazo(client, contas):
    r = await client.post("/obras", headers=contas["gestor"], json={
        "nome": "Invertida", "cidade": "Recife", "data_inicio": "2026-12-01T00:00:00", "prazo_entrega": "2026-03-01T00:00:00"})
    assert r.status_code == 422
    assert "início" in str(r.json()["detail"])


# ---------------------------------------------------------------- RF06 / RN28: categorias de material

async def test_rf06_cadastrar_listar_e_renomear_categoria(client, contas):
    a, g = contas["almox"], contas["gestor"]
    r = await client.post("/categorias", headers=a, json={"nome": "  Cabos  "})
    assert r.status_code == 201 and r.json() == {"id": r.json()["id"], "nome": "Cabos", "materiais": 0}
    cid = r.json()["id"]
    assert (await client.post("/categorias", headers=g, json={"nome": "cabos"})).status_code == 409            # RN28: sem diferenciar caixa
    assert (await client.post("/categorias", headers=g, json={"nome": "  "})).status_code == 422
    assert (await client.put(f"/categorias/{cid}", headers=a, json={"nome": "Cabos e fios"})).json()["nome"] == "Cabos e fios"
    outra = (await client.post("/categorias", headers=g, json={"nome": "Proteção"})).json()
    assert (await client.put(f"/categorias/{outra['id']}", headers=g, json={"nome": "CABOS E FIOS"})).status_code == 409
    nomes = [c["nome"] for c in (await client.get("/categorias", headers=contas["eng"])).json()]
    assert nomes == ["Cabos e fios", "Proteção"]            # todos os perfis consultam, em ordem alfabética
    assert (await client.put("/categorias/9999", headers=g, json={"nome": "X"})).status_code == 404


async def test_rf06_material_com_categoria_e_filtro(client, contas):
    g = contas["gestor"]
    cabos = (await client.post("/categorias", headers=g, json={"nome": "Cabos"})).json()
    prot = (await client.post("/categorias", headers=g, json={"nome": "Proteção"})).json()
    a = (await _material(client, g, "Cabo 6mm", "m", 10, categoria_id=cabos["id"])).json()
    b = (await _material(client, g, "Disjuntor 20A", "un", 5, categoria_id=prot["id"])).json()
    assert (a["categoria_id"], a["categoria_nome"]) == (cabos["id"], "Cabos")
    r = (await client.get("/materiais", headers=g, params={"categoria_id": cabos["id"]})).json()
    assert [m["nome"] for m in r] == ["Cabo 6mm"]
    sem = (await client.get("/materiais", headers=g, params={"categoria_id": 0})).json()
    assert [m["nome"] for m in sem] == ["Cabo 10mm2"]       # o da conta, que não tem categoria
    assert sorted(c["materiais"] for c in (await client.get("/categorias", headers=g)).json()) == [1, 1]
    # trocar a categoria pela edição
    r = await client.put(f"/materiais/{b['id']}", headers=g, json={"nome": "Disjuntor 20A", "unidade": "un", "quantidade_estoque": 5,
                                                                    "estoque_critico": 0, "categoria_id": cabos["id"]})
    assert r.json()["categoria_nome"] == "Cabos"
    assert (await _material(client, g, "Fantasma", categoria_id=9999)).status_code == 404


async def test_rn28_categoria_com_material_nao_pode_ser_removida(client, contas):
    g, a = contas["gestor"], contas["almox"]
    c = (await client.post("/categorias", headers=g, json={"nome": "Cabos"})).json()
    m = (await _material(client, g, "Cabo 6mm", "m", 0, categoria_id=c["id"])).json()
    assert (await client.delete(f"/categorias/{c['id']}", headers=a)).status_code == 403          # só o gestor remove
    r = await client.delete(f"/categorias/{c['id']}", headers=g)
    assert r.status_code == 409 and "1 material" in r.json()["detail"]
    await client.delete(f"/materiais/{m['id']}", headers=g)                                         # desativado ainda conta
    assert (await client.delete(f"/categorias/{c['id']}", headers=g)).status_code == 409
    livre = (await client.post("/categorias", headers=g, json={"nome": "Vazia"})).json()
    assert (await client.delete(f"/categorias/{livre['id']}", headers=g)).status_code == 204
    assert (await client.delete(f"/categorias/{livre['id']}", headers=g)).status_code == 404


async def test_categoria_aparece_nos_relatorios_e_na_auditoria(client, contas):
    g = contas["gestor"]
    c = (await client.post("/categorias", headers=g, json={"nome": "Cabos"})).json()
    await _material(client, g, "Cabo 6mm", "m", 1, 5, categoria_id=c["id"])
    t = (await client.get("/relatorios/estoque-critico", headers=g)).json()
    assert [(i["material"], i["categoria"]) for i in t["itens"]] == [("Cabo 6mm", "Cabos")]
    assert [i["material"] for i in (await client.get("/relatorios/estoque-critico", headers=g, params={"categoria_id": c["id"]})).json()["itens"]] == ["Cabo 6mm"]
    assert (await client.get("/relatorios/estoque-critico", headers=g, params={"categoria_id": 0})).json()["total"] == 0
    acoes = {i["acao"] for i in (await client.get("/auditoria", headers=g, params={"entidade": "categoria"})).json()["itens"]}
    assert acoes == {"categoria_criada"}
    assert (await client.get("/relatorios/consumo", headers=g, params={"categoria_id": c["id"]})).status_code == 200


async def test_material_desativado_continua_com_a_categoria(client, contas):
    g = contas["gestor"]
    c = (await client.post("/categorias", headers=g, json={"nome": "Cabos"})).json()
    m = (await _material(client, g, "Cabo 6mm", "m", 0, categoria_id=c["id"])).json()
    await client.delete(f"/materiais/{m['id']}", headers=g)
    r = await client.patch(f"/materiais/{m['id']}", headers=g, json={"ativo": True})
    assert r.json()["categoria_nome"] == "Cabos"
