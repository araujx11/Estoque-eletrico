"""Testes funcionais pela interface (Sprint 09): cadastros, consultas, atualizações, desativações e exportações, no navegador real."""
import json, sys, time, os, httpx, csv, io
from playwright.sync_api import sync_playwright
SP = sys.argv[1]
B = "http://127.0.0.1:8000"
os.makedirs(SP + "/img", exist_ok=True)
tag = str(int(time.time()))[-5:]
c = httpx.Client(base_url=B, timeout=30)
G = {"Authorization": "Bearer " + c.post("/auth/login", data={"username": "admin@estoque.local", "password": "admin12345"}).json()["access_token"]}
SENHA = "Senha-S9-func1"
casos = []


def reg(id_, area, proc, esp, obt, ok, shot=None):
    casos.append({"id": id_, "area": area, "procedimento": proc, "esperado": esp, "obtido": str(obt)[:260], "ok": bool(ok), "shot": shot})
    print(("OK " if ok else "FALHA "), id_, proc[:68], "->", str(obt)[:80])


def tentar(id_, area, proc, esp, fn, shot=None):
    """Executa fn() -> (obtido, ok); exceções viram falha registrada."""
    try:
        obt, ok = fn()
    except Exception as e:
        obt, ok = "exceção: " + str(e).splitlines()[0][:150], False
    if shot:
        try:
            CUR.wait_for_timeout(300); CUR.screenshot(path=f"{SP}/img/{shot}.png", full_page=True)
        except Exception:
            pass
    reg(id_, area, proc, esp, obt, ok, shot)


def limpa_toasts(p): p.evaluate("document.querySelector('#toasts') && (document.querySelector('#toasts').innerHTML = '')")


def toast(p, espera=3500):
    try:
        p.wait_for_selector("#toasts .toast", timeout=espera)
    except Exception:
        return ""
    p.wait_for_timeout(250)
    return " | ".join(p.eval_on_selector_all("#toasts .toast", "els => els.map(e => e.textContent)"))


def entrar(ctx, email, senha):
    p = ctx.new_page()
    p.goto(B + "/login"); p.fill("[name=email]", email); p.fill("[name=senha]", senha); p.click("button[type=submit]")
    p.wait_for_selector("#menu a")
    return p


def ir(p, rota):
    p.goto(B + "/"); p.goto(B + "/#/" + rota); p.reload(); p.wait_for_selector("#menu a"); p.wait_for_timeout(1200)


def ok_dialog(p, texto="ok"):
    p.wait_for_selector("dialog[open]"); p.click(f"dialog[open] button[value={texto}]"); p.wait_for_timeout(500)


nomeCat, nomeMat, nomeObra = f"Categoria UI {tag}", f"Fio UI 4 mm² {tag}", f"Obra UI Centro {tag}"
emailEng = f"eng.ui.{tag}@electrostock.local"

