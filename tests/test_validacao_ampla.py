"""Sprint 09 — testes de validação: dados inválidos, campos obrigatórios, formatos inadequados e regras de negócio.

Cada linha de INVALIDOS é uma entrada ruim enviada à API. Para todas, os testes exigem:
  * a resposta é a esperada (nunca 500 e nunca «aceitou»);
  * a mensagem está em português (sem as frases em inglês do framework);
  * nos erros 422, o campo aparece com rótulo de usuário («Data de início»), não com o nome técnico («data_inicio»);
  * o valor digitado não volta na resposta (a senha nunca é ecoada).
Também confere que toda entrada válida de campo tem um rótulo cadastrado (`app/core/erros.py`).
"""
import json
import re

import pytest
from fastapi.routing import APIRoute

from app.core.erros import ROTULOS
from app.main import app

INGLES = re.compile(r"\b(Not Found|Method Not Allowed|Field required|Input should|Internal Server Error|Unprocessable|Value error|String should|"
                    r"Bad Request|Forbidden|Unauthorized|validation error)\b", re.I)

M = {"nome": "Mat válido", "unidade": "m", "quantidade_estoque": 1, "estoque_critico": 0}
O = {"nome": "Obra válida", "cidade": "Recife"}
U = {"nome": "Teste", "email": "valido@x.com", "senha": "Senha-12345", "perfil": "almoxarife"}
P = {"obra_id": "{OBRA}", "itens": [{"material_id": "{MAT}", "quantidade_solicitada": 1}]}

