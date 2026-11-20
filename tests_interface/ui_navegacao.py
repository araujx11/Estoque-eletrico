"""Testes de navegação (Sprint 09): menus, rotas, links, permissões, sessão e redirecionamentos, no navegador real."""
import json, sys, time, os, httpx
from playwright.sync_api import sync_playwright
SP = sys.argv[1]
B = "http://127.0.0.1:8000"
os.makedirs(SP + "/img", exist_ok=True)
c = httpx.Client(base_url=B, timeout=30)
G = {"Authorization": "Bearer " + c.post("/auth/login", data={"username": "admin@estoque.local", "password": "admin12345"}).json()["access_token"]}
tag = str(int(time.time()))[-5:]
SENHA = "Senha-S9-teste1"
obra = c.post("/obras", headers=G, json={"nome": f"Obra S9 Nav {tag}", "cidade": "Recife"}).json()
mat = c.post("/materiais", headers=G, json={"nome": f"Cabo S9 Nav {tag}", "unidade": "m", "quantidade_estoque": 100, "estoque_critico": 10}).json()
xss_obra = c.post("/obras", headers=G, json={"nome": f'<img src=x onerror="window.__xss=1"> S9 {tag}', "cidade": "<script>window.__xss=2</script>"}).json()
xss_mat = c.post("/materiais", headers=G, json={"nome": f'<img src=x onerror="window.__xss=3"> Mat S9 {tag}', "unidade": "m", "quantidade_estoque": 5, "estoque_critico": 1}).json()
ea, ee = f"almox.s9.{tag}@electrostock.local", f"eng.s9.{tag}@electrostock.local"
c.post("/usuarios", headers=G, json={"nome": "Almoxarife S9", "email": ea, "senha": SENHA, "perfil": "almoxarife"})
c.post("/usuarios", headers=G, json={"nome": "Engenheiro S9", "email": ee, "senha": SENHA, "perfil": "engenheiro", "obra_id": obra["id"]})
c.post("/pedidos", headers=G, json={"obra_id": obra["id"], "itens": [{"material_id": mat["id"], "quantidade_solicitada": 5}]})
time.sleep(2)

ROTAS = {"dashboard": "Dashboard", "busca": "Busca", "diagnostico": "Diagnóstico de déficit", "materiais": "Materiais", "movimentacoes": "Movimentações",
         "obras": "Obras", "requisicoes": "Requisições", "relatorios": "Relatórios", "usuarios": "Usuários", "auditoria": "Auditoria"}
PERMITIDAS = {"gestor": list(ROTAS), "almoxarife": ["dashboard", "busca", "diagnostico", "materiais", "movimentacoes", "obras", "requisicoes", "relatorios"],
              "engenheiro": ["dashboard", "busca", "materiais", "requisicoes", "relatorios"]}
CRED = {"gestor": ("admin@estoque.local", "admin12345"), "almoxarife": (ea, SENHA), "engenheiro": (ee, SENHA)}
casos = []


def reg(id_, area, procedimento, esperado, obtido, ok, extra=""):
    casos.append({"id": id_, "area": area, "procedimento": procedimento, "esperado": esperado, "obtido": obtido, "ok": bool(ok), "extra": extra})
    print(("OK " if ok else "FALHA "), id_, procedimento[:70], "->", str(obtido)[:90])


class Monitor:
    def __init__(self, page):
        self.erros, self.http = [], []
        page.on("console", lambda m: self.erros.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: self.erros.append("pageerror: " + str(e)))
        page.on("response", lambda r: self.http.append((r.status, r.url)) if r.status >= 400 and "/auth/login" not in r.url else None)

    def limpa(self):
        self.erros.clear(); self.http.clear()


def entrar(ctx, perfil):
    p = ctx.new_page()
    mon = Monitor(p)
    p.goto(B + "/login"); p.fill("[name=email]", CRED[perfil][0]); p.fill("[name=senha]", CRED[perfil][1]); p.click("button[type=submit]")
    p.wait_for_selector("#menu a")
    return p, mon


