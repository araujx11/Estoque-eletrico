"""Sondagem exploratória (Sprint 09): entradas inválidas em todos os formulários e rotas, procurando 500, inglês e regras furadas."""
import httpx, json, re, sys, time
B = "http://127.0.0.1:8000"
c = httpx.Client(base_url=B, timeout=30)
tok = c.post("/auth/login", data={"username": "admin@estoque.local", "password": "admin12345"}).json()["access_token"]
G = {"Authorization": "Bearer " + tok}
tag = str(int(time.time()))[-5:]
INGLES = re.compile(r"\b(Not Found|Method Not Allowed|Field required|Input should|Internal Server Error|Unprocessable|Value error|String should|Invalid|required|must be|should be|Bad Request|Forbidden|Unauthorized|validation)\b", re.I)
achados, casos = [], []
obra = c.post("/obras", headers=G, json={"nome": f"Obra S9 {tag}", "cidade": "Recife"}).json()
mat = c.post("/materiais", headers=G, json={"nome": f"Material S9 {tag}", "unidade": "m", "quantidade_estoque": 50, "estoque_critico": 5}).json()
OID, MID = obra["id"], mat["id"]


def caso(area, descr, metodo, rota, corpo=None, params=None, hdr=G, esperado=(400, 401, 403, 404, 405, 409, 422), data=None):
    try:
        if data is not None:
            r = c.request(metodo, rota, headers=hdr, data=data, params=params)
        else:
            r = c.request(metodo, rota, headers=hdr, json=corpo, params=params)
    except Exception as e:
        casos.append({"area": area, "descr": descr, "metodo": metodo, "rota": rota, "status": "ERRO", "msg": str(e)[:100], "ok": False})
        achados.append((area, descr, "exceção no cliente", str(e)[:100]))
        return None
    txt = r.text[:300]
    try:
        j = r.json()
        d = j.get("detail", j) if isinstance(j, dict) else j
    except Exception:
        d = txt
    if isinstance(d, list) and d and isinstance(d[0], dict):
        msg = "; ".join(f'{x.get("campo", "?")}: {x.get("msg", "")}' for x in d[:3])
        tecnico = [x for x in d if x.get("campo") and re.fullmatch(r"[a-z_]+(\.[a-z_0-9]+)*", str(x.get("campo")))]
    else:
        msg = str(d)[:160]
        tecnico = []
    problema = []
    if r.status_code >= 500: problema.append("erro 500")
    if r.status_code not in esperado and r.status_code < 500: problema.append(f"aceitou ({r.status_code})")
    if INGLES.search(msg): problema.append("mensagem em inglês")
    if tecnico: problema.append("campo sem rótulo: " + ", ".join(str(x['campo']) for x in tecnico))
    casos.append({"area": area, "descr": descr, "metodo": metodo, "rota": rota, "status": r.status_code, "msg": msg, "ok": not problema, "problema": "; ".join(problema)})
    if problema:
        achados.append((area, descr, "; ".join(problema), f"{r.status_code} {msg}"))
    return r


# ----------------------------------------------------------- autenticação
caso("Autenticação", "login sem campos", "POST", "/auth/login", data={})
caso("Autenticação", "login com e-mail em maiúsculas (usuário existe em minúsculas)", "POST", "/auth/login", data={"username": "ADMIN@ESTOQUE.LOCAL", "password": "admin12345"}, esperado=(200,))
caso("Autenticação", "senha de 200 caracteres", "POST", "/auth/login", data={"username": "admin@estoque.local", "password": "x" * 200})
caso("Autenticação", "e-mail com 5000 caracteres", "POST", "/auth/login", data={"username": "a" * 5000 + "@x.com", "password": "x"})
caso("Autenticação", "e-mail com apóstrofo (injeção)", "POST", "/auth/login", data={"username": "' OR '1'='1", "password": "x"})
caso("Autenticação", "token malformado", "GET", "/materiais", hdr={"Authorization": "Bearer abc.def.ghi"})
caso("Autenticação", "cabeçalho Authorization sem Bearer", "GET", "/materiais", hdr={"Authorization": "Token abc"})
caso("Autenticação", "token vazio", "GET", "/materiais", hdr={"Authorization": "Bearer "})
# ----------------------------------------------------------- usuários
base_u = {"nome": "Teste", "email": f"t{tag}@x.com", "senha": "Senha-12345", "perfil": "almoxarife"}
for campo, valor, d in [("nome", "", "nome vazio"), ("nome", "x" * 121, "nome com 121 caracteres"), ("email", "semarroba", "e-mail sem @"), ("email", "a b@c.com", "e-mail com espaço"),
                        ("email", "x" * 250 + "@a.com", "e-mail com mais de 254 caracteres"), ("senha", "1234567", "senha com 7 caracteres"), ("senha", "x" * 100, "senha com 100 caracteres (limite do bcrypt é 72 bytes)"),
                        ("senha", "ç" * 40, "senha de 40 letras acentuadas (80 bytes)"), ("perfil", "root", "perfil inexistente"), ("perfil", "", "perfil vazio"), ("senha", None, "senha nula")]:
    caso("Usuários", d, "POST", "/usuarios", {**base_u, campo: valor})
