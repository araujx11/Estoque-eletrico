"""Sprint 08 — matriz de permissões: TODA rota da API, para cada perfil e sem login.

A tabela POLITICA é a política de acesso do sistema (a mesma do documento da Sprint 08). Os testes garantem que:
  * nenhuma rota fica fora da tabela (rota nova sem política declarada derruba a suíte);
  * sem login a resposta é sempre 401;
  * perfil sem permissão recebe 403 (e nunca chega a executar a operação);
  * perfil com permissão passa pela autorização (qualquer resposta diferente de 401 e 403).
"""
import pytest
from fastapi.routing import APIRoute

from app.main import app

G, A, E = "gestor", "almox", "eng"
TODOS, GA, GE, SO_G = {G, A, E}, {G, A}, {G, E}, {G}
PUBLICAS = {("POST", "/auth/login"), ("GET", "/health")}

POLITICA = {
    ("GET", "/auth/me"): TODOS,
    ("POST", "/usuarios"): SO_G, ("GET", "/usuarios"): SO_G, ("PATCH", "/usuarios/{usuario_id}"): SO_G,
    ("POST", "/usuarios/{usuario_id}/redefinir-senha"): SO_G,
    ("GET", "/unidades"): TODOS, ("GET", "/resumo"): GA,
    ("POST", "/materiais"): GA, ("GET", "/materiais"): TODOS, ("PUT", "/materiais/{material_id}"): GA,
    ("DELETE", "/materiais/{material_id}"): SO_G, ("PATCH", "/materiais/{material_id}"): SO_G,
    ("GET", "/categorias"): TODOS, ("POST", "/categorias"): GA, ("PUT", "/categorias/{categoria_id}"): GA,
    ("DELETE", "/categorias/{categoria_id}"): SO_G,
    ("POST", "/obras"): SO_G, ("GET", "/obras"): TODOS, ("PATCH", "/obras/{obra_id}"): SO_G,
    ("DELETE", "/obras/{obra_id}"): SO_G, ("PATCH", "/obras/{obra_id}/andamento"): SO_G,
    ("POST", "/requisicoes"): GE, ("POST", "/pedidos"): GE,
    ("GET", "/requisicoes"): TODOS, ("GET", "/requisicoes/{requisicao_id}"): TODOS,
    ("GET", "/movimentacoes"): GA, ("POST", "/movimentacoes/entrada"): GA, ("POST", "/movimentacoes/ajuste"): GA,
    ("POST", "/movimentacoes/devolucao"): GA,
    ("GET", "/diagnostico/deficit"): GA, ("POST", "/diagnostico/simular"): GA,
    ("GET", "/relatorios/consumo"): TODOS, ("GET", "/relatorios/requisicoes-por-periodo"): TODOS,
    ("GET", "/relatorios/estoque-critico"): TODOS, ("GET", "/relatorios/taxa-atendimento"): TODOS,
    ("GET", "/relatorios/desempenho"): GA, ("GET", "/relatorios/movimentacoes"): GA,
    ("GET", "/dashboard/resumo"): TODOS, ("GET", "/dashboard/completo"): TODOS,
    ("GET", "/busca"): TODOS,
    ("GET", "/auditoria"): SO_G, ("GET", "/auditoria/acoes"): SO_G,
}


def _rotas_da_api():
    achadas = set()
    for r in app.routes:
        if isinstance(r, APIRoute):
            for m in r.methods - {"HEAD", "OPTIONS"}:
                achadas.add((m, r.path))
    return achadas


def _url(caminho: str) -> str:
    for nome, valor in (("usuario_id", "999"), ("material_id", "999"), ("obra_id", "999"), ("categoria_id", "999"),
                        ("requisicao_id", "00000000-0000-0000-0000-000000000000")):
        caminho = caminho.replace("{" + nome + "}", valor)
    return caminho + ("?q=ab" if caminho == "/busca" else "")