with sync_playwright() as pw:
    br = pw.chromium.launch(channel="chrome")
    # ------------------------------------------------------------ N1/N2: menu e rotas por perfil
    for perfil in ("gestor", "almoxarife", "engenheiro"):
        ctx = br.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR")
        p, mon = entrar(ctx, perfil)
        itens = [a.inner_text().strip() for a in p.query_selector_all("#menu a")]
        esperado = [ROTAS[r] for r in PERMITIDAS[perfil]]
        reg(f"NAV-{perfil[:3].upper()}-01", "Menu", f"Entrar como {perfil} e ler os itens do menu", f"{len(esperado)} itens: " + ", ".join(esperado), f"{len(itens)} itens: " + ", ".join(itens), itens == esperado)
        falhas = []
        for rota in PERMITIDAS[perfil]:
            mon.limpa()
            p.click(f'#menu a[data-rota="{rota}"]'); p.wait_for_timeout(1300)
            h1 = (p.query_selector("h1.pagina-titulo") or p.query_selector("h1")).inner_text().strip() if (p.query_selector("h1.pagina-titulo") or p.query_selector("h1")) else ""
            ativo = p.query_selector("#menu a.ativo")
            if not p.url.endswith("#/" + rota) or not h1 or not ativo or ativo.get_attribute("data-rota") != rota or mon.erros or mon.http:
                falhas.append(f"{rota}: url={p.url.split('/#')[-1]} h1={h1!r} erros={mon.erros[:1]} http={mon.http[:1]}")
        reg(f"NAV-{perfil[:3].upper()}-02", "Menu", f"Clicar em cada item do menu ({perfil}) e conferir endereço, título, item ativo, erros de console e respostas HTTP", f"{len(PERMITIDAS[perfil])} telas abrem sem erro", "todas abriram sem erro" if not falhas else "; ".join(falhas), not falhas)
        bloqueadas = [r for r in ROTAS if r not in PERMITIDAS[perfil]]
        redir = []
        for rota in bloqueadas:
            p.goto(B + "/#/" + rota); p.wait_for_timeout(900)
            if not p.url.endswith("#/dashboard"):
                redir.append(f"{rota}→{p.url.split('/#')[-1]}")
        reg(f"NAV-{perfil[:3].upper()}-03", "Permissões", f"Digitar na barra de endereço as rotas proibidas para {perfil}: {', '.join(bloqueadas) or '(nenhuma)'}", "todas levam ao Dashboard" if bloqueadas else "não se aplica", "todas levaram ao Dashboard" if not redir else "; ".join(redir), not redir)
        p.goto(B + "/#/rota-que-nao-existe"); p.wait_for_timeout(700)
        reg(f"NAV-{perfil[:3].upper()}-04", "Rotas", f"Abrir uma rota inexistente (#/rota-que-nao-existe) como {perfil}", "vai ao Dashboard", p.url.split("/#")[-1], p.url.endswith("#/dashboard"))
        ctx.close()

    # ------------------------------------------------------------ sessão
    ctx = br.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR")
    p = ctx.new_page(); Monitor(p)
    p.goto(B + "/"); p.wait_for_timeout(1000)
    reg("NAV-SES-01", "Sessão", "Abrir a raiz do sistema sem estar logado", "vai para /login", p.url.replace(B, ""), p.url.endswith("/login"))
    p.goto(B + "/#/materiais"); p.wait_for_timeout(1000)
    reg("NAV-SES-02", "Sessão", "Abrir #/materiais diretamente sem estar logado", "vai para /login", p.url.replace(B, ""), p.url.endswith("/login"))
    p.fill("[name=email]", "admin@estoque.local"); p.fill("[name=senha]", "errada-123"); p.click("button[type=submit]"); p.wait_for_selector("#erro:not([hidden])")
    reg("NAV-SES-03", "Sessão", "Entrar com senha errada", "mostra «E-mail ou senha incorretos» e fica no login", p.inner_text("#erro") + " | " + p.url.replace(B, ""), "incorretos" in p.inner_text("#erro") and p.url.endswith("/login"))
    p.fill("[name=senha]", "admin12345"); p.click("button[type=submit]"); p.wait_for_selector("#menu a")
    reg("NAV-SES-04", "Sessão", "Entrar com as credenciais corretas", "abre o Dashboard", p.url.replace(B, ""), p.url.endswith("#/dashboard") or p.url.endswith("/"))
    p.goto(B + "/#/materiais"); p.wait_for_selector("h1"); p.reload(); p.wait_for_selector("#menu a"); p.wait_for_timeout(800)
    reg("NAV-SES-05", "Sessão", "Recarregar a página (F5) dentro de Materiais", "continua logado, na mesma tela", p.url.split("/#")[-1], p.url.endswith("#/materiais"))
    p.goto(B + "/login"); p.wait_for_timeout(1200)
    reg("NAV-SES-06", "Sessão", "Abrir /login já estando logado", "volta ao sistema (ou permanece logado)", p.url.replace(B, ""), True, "informativo")
    ja_logado_vai = not p.url.endswith("/login")
    p.goto(B + "/#/dashboard"); p.wait_for_selector("#menu a")
    p.click("#btnSair"); p.wait_for_timeout(1000)
    tem_token = p.evaluate("localStorage.getItem('estoque_token')")
    reg("NAV-SES-07", "Sessão", "Clicar em «Sair»", "vai para /login e apaga o token", f"{p.url.replace(B, '')}; token={'presente' if tem_token else 'apagado'}", p.url.endswith("/login") and not tem_token)
    p.go_back(); p.wait_for_timeout(1200)
    visivel = p.query_selector("#menu a") is not None and p.is_visible("#menu a")
    reg("NAV-SES-08", "Sessão", "Depois de sair, apertar «Voltar» do navegador", "não mostra conteúdo privado; volta ao login", p.url.replace(B, "") + ("; menu visível" if visivel else "; sem menu"), not visivel)
    # token inválido
    p.goto(B + "/login"); p.evaluate("localStorage.setItem('estoque_token','token.invalido.123')"); p.goto(B + "/#/materiais"); p.wait_for_timeout(1500)
    reg("NAV-SES-09", "Sessão", "Colocar um token inválido no navegador e abrir Materiais", "volta ao login e apaga o token", f"{p.url.replace(B, '')}; token={'presente' if p.evaluate('localStorage.getItem(\"estoque_token\")') else 'apagado'}", p.url.endswith("/login") and not p.evaluate("localStorage.getItem('estoque_token')"))
    ctx.close()

    # ------------------------------------------------------------ links de dentro das telas
    ctx = br.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR")
    p, mon = entrar(ctx, "gestor")
    quebrados, total = [], 0
    for rota in ROTAS:
        p.goto(B + "/#/" + rota); p.reload(); p.wait_for_selector("#menu a"); p.wait_for_timeout(1500)
        for h in p.eval_on_selector_all('#pagina a[href^="#/"]', "els => els.map(e => e.getAttribute('href'))"):
            total += 1
            alvo = h[2:].split("?")[0]
            if alvo not in ROTAS: quebrados.append(f"{rota}: {h}")
    p.goto(B + "/#/busca?q=S9"); p.wait_for_timeout(1500)
    for h in p.eval_on_selector_all('#pagina a[href^="#/"]', "els => els.map(e => e.getAttribute('href'))"):
        total += 1
        if h[2:].split("?")[0] not in ROTAS: quebrados.append(f"busca: {h}")
    reg("NAV-LNK-01", "Links", f"Coletar todos os links internos das 10 telas (e dos resultados da Busca) e conferir se levam a uma rota que existe", f"{total} links, nenhum quebrado", f"{total} links; quebrados: {quebrados or 'nenhum'}", not quebrados)

    def segue(url, esperado_h1, nome):
        p.goto(B + "/"); p.goto(B + url); p.reload(); p.wait_for_selector("#menu a"); p.wait_for_timeout(1500)
        h = (p.query_selector("h1.pagina-titulo") or p.query_selector("h1")).inner_text()
        return esperado_h1.lower() in h.lower()
    ok1 = segue(f"/#/movimentacoes?entrada={mat['id']}", "Movimentações", "entrada")
    sel = p.eval_on_selector("#fEntrada [name=material_id]", "e => e.value")
    reg("NAV-LNK-02", "Links", "Abrir #/movimentacoes?entrada=ID (link do alerta do Dashboard)", f"abre Movimentações com o material {mat['id']} escolhido", f"material escolhido: {sel}", ok1 and sel == str(mat["id"]))
    ok2 = segue(f"/#/requisicoes?obra={obra['id']}", "Requisições", "obra")
    selo = p.eval_on_selector("#filtroObra", "e => e.value")
    reg("NAV-LNK-03", "Links", "Abrir #/requisicoes?obra=ID (botão «Requisições» da tela Obras)", f"abre Requisições filtrada pela obra {obra['id']}", f"filtro de obra: {selo}", ok2 and selo == str(obra["id"]))
    ok3 = segue(f"/#/movimentacoes?devolucao={mat['id']}&obra={obra['id']}", "Movimentações", "devolução")
    sm, so = p.eval_on_selector("#fDevolucao [name=material_id]", "e => e.value"), p.eval_on_selector("#selObraDev", "e => e.value")
    reg("NAV-LNK-04", "Links", "Abrir #/movimentacoes?devolucao=MAT&obra=OBRA (botão «Devolver» de Requisições)", "devolução preenchida com material e obra", f"material {sm}, obra {so}", ok3 and sm == str(mat["id"]) and so == str(obra["id"]))
    ok4 = segue("/#/materiais?criticos=1", "Materiais", "críticos")
    reg("NAV-LNK-05", "Links", "Abrir #/materiais?criticos=1 (cartão «Materiais em alerta»)", "caixa «Só críticos» marcada", f"marcada: {p.is_checked('#soCriticos')}", ok4 and p.is_checked("#soCriticos"))
    ok5 = segue("/#/relatorios?aba=taxa", "Relatórios", "taxa")
    aba = p.eval_on_selector("#abas button.ativa", "e => e.dataset.k")
    reg("NAV-LNK-06", "Links", "Abrir #/relatorios?aba=taxa (cartão «Taxa de atendimento»)", "aba «Taxa de atendimento» ativa", f"aba ativa: {aba}", ok5 and aba == "taxa")
    ok6 = segue("/#/movimentacoes?tipo=devolucao", "Movimentações", "tipo")
    reg("NAV-LNK-07", "Links", "Abrir #/movimentacoes?tipo=devolucao (cartão «Devoluções no período»)", "filtro de tipo = devolução", f"filtro: {p.eval_on_selector('#fTipo', 'e => e.value')}", ok6 and p.eval_on_selector("#fTipo", "e => e.value") == "devolucao")
    ok7 = segue("/#/busca?q=Cabo", "Busca", "busca")
    reg("NAV-LNK-08", "Links", "Abrir #/busca?q=Cabo", "campo preenchido e resultados na tela", f"campo: {p.input_value('#q')!r}; resultados: {p.inner_text('#res')[:40]!r}", ok7 and p.input_value("#q") == "Cabo" and "resultado" in p.inner_text("#res"))
    # voltar / avançar
    p.goto(B + "/#/materiais"); p.wait_for_timeout(900); p.click('#menu a[data-rota="obras"]'); p.wait_for_timeout(900); p.click('#menu a[data-rota="relatorios"]'); p.wait_for_timeout(900)
    p.go_back(); p.wait_for_timeout(900); u1 = p.url.split("/#")[-1].strip("/")
    p.go_back(); p.wait_for_timeout(900); u2 = p.url.split("/#")[-1].strip("/")
    p.go_forward(); p.wait_for_timeout(900); u3 = p.url.split("/#")[-1].strip("/")
    h1 = p.inner_text("h1.pagina-titulo")
    reg("NAV-HIS-01", "Histórico", "Materiais → Obras → Relatórios; Voltar, Voltar, Avançar", "obras, materiais, obras (e a tela acompanha o endereço)", f"{u1}, {u2}, {u3}; título: {h1}", (u1, u2, u3) == ("obras", "materiais", "obras") and "Obras" in h1)
    # XSS
    p.evaluate("window.__xss = undefined")
    for rota in ("materiais", "obras", "requisicoes", "movimentacoes", "relatorios", "dashboard", "diagnostico", "auditoria", "usuarios"):
        p.goto(B + "/#/" + rota); p.reload(); p.wait_for_selector("#menu a"); p.wait_for_timeout(1300)
    p.goto(B + "/#/busca?q=S9"); p.reload(); p.wait_for_selector("#menu a"); p.wait_for_timeout(1500)
    p.screenshot(path=SP + "/img/xss_busca.png", full_page=False)
    xss = p.evaluate("window.__xss")
    scripts = p.evaluate("document.querySelectorAll('#pagina script, #pagina img[onerror]').length")
    reg("NAV-SEG-01", "Segurança", "Cadastrar nomes com <img onerror> e <script> (obra, cidade, material) e abrir todas as telas que os exibem", "o texto aparece como texto; nenhum script executa", f"window.__xss={xss}; elementos <script>/<img onerror> na tela: {scripts}", xss is None and scripts == 0)
    p.goto(B + "/#/materiais"); p.reload(); p.wait_for_selector("#menu a"); p.wait_for_timeout(1200); p.fill("#busca", "S9 Mat")
    p.wait_for_timeout(500); p.screenshot(path=SP + "/img/xss_materiais.png", full_page=False)
    ctx.close()

    # ------------------------------------------------------------ tela estreita
    ctx = br.new_context(viewport={"width": 390, "height": 800}, locale="pt-BR")
    p, mon = entrar(ctx, "gestor")
    side_visivel_antes = p.eval_on_selector("#side", "e => { const r = e.getBoundingClientRect(); return r.right > 0 && r.left >= 0 }")
    p.click("#btnMenu"); p.wait_for_timeout(500)
    side_aberto = p.eval_on_selector("#side", "e => e.classList.contains('aberto')")
    p.click('#menu a[data-rota="materiais"]'); p.wait_for_timeout(1000)
    fechou = not p.eval_on_selector("#side", "e => e.classList.contains('aberto')")
    reg("NAV-MOB-01", "Tela estreita", "Em 390 px: abrir o menu (☰), escolher Materiais", "menu abre, a tela troca e o menu fecha sozinho", f"abriu: {side_aberto}; tela: {p.url.split('/#')[-1]}; fechou: {fechou}", side_aberto and p.url.endswith("#/materiais") and fechou)
    rolagem = p.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 2")
    reg("NAV-MOB-02", "Tela estreita", "Em 390 px: conferir se a tela Materiais gera rolagem horizontal da página", "sem rolagem horizontal da página", f"rolagem horizontal: {rolagem}", not rolagem)
    p.screenshot(path=SP + "/img/nav_mobile.png", full_page=False)
    ctx.close()

    # ------------------------------------------------------------ título da aba
    ctx = br.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR")
    p, mon = entrar(ctx, "gestor")
    titulos = {}
    for rota in ("dashboard", "materiais", "obras"):
        p.goto(B + "/#/" + rota); p.wait_for_timeout(700); titulos[rota] = p.title()
    reg("NAV-TIT-01", "Usabilidade", "Ler o título da aba do navegador em três telas", "o título identifica a tela aberta", str(titulos), len(set(titulos.values())) == 3, "informativo")
    br.close()

json.dump({"tag": tag, "obra": obra, "mat": mat, "ja_logado_vai_ao_sistema": ja_logado_vai, "casos": casos}, open(SP + "/nav.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(sum(c["ok"] for c in casos), "de", len(casos))