caso("Usuários", "engenheiro com obra inexistente", "POST", "/usuarios", {**base_u, "perfil": "engenheiro", "obra_id": 9999999})
caso("Usuários", "obra_id como texto", "POST", "/usuarios", {**base_u, "perfil": "engenheiro", "obra_id": "abc"})
caso("Usuários", "corpo não é JSON", "POST", "/usuarios", data="isto não é json")
caso("Usuários", "corpo é uma lista", "POST", "/usuarios", [1, 2, 3])
caso("Usuários", "PATCH com perfil inválido", "PATCH", "/usuarios/1", {"perfil": "root"})
caso("Usuários", "PATCH usuário inexistente", "PATCH", "/usuarios/9999999", {"nome": "X"})
caso("Usuários", "id não numérico", "PATCH", "/usuarios/abc", {"nome": "X"})
caso("Usuários", "redefinir senha curta", "POST", "/usuarios/1/redefinir-senha", {"nova_senha": "123"})
caso("Usuários", "redefinir senha de 100 caracteres", "POST", "/usuarios/1/redefinir-senha", {"nova_senha": "y" * 100}, esperado=(204, 400, 422))
# ----------------------------------------------------------- materiais
base_m = {"nome": f"Mat {tag}", "unidade": "m", "quantidade_estoque": 1, "estoque_critico": 0}
for campo, valor, d in [("nome", "", "nome vazio"), ("nome", "   ", "nome só com espaços"), ("nome", "x" * 121, "nome com 121 caracteres"), ("unidade", "furlong", "unidade inexistente"),
                        ("unidade", "", "unidade vazia"), ("quantidade_estoque", -1, "estoque negativo"), ("quantidade_estoque", "abc", "estoque não numérico"),
                        ("quantidade_estoque", 1e12, "estoque de 1e12"), ("quantidade_estoque", 0.0001, "estoque com 4 casas"), ("quantidade_estoque", None, "estoque nulo"),
                        ("estoque_critico", -5, "crítico negativo"), ("categoria_id", 9999999, "categoria inexistente"), ("categoria_id", "x", "categoria não numérica"),
                        ("quantidade_estoque", "NaN", "estoque NaN"), ("quantidade_estoque", "Infinity", "estoque infinito")]:
    caso("Materiais", d, "POST", "/materiais", {**base_m, campo: valor})
caso("Materiais", "nome com marcação HTML (deve ser aceito e escapado na tela)", "POST", "/materiais", {**base_m, "nome": f"<b>x</b> S9 {tag}"}, esperado=(200,))
caso("Materiais", "PUT material inexistente", "PUT", "/materiais/9999999", base_m)
caso("Materiais", "DELETE material inexistente", "DELETE", "/materiais/9999999")
caso("Materiais", "PATCH sem corpo", "PATCH", f"/materiais/{MID}", {})
caso("Materiais", "listagem com categoria_id inválido", "GET", "/materiais", params={"categoria_id": "x"})
# ----------------------------------------------------------- obras
base_o = {"nome": f"Obra X {tag}", "cidade": "Recife"}
for campo, valor, d in [("nome", "", "nome vazio"), ("cidade", "", "cidade vazia"), ("nivel_prioridade", 0, "prioridade 0"), ("nivel_prioridade", 6, "prioridade 6"),
                        ("nivel_prioridade", 2.5, "prioridade fracionada"), ("prazo_entrega", "ontem", "prazo texto"), ("prazo_entrega", "2026-13-45T00:00:00", "prazo com data impossível"),
                        ("data_inicio", "31/12/2026", "início em formato brasileiro"), ("cliente", "x" * 121, "cliente com 121 caracteres"), ("parada_por_falta_material", "talvez", "booleano inválido")]:
    caso("Obras", d, "POST", "/obras", {**base_o, campo: valor})
