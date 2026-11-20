"""Testes de robustez da interface (Sprint 09): clique duplo, navegação rápida, nomes longos, sessão que expira no meio do uso."""
import json, sys, time, os, httpx
from playwright.sync_api import sync_playwright
SP = sys.argv[1]
B = "http://127.0.0.1:8000"
tag = str(int(time.time()))[-5:]
c = httpx.Client(base_url=B, timeout=30)
G = {"Authorization": "Bearer " + c.post("/auth/login", data={"username": "admin@estoque.local", "password": "admin12345"}).json()["access_token"]}
casos = []


def reg(id_, area, proc, esp, obt, ok):
    casos.append({"id": id_, "area": area, "procedimento": proc, "esperado": esp, "obtido": str(obt)[:240], "ok": bool(ok)})
    print(("OK " if ok else "FALHA "), id_, proc[:70], "->", str(obt)[:80])


with sync_playwright() as pw:
    br = pw.chromium.launch(channel="chrome")
    ctx = br.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR")
    p = ctx.new_page()
    erros = []
    p.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    p.on("pageerror", lambda e: erros.append(str(e)))
    p.goto(B + "/login"); p.fill("[name=email]", "admin@estoque.local"); p.fill("[name=senha]", "admin12345"); p.click("button[type=submit]"); p.wait_for_selector("#menu a")

    # clique duplo no «Salvar» do material
    p.goto(B + "/#/materiais"); p.reload(); p.wait_for_selector("#fMat"); p.wait_for_timeout(800)
    nome = f"Duplo clique S9 {tag}"
    p.fill("#fMat [name=nome]", nome); p.fill("#fMat [name=quantidade_estoque]", "10")
    p.dblclick("#fMat [type=submit]"); p.wait_for_timeout(2000)
    n = len([m for m in c.get("/materiais", headers=G).json() if m["nome"] == nome])
    reg("ROB-01", "Robustez", "Preencher o cadastro de material e dar clique duplo em «Salvar»", "1 material criado (o segundo clique é ignorado)", f"{n} material(is) com esse nome", n == 1)

    # navegação rápida
    erros.clear()
    for rota in ("obras", "requisicoes", "relatorios", "materiais", "movimentacoes", "dashboard", "busca", "obras"):
        p.click(f'#menu a[data-rota="{rota}"]')
    p.wait_for_timeout(2500)
    h1 = p.inner_text("h1.pagina-titulo") if p.query_selector("h1.pagina-titulo") else ""
    ativo = p.eval_on_selector("#menu a.ativo", "e => e.dataset.rota")
    reg("ROB-02", "Robustez", "Clicar em 8 itens do menu em sequência rápida, sem esperar as telas carregarem", "termina na última tela clicada (Obras), sem erro de console", f"tela: {h1}; item ativo: {ativo}; erros: {erros[:2]}", "Obras" in h1 and ativo == "obras" and not erros)

    # nome longo
    longo = "N" * 120
    c.post("/materiais", headers=G, json={"nome": longo[:100] + f"-{tag}", "unidade": "m", "quantidade_estoque": 1})
    p.goto(B + "/#/materiais"); p.reload(); p.wait_for_selector("#tab"); p.wait_for_timeout(1200)
    rolagem = p.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 2")
    reg("ROB-03", "Robustez", "Cadastrar um material com nome de 100 letras sem espaço e abrir a lista", "a página não ganha rolagem horizontal (só a tabela)", f"rolagem horizontal da página: {rolagem}", not rolagem)
    p.screenshot(path=SP + "/img/rob_nome_longo.png", full_page=False)

    # Enter na busca
    p.fill("#busca", "Duplo"); p.press("#busca", "Enter"); p.wait_for_timeout(600)
    reg("ROB-04", "Robustez", "Digitar na busca de Materiais e apertar Enter", "filtra a lista sem recarregar a página nem mudar o endereço", f"url: {p.url.split('/#')[-1]}; linhas: {len(p.query_selector_all('#tab tr')) - 1}", p.url.endswith("#/materiais") and len(p.query_selector_all("#tab tr")) - 1 >= 1)

    # sessão que expira no meio do uso
    p.evaluate("localStorage.setItem('estoque_token', 'expirou.no.meio.do.uso')")
    p.click('#menu a[data-rota="obras"]'); p.wait_for_timeout(2000)
    reg("ROB-05", "Sessão", "Com o sistema aberto, invalidar o token e clicar em outra tela", "volta ao login (sessão expirada)", p.url.replace(B, ""), p.url.endswith("/login"))
    ctx.close()

    # login: Enter envia
    ctx = br.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR")
    p = ctx.new_page(); p.goto(B + "/login")
    p.fill("[name=email]", "admin@estoque.local"); p.fill("[name=senha]", "admin12345"); p.press("[name=senha]", "Enter"); p.wait_for_timeout(1800)
    reg("ROB-06", "Robustez", "No login, digitar a senha e apertar Enter", "entra no sistema", p.url.replace(B, ""), "#/" in p.url or p.url.rstrip("/") == B)
    # bloqueio por tentativas na interface
    ctx.close()
    ctx = br.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR")
    p = ctx.new_page(); p.goto(B + "/login")
    msgs = []
    for i in range(7):
        p.fill("[name=email]", f"bloqueio{tag}@x.com"); p.fill("[name=senha]", "senha-errada-1"); p.click("button[type=submit]"); p.wait_for_timeout(450)
        msgs.append(p.inner_text("#erro"))
    reg("ROB-07", "Segurança", "Errar a senha 7 vezes seguidas na tela de login", "a partir da 6ª tentativa aparece o bloqueio temporário, em português", f"6ª: «{msgs[5]}»; 7ª: «{msgs[6]}»", any("tentativas" in m.lower() or "aguarde" in m.lower() or "bloque" in m.lower() for m in msgs[5:]))
    br.close()

json.dump({"tag": tag, "casos": casos}, open(SP + "/robust.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(sum(c["ok"] for c in casos), "de", len(casos))