# (identificação, método, rota, corpo JSON, parâmetros, códigos aceitos)
INVALIDOS = [
    # -------- usuários
    ("usr-nome-vazio", "POST", "/usuarios", {**U, "nome": ""}, None, {422}),
    ("usr-nome-121", "POST", "/usuarios", {**U, "nome": "x" * 121}, None, {422}),
    ("usr-email-sem-arroba", "POST", "/usuarios", {**U, "email": "semarroba"}, None, {422}),
    ("usr-email-com-espaco", "POST", "/usuarios", {**U, "email": "a b@c.com"}, None, {422}),
    ("usr-email-255", "POST", "/usuarios", {**U, "email": "x" * 250 + "@a.com"}, None, {422}),
    ("usr-senha-7", "POST", "/usuarios", {**U, "senha": "1234567"}, None, {422}),
    ("usr-senha-100", "POST", "/usuarios", {**U, "senha": "x" * 100}, None, {422}),
    ("usr-senha-acentuada-80-bytes", "POST", "/usuarios", {**U, "senha": "ç" * 40}, None, {422}),
    ("usr-senha-nula", "POST", "/usuarios", {**U, "senha": None}, None, {422}),
    ("usr-perfil-inexistente", "POST", "/usuarios", {**U, "perfil": "root"}, None, {422}),
    ("usr-engenheiro-sem-obra", "POST", "/usuarios", {**U, "perfil": "engenheiro"}, None, {422}),
    ("usr-obra-inexistente", "POST", "/usuarios", {**U, "perfil": "engenheiro", "obra_id": 9999999}, None, {404}),
    ("usr-obra-texto", "POST", "/usuarios", {**U, "perfil": "engenheiro", "obra_id": "abc"}, None, {422}),
    ("usr-id-texto", "PATCH", "/usuarios/abc", {"nome": "X"}, None, {422}),
    ("usr-inexistente", "PATCH", "/usuarios/9999999", {"nome": "X"}, None, {404}),
    ("usr-redefinir-curta", "POST", "/usuarios/1/redefinir-senha", {"nova_senha": "123"}, None, {422}),
    ("usr-redefinir-100", "POST", "/usuarios/1/redefinir-senha", {"nova_senha": "y" * 100}, None, {422}),
    # -------- materiais
    ("mat-nome-vazio", "POST", "/materiais", {**M, "nome": ""}, None, {422}),
    ("mat-nome-espacos", "POST", "/materiais", {**M, "nome": "   "}, None, {422}),
    ("mat-nome-121", "POST", "/materiais", {**M, "nome": "x" * 121}, None, {422}),
    ("mat-unidade-inexistente", "POST", "/materiais", {**M, "unidade": "furlong"}, None, {422}),
    ("mat-unidade-vazia", "POST", "/materiais", {**M, "unidade": ""}, None, {422}),
    ("mat-estoque-negativo", "POST", "/materiais", {**M, "quantidade_estoque": -1}, None, {422}),
    ("mat-estoque-texto", "POST", "/materiais", {**M, "quantidade_estoque": "abc"}, None, {422}),
    ("mat-estoque-1e12", "POST", "/materiais", {**M, "quantidade_estoque": 1e12}, None, {422}),
    ("mat-estoque-4-casas", "POST", "/materiais", {**M, "quantidade_estoque": 0.0001}, None, {422}),
    ("mat-estoque-nulo", "POST", "/materiais", {**M, "quantidade_estoque": None}, None, {422}),
    ("mat-estoque-nan", "POST", "/materiais", {**M, "quantidade_estoque": "NaN"}, None, {422}),
    ("mat-estoque-infinito", "POST", "/materiais", {**M, "quantidade_estoque": "Infinity"}, None, {422}),
    ("mat-critico-negativo", "POST", "/materiais", {**M, "estoque_critico": -5}, None, {422}),
    ("mat-un-fracionado", "POST", "/materiais", {**M, "unidade": "un", "quantidade_estoque": 2.5}, None, {422}),
    ("mat-categoria-inexistente", "POST", "/materiais", {**M, "categoria_id": 9999999}, None, {404}),
    ("mat-categoria-texto", "POST", "/materiais", {**M, "categoria_id": "x"}, None, {422}),
    ("mat-nome-duplicado-outra-caixa", "POST", "/materiais", {**M, "nome": "cabo 10MM2"}, None, {409}),
    ("mat-put-inexistente", "PUT", "/materiais/9999999", M, None, {404}),
    ("mat-delete-inexistente", "DELETE", "/materiais/9999999", None, None, {404}),
    ("mat-patch-sem-campo", "PATCH", "/materiais/{MAT}", {}, None, {422}),
    ("mat-lista-categoria-texto", "GET", "/materiais", None, {"categoria_id": "x"}, {422}),
    # -------- obras
    ("obra-nome-vazio", "POST", "/obras", {**O, "nome": ""}, None, {422}),
    ("obra-cidade-vazia", "POST", "/obras", {**O, "cidade": ""}, None, {422}),
    ("obra-prioridade-0", "POST", "/obras", {**O, "nivel_prioridade": 0}, None, {422}),
    ("obra-prioridade-6", "POST", "/obras", {**O, "nivel_prioridade": 6}, None, {422}),
    ("obra-prioridade-fracionada", "POST", "/obras", {**O, "nivel_prioridade": 2.5}, None, {422}),
    ("obra-prazo-texto", "POST", "/obras", {**O, "prazo_entrega": "ontem"}, None, {422}),
    ("obra-prazo-impossivel", "POST", "/obras", {**O, "prazo_entrega": "2026-13-45T00:00:00"}, None, {422}),
    ("obra-inicio-formato-br", "POST", "/obras", {**O, "data_inicio": "31/12/2026"}, None, {422}),
    ("obra-inicio-depois-do-prazo", "POST", "/obras", {**O, "data_inicio": "2027-01-01T00:00:00", "prazo_entrega": "2026-01-01T00:00:00"}, None, {422}),
    ("obra-cliente-121", "POST", "/obras", {**O, "cliente": "x" * 121}, None, {422}),
    ("obra-booleano-invalido", "POST", "/obras", {**O, "parada_por_falta_material": "talvez"}, None, {422}),
    ("obra-repetida-mesma-cidade", "POST", "/obras", {"nome": "OBRA A", "cidade": "recife"}, None, {409}),
    ("obra-andamento-101", "PATCH", "/obras/{OBRA}/andamento", {"progresso": 101}, None, {422}),
    ("obra-andamento-negativo", "PATCH", "/obras/{OBRA}/andamento", {"progresso": -1}, None, {422}),
    ("obra-andamento-descricao-1001", "PATCH", "/obras/{OBRA}/andamento", {"progresso": 10, "descricao_andamento": "d" * 1001}, None, {422}),
    ("obra-andamento-inexistente", "PATCH", "/obras/9999999/andamento", {"progresso": 10}, None, {404}),
    # -------- categorias
    ("cat-nome-vazio", "POST", "/categorias", {"nome": ""}, None, {422}),
    ("cat-nome-81", "POST", "/categorias", {"nome": "c" * 81}, None, {422}),
    ("cat-sem-corpo", "POST", "/categorias", None, None, {422}),
    ("cat-renomear-inexistente", "PUT", "/categorias/9999999", {"nome": "X"}, None, {404}),
    ("cat-remover-inexistente", "DELETE", "/categorias/9999999", None, None, {404}),
    # -------- pedidos
    ("ped-sem-itens", "POST", "/pedidos", {"obra_id": "{OBRA}", "itens": []}, None, {422}),
    ("ped-sem-lista", "POST", "/pedidos", {"obra_id": "{OBRA}"}, None, {422}),
    ("ped-sem-obra", "POST", "/pedidos", {"itens": [{"material_id": "{MAT}", "quantidade_solicitada": 1}]}, None, {422}),
    ("ped-quantidade-zero", "POST", "/pedidos", {"obra_id": "{OBRA}", "itens": [{"material_id": "{MAT}", "quantidade_solicitada": 0}]}, None, {422}),
    ("ped-quantidade-negativa", "POST", "/pedidos", {"obra_id": "{OBRA}", "itens": [{"material_id": "{MAT}", "quantidade_solicitada": -3}]}, None, {422}),
    ("ped-material-repetido", "POST", "/pedidos", {"obra_id": "{OBRA}", "itens": [{"material_id": "{MAT}", "quantidade_solicitada": 1}, {"material_id": "{MAT}", "quantidade_solicitada": 2}]}, None, {422}),
    ("ped-material-inexistente", "POST", "/pedidos", {"obra_id": "{OBRA}", "itens": [{"material_id": 9999999, "quantidade_solicitada": 1}]}, None, {404}),
    ("ped-obra-inexistente", "POST", "/pedidos", {"obra_id": 9999999, "itens": [{"material_id": "{MAT}", "quantidade_solicitada": 1}]}, None, {404}),
    ("ped-quantidade-texto", "POST", "/pedidos", {"obra_id": "{OBRA}", "itens": [{"material_id": "{MAT}", "quantidade_solicitada": "muito"}]}, None, {422}),
    ("ped-itens-nao-e-lista", "POST", "/pedidos", {"obra_id": "{OBRA}", "itens": "tudo"}, None, {422}),
    ("ped-51-itens", "POST", "/pedidos", {"obra_id": "{OBRA}", "itens": [{"material_id": i + 100000, "quantidade_solicitada": 1} for i in range(51)]}, None, {422}),
    ("req-sem-material", "POST", "/requisicoes", {"obra_id": "{OBRA}", "quantidade_solicitada": 1}, None, {422}),
    ("req-id-invalido", "GET", "/requisicoes/nao-e-uuid", None, None, {404}),
    ("req-status-invalido", "GET", "/requisicoes", None, {"status": "voando"}, {422}),
    # -------- movimentações
    ("mov-entrada-zero", "POST", "/movimentacoes/entrada", {"material_id": "{MAT}", "quantidade": 0}, None, {422}),
    ("mov-entrada-negativa", "POST", "/movimentacoes/entrada", {"material_id": "{MAT}", "quantidade": -1}, None, {422}),
    ("mov-entrada-material-inexistente", "POST", "/movimentacoes/entrada", {"material_id": 9999999, "quantidade": 1}, None, {404}),
    ("mov-entrada-observacao-501", "POST", "/movimentacoes/entrada", {"material_id": "{MAT}", "quantidade": 1, "observacao": "o" * 501}, None, {422}),
    ("mov-ajuste-sem-motivo", "POST", "/movimentacoes/ajuste", {"material_id": "{MAT}", "quantidade": 1}, None, {422}),
    ("mov-ajuste-zero", "POST", "/movimentacoes/ajuste", {"material_id": "{MAT}", "quantidade": 0, "observacao": "teste"}, None, {422}),
    ("mov-ajuste-negativa-estoque", "POST", "/movimentacoes/ajuste", {"material_id": "{MAT}", "quantidade": -9999, "observacao": "teste"}, None, {409}),
    ("mov-devolucao-sem-motivo", "POST", "/movimentacoes/devolucao", {"material_id": "{MAT}", "quantidade": 1}, None, {422}),
    ("mov-devolucao-sem-ter-recebido", "POST", "/movimentacoes/devolucao", {"material_id": "{MAT}", "obra_id": "{OBRA}", "quantidade": 1, "observacao": "teste"}, None, {409}),
    ("mov-devolucao-requisicao-inexistente", "POST", "/movimentacoes/devolucao", {"material_id": "{MAT}", "quantidade": 1, "observacao": "teste", "requisicao_id": "x" * 36}, None, {404}),
    ("mov-devolucao-requisicao-100-chars", "POST", "/movimentacoes/devolucao", {"material_id": "{MAT}", "quantidade": 1, "observacao": "teste", "requisicao_id": "x" * 100}, None, {422}),
    ("mov-historico-tipo-invalido", "GET", "/movimentacoes", None, {"tipo": "roubo"}, {422}),
    ("mov-historico-data-invalida", "GET", "/movimentacoes", None, {"de": "31-12-2026"}, {422}),
    ("mov-historico-pagina-0", "GET", "/movimentacoes", None, {"pagina": 0}, {422}),
    ("mov-historico-tamanho-0", "GET", "/movimentacoes", None, {"tamanho": 0}, {422}),
    ("mov-historico-tamanho-100000", "GET", "/movimentacoes", None, {"tamanho": 100000}, {422}),
    ("mov-historico-formato-pdf", "GET", "/movimentacoes", None, {"formato": "pdf"}, {422}),
    # -------- relatórios, dashboard, busca, auditoria
    *[(f"rel-data-invalida{r}", "GET", r, None, {"de": "amanhã"}, {422}) for r in ("/relatorios/consumo", "/relatorios/taxa-atendimento", "/relatorios/movimentacoes", "/relatorios/requisicoes-por-periodo", "/relatorios/desempenho")],
    *[(f"rel-formato-invalido{r}", "GET", r, None, {"formato": "xlsx"}, {422}) for r in ("/relatorios/consumo", "/relatorios/estoque-critico", "/relatorios/taxa-atendimento", "/relatorios/movimentacoes", "/relatorios/desempenho")],
    ("rel-ordenacao-invalida", "GET", "/relatorios/consumo", None, {"ordenar": "senha_hash"}, {422}),
    ("dash-periodo-invalido", "GET", "/dashboard/completo", None, {"periodo": "90"}, {422}),
    ("busca-sem-texto", "GET", "/busca", None, None, {422}),
    ("busca-1-caractere", "GET", "/busca", None, {"q": "a"}, {422}),
    ("busca-101-caracteres", "GET", "/busca", None, {"q": "a" * 101}, {422}),
    ("busca-limite-0", "GET", "/busca", None, {"q": "ab", "limite": 0}, {422}),
    ("busca-limite-51", "GET", "/busca", None, {"q": "ab", "limite": 51}, {422}),
    ("aud-usuario-texto", "GET", "/auditoria", None, {"usuario_id": "abc"}, {422}),
    ("aud-acao-51", "GET", "/auditoria", None, {"acao": "a" * 51}, {422}),
    ("dia-simular-sem-corpo", "POST", "/diagnostico/simular", None, None, {422}),
    # -------- rotas inexistentes
    ("rota-inexistente", "GET", "/naoexiste", None, None, {404}),
    ("metodo-nao-permitido", "DELETE", "/auth/me", None, None, {405}),
]