with sync_playwright() as pw:
    br = pw.chromium.launch(channel="chrome")
    ctx = br.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR", accept_downloads=True)
    p = entrar(ctx, "admin@estoque.local", "admin12345")
    CUR = p

    # ============================================================ categorias e materiais
    ir(p, "materiais")

    def f_cat1():
        limpa_toasts(p); p.fill("#fCat [name=nome]", nomeCat); p.click("#btnCat"); t = toast(p)
        p.wait_for_timeout(600)
        return t + f" | lista contém a categoria: {nomeCat in p.inner_text('#listaCat')}", "Categoria cadastrada" in t and nomeCat in p.inner_text("#listaCat")
    tentar("FUN-CAT-01", "Categorias", "Digitar um nome e clicar «Adicionar»", "aviso «Categoria cadastrada» e a categoria aparece na lista", f_cat1)

    def f_cat2():
        limpa_toasts(p); p.fill("#fCat [name=nome]", nomeCat.lower()); p.click("#btnCat"); t = toast(p); return t, "Já existe uma categoria com esse nome" in t
    tentar("FUN-CAT-02", "Categorias", "Cadastrar o mesmo nome em minúsculas", "recusa: «Já existe uma categoria com esse nome»", f_cat2)

    def f_cat3():
        limpa_toasts(p); p.click(f'.cat-item:has-text("{nomeCat}") [data-cat-edit]'); p.fill("#fCat [name=nome]", nomeCat + " (renomeada)"); p.click("#btnCat"); t = toast(p)
        p.wait_for_timeout(500); return t, "Categoria renomeada" in t and "(renomeada)" in p.inner_text("#listaCat")
    tentar("FUN-CAT-03", "Categorias", "Clicar «Renomear», alterar o nome e salvar", "«Categoria renomeada» e o novo nome na lista", f_cat3)

    def f_mat1():
        limpa_toasts(p)
        p.fill("#fMat [name=nome]", nomeMat); p.fill("#fMat [name=quantidade_estoque]", "100"); p.select_option("#selUn", "m"); p.fill("#fMat [name=estoque_critico]", "20")
        p.select_option("#selCat", label=nomeCat + " (renomeada)"); p.click("#fMat [type=submit]"); t = toast(p); p.wait_for_timeout(600)
        p.fill("#busca", tag); p.wait_for_timeout(500)
        return t + " | linha: " + p.inner_text("#tab")[:90].replace("\n", " "), "Material cadastrado" in t and nomeMat in p.inner_text("#tab")
    tentar("FUN-MAT-01", "Materiais", "Cadastrar material válido (100 m, crítico 20, com categoria)", "«Material cadastrado» e a linha na lista com a categoria", f_mat1, "func_materiais")

    def f_mat2():
        limpa_toasts(p); p.fill("#fMat [name=nome]", nomeMat.upper()); p.fill("#fMat [name=quantidade_estoque]", "1"); p.click("#fMat [type=submit]"); t = toast(p)
        return t, "Já existe um material com esse nome" in t
    tentar("FUN-MAT-02", "Materiais", "Cadastrar o mesmo nome em MAIÚSCULAS (RN24)", "recusa: «Já existe um material com esse nome»", f_mat2)

    def f_mat3():
        p.reload(); p.wait_for_selector("#fMat"); p.wait_for_timeout(1500); linhas_antes = len(p.query_selector_all("#tab tr"))   # espera a tabela carregar
        p.fill("#fMat [name=nome]", f"Tomada UI {tag}"); p.select_option("#selUn", "un"); p.fill("#fMat [name=quantidade_estoque]", "2.5"); p.click("#fMat [type=submit]"); p.wait_for_timeout(700)
        valido = p.eval_on_selector("#fMat", "f => f.checkValidity()"); linhas_depois = len(p.query_selector_all("#tab tr"))
        return f"formulário válido: {valido}; linhas {linhas_antes}→{linhas_depois}", (not valido) and linhas_antes == linhas_depois
    tentar("FUN-MAT-03", "Validação", "Cadastrar «Tomada» em «un» com 2,5 (RN25)", "o formulário não deixa enviar (só inteiros) e nada é gravado", f_mat3)

    def f_mat4():
        p.reload(); p.wait_for_selector("#fMat"); limpa_toasts(p); p.fill("#busca", tag); p.wait_for_timeout(400)
        p.click(f'tr:has-text("{nomeMat}") [data-editar]'); p.fill("#fMat [name=estoque_critico]", "30"); p.click("#fMat [type=submit]"); t = toast(p); p.wait_for_timeout(600)
        return t + " | " + p.inner_text("#tab")[:80].replace("\n", " "), "Material atualizado" in t and "30 m" in p.inner_text("#tab")
    tentar("FUN-MAT-04", "Materiais", "Editar o material (estoque crítico 20 → 30)", "«Material atualizado» e o novo crítico na lista", f_mat4)

    def f_mat5():
        limpa_toasts(p); p.fill("#busca", tag); p.click(f'tr:has-text("{nomeMat}") [data-remover]'); ok_dialog(p); t = toast(p); p.wait_for_timeout(600)
        sumiu = nomeMat not in p.inner_text("#tab")
        p.check("#verInativos"); p.wait_for_timeout(900)
        aparece = nomeMat in p.inner_text("#tab") and "desativado" in p.inner_text("#tab")
        limpa_toasts(p); p.click(f'tr:has-text("{nomeMat}") [data-reativar]'); t2 = toast(p); p.wait_for_timeout(500)
        return f"{t}; sumiu da lista: {sumiu}; com «Mostrar desativados»: {aparece}; {t2}", "Material desativado" in t and sumiu and aparece and "Material reativado" in t2
    tentar("FUN-MAT-05", "Exclusão lógica", "Desativar (confirmando), conferir que some, ver em «Mostrar desativados» e reativar", "desativa, some, aparece esmaecido e reativa", f_mat5)

    # ============================================================ obras
    ir(p, "obras")

    def f_obra1():
        limpa_toasts(p)
        p.fill("#fObra [name=nome]", nomeObra); p.fill("#fObra [name=cidade]", "Recife"); p.fill("#fObra [name=data_inicio]", "2026-09-01"); p.fill("#fObra [name=cliente]", "Celpe")
        p.fill("#fObra [name=responsavel]", "Eng. Marta"); p.click("#fObra [type=submit]"); t = toast(p); p.wait_for_timeout(600)
        p.fill("#busca", "UI Centro " + tag); p.wait_for_timeout(500); lin = p.inner_text("#tab")
        return t + " | " + lin[:110].replace("\n", " "), "Obra cadastrada" in t and "Celpe" in lin and "01/09/2026" in lin
    tentar("FUN-OBR-01", "Obras", "Cadastrar obra com cliente, responsável e data de início", "«Obra cadastrada»; a lista mostra cliente e início 01/09/2026", f_obra1, "func_obras")

    def f_obra2():
        limpa_toasts(p); p.fill("#fObra [name=nome]", nomeObra.upper()); p.fill("#fObra [name=cidade]", "RECIFE"); p.click("#fObra [type=submit]"); t = toast(p)
        return t, "Já existe uma obra com esse nome nesta cidade" in t
    tentar("FUN-OBR-02", "Validação", "Cadastrar a mesma obra com caixa diferente na mesma cidade (RN27)", "recusa: «Já existe uma obra com esse nome nesta cidade»", f_obra2)

    def f_obra3():
        p.fill("#busca", "UI Centro " + tag); limpa_toasts(p)
        p.click(f'tr:has-text("{nomeObra}") [data-and]'); p.wait_for_selector("#dlg[open]")
        p.eval_on_selector("#fAnd [name=progresso]", "e => { e.value = 50; e.dispatchEvent(new Event('input')) }"); p.fill("#fAnd [name=descricao_andamento]", "Cabeamento do 1º andar concluído")
        p.click("#fAnd [type=submit]"); t = toast(p); p.wait_for_timeout(700)
        return t + " | " + p.inner_text("#tab")[:120].replace("\n", " "), "Andamento atualizado" in t and "50%" in p.inner_text("#tab")
    tentar("FUN-OBR-03", "Obras", "Abrir «Andamento», marcar 50% com descrição e salvar", "«Andamento atualizado» e 50% na lista", f_obra3)

    def f_obra4():
        limpa_toasts(p); p.fill("#busca", "UI Centro " + tag)
        p.click(f'tr:has-text("{nomeObra}") [data-rm]'); ok_dialog(p); t = toast(p); p.wait_for_timeout(600)
        sumiu = nomeObra not in p.inner_text("#tab")
        return f"{t}; sumiu: {sumiu}", "Obra desativada" in t and sumiu
    tentar("FUN-OBR-04", "Exclusão lógica", "Desativar a obra (confirmando)", "«Obra desativada» e some da lista", f_obra4)
    # reativa para usar nos próximos testes
    p.check("#verInativas"); p.wait_for_timeout(900); p.click(f'tr:has-text("{nomeObra}") [data-reativar]'); p.wait_for_timeout(900)

    # ============================================================ usuários
    ir(p, "usuarios")

    def f_usr1():
        limpa_toasts(p)
        p.fill("#fUser [name=nome]", "Engenheiro UI"); p.fill("#fUser [name=email]", emailEng); p.fill("#fUser [name=senha]", SENHA); p.select_option("#fUser [name=perfil]", "engenheiro")
        p.select_option("#fUser [name=obra_id]", label=f"{nomeObra} — Recife"); p.click("#fUser [type=submit]"); t = toast(p); p.wait_for_timeout(700)
        return t + " | na lista: " + str(emailEng in p.inner_text("#tab")), emailEng in p.inner_text("#tab")
    tentar("FUN-USR-01", "Usuários", "Cadastrar um engenheiro vinculado à obra", "aviso de sucesso e o usuário na lista", f_usr1, "func_usuarios")

    def f_usr2():
        limpa_toasts(p); p.fill("#fUser [name=nome]", "Outro"); p.fill("#fUser [name=email]", emailEng); p.fill("#fUser [name=senha]", SENHA); p.click("#fUser [type=submit]"); t = toast(p)
        return t, "Já existe um usuário com esse e-mail" in t
    tentar("FUN-USR-02", "Validação", "Cadastrar outro usuário com o mesmo e-mail", "recusa: «Já existe um usuário com esse e-mail»", f_usr2)

    def f_usr3():
        p.reload(); p.wait_for_selector("#fUser"); n = len(p.query_selector_all("#tab tr"))
        p.fill("#fUser [name=nome]", "Curta"); p.fill("#fUser [name=email]", f"curta{tag}@x.com"); p.fill("#fUser [name=senha]", "123"); p.click("#fUser [type=submit]"); p.wait_for_timeout(600)
        v = p.eval_on_selector("#fUser [name=senha]", "e => e.validationMessage")
        return f"mensagem do navegador: «{v}»; linhas {n}→{len(p.query_selector_all('#tab tr'))}", bool(v) and n == len(p.query_selector_all("#tab tr"))
    tentar("FUN-USR-03", "Validação", "Cadastrar usuário com senha de 3 caracteres", "o formulário não envia e avisa o tamanho mínimo", f_usr3, "func_validacao_senha")

    def f_usr4():
        limpa_toasts(p); p.click(f'tr:has-text("{emailEng}") [data-ed]'); p.wait_for_selector("#dlgEd[open]"); p.uncheck("#fEd [name=ativo]"); p.click("#fEd [type=submit]"); t = toast(p); p.wait_for_timeout(700)
        linha = p.inner_text(f'tr:has-text("{emailEng}")')
        r = c.post("/auth/login", data={"username": emailEng, "password": SENHA})
        return f"{t}; linha: {linha[:60].replace(chr(10), ' ')}; login do desativado: {r.status_code} {r.json().get('detail')}", r.status_code == 403
    tentar("FUN-USR-04", "Usuários", "Desativar o usuário pela janela «Editar» e tentar entrar com ele", "o login é recusado (403: «Usuário desativado»)", f_usr4)

    def f_usr5():
        limpa_toasts(p); p.click(f'tr:has-text("{emailEng}") [data-ed]'); p.wait_for_selector("#dlgEd[open]"); p.check("#fEd [name=ativo]"); p.click("#fEd [type=submit]"); toast(p); p.wait_for_timeout(600)
        limpa_toasts(p); p.click(f'tr:has-text("{emailEng}") [data-senha]'); p.wait_for_selector("#dlgSenha[open]"); p.fill("#fSenha [name=nova_senha]", "Nova-senha-S9-1"); p.click("#fSenha [type=submit]"); t = toast(p); p.wait_for_timeout(500)
        r = c.post("/auth/login", data={"username": emailEng, "password": "Nova-senha-S9-1"})
        return f"{t}; login com a nova senha: {r.status_code}", r.status_code == 200
    tentar("FUN-USR-05", "Usuários", "Reativar o usuário e redefinir a senha; entrar com a nova senha", "login com a nova senha funciona (200)", f_usr5)

    # ============================================================ movimentações
    ir(p, "movimentacoes")
    mid = [m["id"] for m in c.get("/materiais", headers=G).json() if m["nome"] == nomeMat][0]

    def pick(form): p.select_option(f"{form} [name=material_id]", str(mid))

    def f_mov1():
        limpa_toasts(p); pick("#fEntrada"); p.fill("#fEntrada [name=quantidade]", "25"); p.fill("#fEntrada [name=observacao]", "NF UI-" + tag); p.click("#fEntrada [type=submit]"); t = toast(p)
        return t, "Entrada registrada" in t and "125" in t
    tentar("FUN-MOV-01", "Movimentações", "Registrar entrada de 25 m com nota fiscal", "«Entrada registrada» e saldo 125 m", f_mov1)

    def f_mov2():
        limpa_toasts(p); pick("#fAjuste"); p.fill("#fAjuste [name=quantidade]", "-9999"); p.fill("#fAjuste [name=observacao]", "teste de limite"); p.click("#fAjuste [type=submit]"); t = toast(p)
        return t, "deixaria o estoque negativo" in t
    tentar("FUN-MOV-02", "Validação", "Ajuste de −9999 m (acima do saldo)", "recusa: «O ajuste deixaria o estoque negativo»", f_mov2, "func_mov_ajuste_erro")

    def f_mov3():
        limpa_toasts(p); pick("#fAjuste"); p.fill("#fAjuste [name=quantidade]", "-5"); p.fill("#fAjuste [name=observacao]", "Perda no corte"); p.click("#fAjuste [type=submit]"); t = toast(p)
        return t, "Ajuste registrado" in t and "120" in t
    tentar("FUN-MOV-03", "Movimentações", "Ajuste de −5 m com motivo", "«Ajuste registrado» e saldo 120 m", f_mov3)

    def f_mov4():
        limpa_toasts(p); pick("#fDevolucao"); p.fill("#fDevolucao [name=quantidade]", "3"); p.fill("#fDevolucao [name=observacao]", "Sobra"); p.click("#fDevolucao [type=submit]"); t = toast(p)
        return t, "Devolução acima do limite" in t
    tentar("FUN-MOV-04", "Validação", "Devolver 3 m de um material que nenhuma obra recebeu", "recusa: «Devolução acima do limite»", f_mov4)

    def f_mov5():
        p.select_option("#fMaterial", str(mid)); p.wait_for_timeout(900)
        with p.expect_download() as d:
            p.click("#csv")
        arq = d.value; texto = open(arq.path(), encoding="utf-8-sig").read()
        linhas = list(csv.reader(io.StringIO(texto), delimiter=";"))
        return f"arquivo {arq.suggested_filename}; {len(linhas) - 1} linhas; cabeçalho: {';'.join(linhas[0][:4])}…", arq.suggested_filename == "movimentacoes.csv" and len(linhas) >= 4 and linhas[0][0] == "Data"
    tentar("FUN-MOV-05", "Exportação", "Filtrar o histórico pelo material e clicar «Exportar CSV»", "baixa movimentacoes.csv com as linhas do material", f_mov5)

    # ============================================================ requisições (engenheiro) e devolução pelo atalho
    ctx2 = br.new_context(viewport={"width": 1280, "height": 800}, locale="pt-BR")
    pe = entrar(ctx2, emailEng, "Nova-senha-S9-1")
    CUR = pe
    ir(pe, "requisicoes")

    def f_req1():
        limpa_toasts(pe)
        pe.select_option("#itens .item:nth-child(1) .mat", str(mid)); pe.fill("#itens .item:nth-child(1) .qtd", "40")
        pe.click("#addItem"); pe.wait_for_timeout(300)
        ids_outros = [m for m in c.get("/materiais", headers=G).json() if m["id"] != mid]
        if not ids_outros:      # banco novo: cria um segundo material para o pedido de 2 itens
            c.post("/materiais", headers=G, json={"nome": f"UI Segundo material {tag}", "unidade": "un", "quantidade_estoque": 50, "estoque_critico": 5})
            ids_outros = [m for m in c.get("/materiais", headers=G).json() if m["id"] != mid]
        seg = ids_outros[0]
        pe.select_option("#itens .item:nth-child(2) .mat", str(seg["id"])); pe.fill("#itens .item:nth-child(2) .qtd", "1")
        pe.click("#fReq [type=submit]"); t = toast(pe); pe.wait_for_timeout(5000)
        tab = pe.inner_text("#tab")
        return t + " | " + tab[:140].replace("\n", " "), "Pedido com 2 item(ns) enviado" in t and ("Aprovada" in tab or "Parcial" in tab or "Negada" in tab)
    tentar("FUN-REQ-01", "Pedidos", "Engenheiro monta um pedido com 2 materiais e envia", "«Pedido com 2 item(ns) enviado para a fila» e os workers resolvem os itens na lista", f_req1, "func_pedido")

    def f_req2():
        pe.reload(); pe.wait_for_selector("#fReq"); pe.wait_for_timeout(900)
        pe.select_option("#itens .item:nth-child(1) .mat", str(mid)); pe.fill("#itens .item:nth-child(1) .qtd", "0"); pe.click("#fReq [type=submit]"); pe.wait_for_timeout(500)
        v = pe.eval_on_selector("#itens .item:nth-child(1) .qtd", "e => e.validationMessage")
        return f"mensagem do navegador: «{v}»", bool(v)
    tentar("FUN-REQ-02", "Validação", "Enviar pedido com quantidade 0", "o formulário não envia e avisa o valor mínimo", f_req2)

    def f_req3():
        pe.reload(); pe.wait_for_selector("#fReq"); pe.wait_for_timeout(900)
        return "botões «Devolver» visíveis para o engenheiro: " + str(len(pe.query_selector_all("a:has-text('Devolver')"))), len(pe.query_selector_all("a:has-text('Devolver')")) == 0
    tentar("FUN-REQ-03", "Permissões", "Engenheiro olha a lista de pedidos procurando o botão «Devolver»", "nenhum botão (a devolução é do almoxarife e do gestor)", f_req3)
    ctx2.close()
    CUR = p

    ir(p, "requisicoes")

    def f_dev():
        p.fill("#busca", "UI Centro"); p.wait_for_timeout(500)
        link = p.query_selector(f'tr:has-text("{nomeObra}") a[href*="devolucao={mid}&"]')
        if not link: return "nenhum pedido atendido da obra para devolver", False
        link.click(); p.wait_for_selector("#fDevolucao"); p.wait_for_timeout(900); limpa_toasts(p)
        p.fill("#fDevolucao [name=quantidade]", "2"); p.fill("#fDevolucao [name=observacao]", "Sobra do pedido pela interface"); p.click("#fDevolucao [type=submit]"); t = toast(p)
        return t, "Devolução registrada" in t
    tentar("FUN-DEV-01", "Devoluções", "Gestor clica «Devolver» no pedido da obra e devolve 2 m", "«Devolução registrada» com o saldo atualizado", f_dev)

    # ============================================================ relatórios, dashboard, auditoria, busca
    ir(p, "relatorios")
    abas = p.eval_on_selector_all("#abas button", "els => els.map(e => [e.dataset.k, e.textContent])")
    falhas = []
    for k, nome in abas:
        limpa_toasts(p); p.click(f'#abas button[data-k="{k}"]'); p.wait_for_timeout(1100)
        corpo = p.inner_text("#tab")
        if toast(p, 600) and "erro" in toast(p, 100).lower() or not corpo.strip(): falhas.append(nome)
    reg("FUN-REL-01", "Relatórios", f"Abrir cada uma das {len(abas)} abas de relatório", "todas carregam (com linhas ou «Nenhum dado»), sem aviso de erro", "todas carregaram" if not falhas else "falharam: " + ", ".join(falhas), not falhas)

    def f_rel2():
        p.click('#abas button[data-k="movimentacoes"]'); p.wait_for_timeout(900)
        with p.expect_download() as d:
            p.click("#csv")
        arq = d.value; txt = open(arq.path(), encoding="utf-8-sig").read(); linhas = list(csv.reader(io.StringIO(txt), delimiter=";"))
        return f"{arq.suggested_filename}; {len(linhas) - 1} linhas; cabeçalho: {';'.join(linhas[0][:4])}…", arq.suggested_filename.endswith(".csv") and linhas[0][0] == "Material"
    tentar("FUN-REL-02", "Exportação", "Relatório de movimentações: clicar «Exportar CSV»", "baixa um .csv com o cabeçalho do relatório", f_rel2)

    ir(p, "dashboard")

    def f_dash():
        p.select_option("#periodo", "7"); p.wait_for_timeout(1500); a = p.inner_text("#kpi")
        p.select_option("#periodo", "todos"); p.wait_for_timeout(1500); b = p.inner_text("#kpi")
        graficos = p.eval_on_selector_all("canvas", "els => els.length")
        return f"{graficos} gráficos; cartões (7 dias): {a[:60].replace(chr(10), ' ')}…", graficos >= 5 and len(a) > 20 and len(b) > 20
    tentar("FUN-DSH-01", "Dashboard", "Trocar o período (7 dias → tudo) e contar os gráficos", "cartões e gráficos recarregam, sem erro", f_dash)

    ir(p, "auditoria")

    def f_aud():
        p.select_option("#fAcao", "devolucao_estoque"); p.wait_for_timeout(1000); corpo = p.inner_text("#tab")
        with p.expect_download() as d:
            p.click("#csv")
        arq = d.value; txt = open(arq.path(), encoding="utf-8-sig").read()
        return f"{len(p.query_selector_all('#tab tr')) - 1} linha(s) na tela; arquivo {arq.suggested_filename}", "devolucao_estoque" in corpo and arq.suggested_filename == "auditoria.csv" and "devolucao_estoque" in txt
    tentar("FUN-AUD-01", "Auditoria", "Filtrar a ação «devolucao_estoque» e exportar CSV", "tela e arquivo trazem só devoluções", f_aud)

    ir(p, "busca?q=" + str(tag))

    def f_busca():
        return p.inner_text("#res")[:80].replace("\n", " "), "resultado" in p.inner_text("#res")
    tentar("FUN-BUS-01", "Busca", f"Abrir a Busca com o termo «{tag}» (etiqueta dos registros criados neste teste)", "encontra materiais, obras e usuários criados", f_busca, "func_busca")
    br.close()

json.dump({"tag": tag, "casos": casos}, open(SP + "/func.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(sum(c["ok"] for c in casos), "de", len(casos))