def test_toda_rota_tem_politica_declarada():
    achadas = _rotas_da_api()
    sem_politica = {r for r in achadas if r not in POLITICA and r not in PUBLICAS
                    and r[1] not in ("/", "/login", "/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect")}
    assert not sem_politica, f"rotas sem política de acesso declarada: {sorted(sem_politica)}"
    assert not (set(POLITICA) - achadas), f"política para rota que não existe: {sorted(set(POLITICA) - achadas)}"


@pytest.mark.parametrize("metodo,caminho", sorted(POLITICA))
async def test_sem_login_e_401(client, metodo, caminho):
    r = await client.request(metodo, _url(caminho), json={})
    assert r.status_code == 401, (metodo, caminho, r.status_code)


@pytest.mark.parametrize("metodo,caminho", sorted(POLITICA))
async def test_perfil_sem_permissao_e_403_e_com_permissao_passa(client, contas, metodo, caminho):
    for perfil in (G, A, E):
        r = await client.request(metodo, _url(caminho), headers=contas[perfil], json={})
        if perfil in POLITICA[(metodo, caminho)]:
            assert r.status_code not in (401, 403), (perfil, metodo, caminho, r.status_code, r.text[:120])
        else:
            assert r.status_code == 403, (perfil, metodo, caminho, r.status_code, r.text[:120])
            assert r.json()["detail"] == "Seu perfil não tem permissão para esta operação"


async def test_usuario_desativado_perde_o_acesso_na_hora(client, contas):
    g, a = contas["gestor"], contas["almox"]
    assert (await client.get("/materiais", headers=a)).status_code == 200
    almox_id = [u for u in (await client.get("/usuarios", headers=g)).json() if u["perfil"] == "almoxarife"][0]["id"]
    assert (await client.patch(f"/usuarios/{almox_id}", headers=g, json={"ativo": False})).status_code == 200
    r = await client.get("/materiais", headers=a)            # o mesmo token, já emitido
    assert r.status_code == 401


async def test_engenheiro_so_enxerga_dados_da_propria_obra(client, contas, SessionTeste):
    from tests.helpers import criar_requisicao
    e, g = contas["eng"], contas["gestor"]
    mid, oa, ob = contas["material"]["id"], contas["obra_a"]["id"], contas["obra_b"]["id"]
    ra, rb = await criar_requisicao(SessionTeste, oa, mid, 1), await criar_requisicao(SessionTeste, ob, mid, 1)
    assert [o["id"] for o in (await client.get("/obras", headers=e)).json()] == [oa]
    assert {r["id"] for r in (await client.get("/requisicoes", headers=e)).json()} == {ra}
    assert (await client.get(f"/requisicoes/{ra}", headers=e)).status_code == 200
    assert (await client.get(f"/requisicoes/{rb}", headers=e)).status_code == 403
    assert (await client.post("/pedidos", headers=e, json={"obra_id": ob, "itens": [{"material_id": mid, "quantidade_solicitada": 1}]})).status_code == 403
    assert (await client.get("/relatorios/consumo", headers=e, params={"obra_id": ob})).status_code == 403
    assert len((await client.get("/requisicoes", headers=g)).json()) == 2                       # o gestor vê as duas


async def test_almoxarife_nao_faz_pedidos_nem_gerencia_obras_e_usuarios(client, contas):
    a = contas["almox"]
    oa, mid = contas["obra_a"]["id"], contas["material"]["id"]
    assert (await client.post("/pedidos", headers=a, json={"obra_id": oa, "itens": [{"material_id": mid, "quantidade_solicitada": 1}]})).status_code == 403
    assert (await client.post("/obras", headers=a, json={"nome": "X", "cidade": "Y"})).status_code == 403
    assert (await client.post("/usuarios", headers=a, json={"nome": "N", "email": "n@x.com", "senha": "Senha-123456", "perfil": "gestor"})).status_code == 403
    assert (await client.delete(f"/materiais/{mid}", headers=a)).status_code == 403