def _troca(valor, ctx):
    if isinstance(valor, str):
        return valor.replace("{OBRA}", str(ctx["obra"])).replace("{MAT}", str(ctx["mat"]))
    if isinstance(valor, dict):
        return {k: _troca(v, ctx) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_troca(v, ctx) for v in valor]
    return valor


@pytest.mark.parametrize("ident,metodo,rota,corpo,params,aceitos", INVALIDOS, ids=[i[0] for i in INVALIDOS])
async def test_entrada_invalida_e_recusada_em_portugues(client, contas, ident, metodo, rota, corpo, params, aceitos):
    ctx = {"obra": contas["obra_a"]["id"], "mat": contas["material"]["id"]}
    r = await client.request(metodo, _troca(rota, ctx), headers=contas["gestor"], json=_troca(corpo, ctx), params=_troca(params, ctx))
    assert r.status_code in aceitos, (ident, r.status_code, r.text[:200])
    texto = r.text
    assert not INGLES.search(texto), f"mensagem em inglês: {texto[:200]}"
    j = r.json()
    if r.status_code == 422 and isinstance(j.get("detail"), list):
        for erro in j["detail"]:
            campo = str(erro.get("campo", ""))
            assert "_" not in campo and campo == campo.strip(), f"campo sem rótulo de usuário: {campo!r}"
            assert erro.get("msg"), erro
            assert "input" not in erro                                    # o valor digitado não é devolvido
    # a senha digitada nunca volta na resposta
    for chave in ("senha", "nova_senha"):
        if isinstance(corpo, dict) and isinstance(corpo.get(chave), str) and len(corpo[chave]) >= 3:
            assert corpo[chave] not in texto