caso("Obras", "andamento 101%", "PATCH", f"/obras/{OID}/andamento", {"progresso": 101})
caso("Obras", "andamento -1%", "PATCH", f"/obras/{OID}/andamento", {"progresso": -1})
caso("Obras", "andamento com descrição de 1001 caracteres", "PATCH", f"/obras/{OID}/andamento", {"progresso": 10, "descricao_andamento": "d" * 1001})
caso("Obras", "obra inexistente", "PATCH", "/obras/9999999/andamento", {"progresso": 10})
# ----------------------------------------------------------- categorias
caso("Categorias", "nome vazio", "POST", "/categorias", {"nome": ""})
caso("Categorias", "nome com 81 caracteres", "POST", "/categorias", {"nome": "c" * 81})
caso("Categorias", "sem corpo", "POST", "/categorias", None)
caso("Categorias", "renomear inexistente", "PUT", "/categorias/9999999", {"nome": "X"})
# ----------------------------------------------------------- pedidos
for corpo, d in [({"obra_id": OID, "itens": []}, "pedido sem itens"), ({"obra_id": OID}, "pedido sem a lista de itens"), ({"itens": [{"material_id": MID, "quantidade_solicitada": 1}]}, "pedido sem obra"),
                 ({"obra_id": OID, "itens": [{"material_id": MID, "quantidade_solicitada": 0}]}, "quantidade zero"), ({"obra_id": OID, "itens": [{"material_id": MID, "quantidade_solicitada": -3}]}, "quantidade negativa"),
                 ({"obra_id": OID, "itens": [{"material_id": MID, "quantidade_solicitada": 1}, {"material_id": MID, "quantidade_solicitada": 2}]}, "material repetido"),
                 ({"obra_id": OID, "itens": [{"material_id": 9999999, "quantidade_solicitada": 1}]}, "material inexistente"),
                 ({"obra_id": 9999999, "itens": [{"material_id": MID, "quantidade_solicitada": 1}]}, "obra inexistente"),
                 ({"obra_id": OID, "itens": [{"material_id": MID, "quantidade_solicitada": "muito"}]}, "quantidade texto"),
                 ({"obra_id": OID, "itens": "tudo"}, "itens não é lista"),
                 ({"obra_id": OID, "itens": [{"material_id": i + 100000, "quantidade_solicitada": 1} for i in range(51)]}, "51 itens (limite 50)")]:
    caso("Pedidos", d, "POST", "/pedidos", corpo)
caso("Pedidos", "requisição avulsa sem material", "POST", "/requisicoes", {"obra_id": OID, "quantidade_solicitada": 1})
caso("Pedidos", "status da requisição com id inválido", "GET", "/requisicoes/nao-e-uuid")
caso("Pedidos", "filtro de status inválido", "GET", "/requisicoes", params={"status": "voando"})
# ----------------------------------------------------------- movimentações
caso("Movimentações", "entrada zero", "POST", "/movimentacoes/entrada", {"material_id": MID, "quantidade": 0})
caso("Movimentações", "entrada negativa", "POST", "/movimentacoes/entrada", {"material_id": MID, "quantidade": -1})
caso("Movimentações", "entrada em material inexistente", "POST", "/movimentacoes/entrada", {"material_id": 9999999, "quantidade": 1})
caso("Movimentações", "entrada com observação de 501 caracteres", "POST", "/movimentacoes/entrada", {"material_id": MID, "quantidade": 1, "observacao": "o" * 501})
caso("Movimentações", "ajuste sem motivo", "POST", "/movimentacoes/ajuste", {"material_id": MID, "quantidade": 1})
caso("Movimentações", "ajuste zero", "POST", "/movimentacoes/ajuste", {"material_id": MID, "quantidade": 0, "observacao": "teste"})
caso("Movimentações", "ajuste que negativa o estoque", "POST", "/movimentacoes/ajuste", {"material_id": MID, "quantidade": -9999, "observacao": "teste"})
caso("Movimentações", "devolução sem motivo", "POST", "/movimentacoes/devolucao", {"material_id": MID, "quantidade": 1})
caso("Movimentações", "devolução sem ter recebido", "POST", "/movimentacoes/devolucao", {"material_id": MID, "obra_id": OID, "quantidade": 1, "observacao": "teste"})
caso("Movimentações", "devolução com requisição inexistente", "POST", "/movimentacoes/devolucao", {"material_id": MID, "quantidade": 1, "observacao": "teste", "requisicao_id": "x" * 36})
caso("Movimentações", "devolução com requisição_id de 100 caracteres", "POST", "/movimentacoes/devolucao", {"material_id": MID, "quantidade": 1, "observacao": "teste", "requisicao_id": "x" * 100})
caso("Movimentações", "histórico: tipo inválido", "GET", "/movimentacoes", params={"tipo": "roubo"})
caso("Movimentações", "histórico: data inválida", "GET", "/movimentacoes", params={"de": "31-12-2026"})
caso("Movimentações", "histórico: página 0", "GET", "/movimentacoes", params={"pagina": 0})
caso("Movimentações", "histórico: tamanho 0", "GET", "/movimentacoes", params={"tamanho": 0})
caso("Movimentações", "histórico: tamanho 100000", "GET", "/movimentacoes", params={"tamanho": 100000})
caso("Movimentações", "histórico: página 99999 (deve devolver lista vazia)", "GET", "/movimentacoes", params={"pagina": 99999}, esperado=(200,))
caso("Movimentações", "histórico: formato inválido", "GET", "/movimentacoes", params={"formato": "pdf"})
# ----------------------------------------------------------- relatórios, busca, auditoria
for rota in ("/relatorios/consumo", "/relatorios/estoque-critico", "/relatorios/taxa-atendimento", "/relatorios/movimentacoes", "/relatorios/requisicoes-por-periodo", "/relatorios/desempenho"):
    caso("Relatórios", f"{rota}: data inválida", "GET", rota, params={"de": "amanhã"})
    caso("Relatórios", f"{rota}: formato inválido", "GET", rota, params={"formato": "xlsx"})
    caso("Relatórios", f"{rota}: ordenação inválida", "GET", rota, params={"ordenar": "senha_hash"})
caso("Relatórios", "consumo: período invertido (de > até) deve responder vazio", "GET", "/relatorios/consumo", params={"de": "2026-12-31", "ate": "2026-01-01"}, esperado=(200,))
caso("Relatórios", "dashboard: período inválido", "GET", "/dashboard/completo", params={"periodo": "90"})
caso("Busca", "sem texto", "GET", "/busca")
caso("Busca", "1 caractere", "GET", "/busca", params={"q": "a"})
caso("Busca", "101 caracteres", "GET", "/busca", params={"q": "a" * 101})
caso("Busca", "apóstrofo e barra invertida", "GET", "/busca", params={"q": "a'\\b"}, esperado=(200,))
caso("Busca", "limite 0", "GET", "/busca", params={"q": "ab", "limite": 0})
caso("Busca", "limite 51", "GET", "/busca", params={"q": "ab", "limite": 51})
caso("Busca", "texto com tag HTML (deve ser devolvido como dado)", "GET", "/busca", params={"q": "<script>"}, esperado=(200,))
caso("Auditoria", "filtro de usuário inválido", "GET", "/auditoria", params={"usuario_id": "abc"})
caso("Auditoria", "ação com 51 caracteres", "GET", "/auditoria", params={"acao": "a" * 51})
caso("Diagnóstico", "simular sem corpo", "POST", "/diagnostico/simular", None)
caso("Diagnóstico", "simular quantidade negativa", "POST", "/diagnostico/simular", {"obra_id": OID, "material_id": MID, "quantidade": -1})
# ----------------------------------------------------------- rotas e métodos inexistentes
caso("Rotas", "rota inexistente", "GET", "/naoexiste")
caso("Rotas", "método não permitido", "DELETE", "/auth/me")
caso("Rotas", "método não permitido sem login", "PUT", "/materiais", hdr={})
caso("Rotas", "rota inexistente sem login", "GET", "/api/v1/x", hdr={})
caso("Rotas", "arquivo estático inexistente", "GET", "/static/nao-existe.js", hdr={})
caso("Rotas", "travessia de diretório", "GET", "/static/../app/core/config.py", hdr={})
caso("Rotas", "travessia codificada", "GET", "/static/%2e%2e/app/core/config.py", hdr={})
# ----------------------------------------------------------- injeção e dados especiais gravados
r = c.post("/materiais", headers=G, json={**base_m, "nome": f"'; DROP TABLE materiais; -- {tag}"})
casos.append({"area": "Segurança", "descr": "nome com SQL de ataque é gravado como texto", "metodo": "POST", "rota": "/materiais", "status": r.status_code, "msg": "gravado como texto", "ok": r.status_code == 200, "problema": ""})
r2 = c.get("/materiais", headers=G)
casos.append({"area": "Segurança", "descr": "a tabela continua existindo depois do ataque", "metodo": "GET", "rota": "/materiais", "status": r2.status_code, "msg": f"{len(r2.json())} materiais", "ok": r2.status_code == 200 and len(r2.json()) > 0, "problema": ""})
r3 = c.post("/materiais", headers=G, json={**base_m, "nome": f"Fita 🧵 isolante ç ã {tag}"})
casos.append({"area": "Segurança", "descr": "nome com emoji e acentos é aceito", "metodo": "POST", "rota": "/materiais", "status": r3.status_code, "msg": r3.json().get("nome", "")[:40] if r3.status_code == 200 else r3.text[:80], "ok": r3.status_code == 200, "problema": ""})

json.dump({"tag": tag, "obra": obra, "mat": mat, "casos": casos, "achados": achados}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(casos), "casos;", len(achados), "achados")
for a in achados:
    print(" -", a[0], "|", a[1], "|", a[2], "|", a[3][:130])