async def test_nada_foi_gravado_pelas_entradas_invalidas(client, contas):
    """Depois de uma rodada de entradas ruins, os cadastros da conta continuam como eram."""
    ctx = {"obra": contas["obra_a"]["id"], "mat": contas["material"]["id"]}
    antes = (len((await client.get("/materiais", headers=contas["gestor"])).json()), len((await client.get("/obras", headers=contas["gestor"])).json()),
             len((await client.get("/usuarios", headers=contas["gestor"])).json()))
    for ident, metodo, rota, corpo, params, aceitos in INVALIDOS:
        if metodo == "POST" and rota in ("/materiais", "/obras", "/usuarios") and aceitos == {422}:
            await client.request(metodo, rota, headers=contas["gestor"], json=_troca(corpo, ctx))
    depois = (len((await client.get("/materiais", headers=contas["gestor"])).json()), len((await client.get("/obras", headers=contas["gestor"])).json()),
              len((await client.get("/usuarios", headers=contas["gestor"])).json()))
    assert antes == depois


def test_todo_campo_da_api_tem_rotulo_de_usuario():
    """Os 18 campos que o rastreio da Sprint 09 achou sem rótulo («Data inicio», «Categoria id»...) agora estão cobertos."""
    nomes = set()
    for r in app.routes:
        if isinstance(r, APIRoute):
            for p in list(r.dependant.query_params) + list(r.dependant.path_params):
                nomes.add(p.name)
            for b in r.dependant.body_params:
                ann = b.field_info.annotation
                if hasattr(ann, "model_fields"):
                    nomes.update(ann.model_fields.keys())
                else:
                    nomes.add(b.name)
    sem_rotulo = sorted(n for n in nomes if n not in ROTULOS)
    assert not sem_rotulo, f"campos sem rótulo em app/core/erros.py: {sem_rotulo}"


async def test_rotulos_novos_aparecem_nas_mensagens(client, contas):
    g = contas["gestor"]
    r = await client.post("/obras", headers=g, json={**O, "data_inicio": "31/12/2026"})
    assert "Data de início" in json.dumps(r.json(), ensure_ascii=False)
    r = await client.get("/materiais", headers=g, params={"categoria_id": "x"})
    assert r.json()["detail"][0]["campo"] == "Categoria"
    r = await client.post("/usuarios", headers=g, json={**U, "senha": "x" * 100})
    assert (r.json()["detail"][0]["campo"], r.json()["detail"][0]["msg"]) == ("Senha", "deve ter no máximo 72 bytes")


def test_titulo_da_aba_acompanha_a_tela():
    """O roteador do frontend troca o título do documento a cada tela (achado 24 da Sprint 09)."""
    js = open("frontend/js/app.js", encoding="utf-8").read()
    assert "document.title" in js and "ElectroStock" in js
