"""Textos da documentação da API (Sprint 10): resumo em português de cada rota e descrição dos grupos (tags).

Os textos aparecem no Swagger (`/docs`) e em `docs/api.md`, gerado por `python -m scripts.gerar_docs_api`.
`aplicar_documentacao(app)` só preenche o que a rota não declarou; não muda comportamento nenhum.
"""
from fastapi import FastAPI
from fastapi.routing import APIRoute

TAGS = [
    ("autenticação", "Login com e-mail e senha (JWT) e dados do usuário logado."),
    ("usuários", "Cadastro e manutenção de usuários. Só o gestor."),
    ("materiais", "Cadastro de materiais, unidades e resumo do estoque."),
    ("categorias", "Categorias de material (RF06)."),
    ("obras", "Cadastro de obras, andamento e situação (ativa ou desativada)."),
    ("pedidos", "Requisições de material, processadas pela fila de prioridade com lock no banco."),
    ("estoque", "Livro-razão: entradas, ajustes, devoluções e histórico de movimentações."),
    ("diagnóstico", "Simulação do déficit de estoque frente aos pedidos abertos."),
    ("relatórios", "Relatórios gerenciais (JSON ou CSV) e indicadores do dashboard."),
    ("busca", "Pesquisa global, restrita ao que o perfil pode ver."),
    ("auditoria", "Registro de quem fez o quê. Só o gestor."),
    ("sistema", "Verificação de saúde da API."),
]

# (método, caminho) -> (grupo, resumo)
ROTAS = {
    ("POST", "/auth/login"): ("autenticação", "Entrar no sistema e obter o token"),
    ("GET", "/auth/me"): ("autenticação", "Dados do usuário logado"),
    ("GET", "/usuarios"): ("usuários", "Listar usuários"),
    ("POST", "/usuarios"): ("usuários", "Cadastrar usuário"),
    ("PATCH", "/usuarios/{usuario_id}"): ("usuários", "Editar ou desativar usuário"),
    ("POST", "/usuarios/{usuario_id}/redefinir-senha"): ("usuários", "Redefinir a senha de um usuário"),
    ("GET", "/unidades"): ("materiais", "Unidades de medida aceitas"),
    ("GET", "/resumo"): ("materiais", "Resumo do estoque (totais e críticos)"),
    ("POST", "/materiais"): ("materiais", "Cadastrar material"),
    ("GET", "/materiais"): ("materiais", "Listar materiais"),
    ("PUT", "/materiais/{material_id}"): ("materiais", "Editar material"),
    ("DELETE", "/materiais/{material_id}"): ("materiais", "Desativar material (exclusão lógica)"),
    ("PATCH", "/materiais/{material_id}"): ("materiais", "Desativar ou reativar material"),
    ("GET", "/categorias"): ("categorias", "Listar categorias"),
    ("POST", "/categorias"): ("categorias", "Criar categoria"),
    ("PUT", "/categorias/{categoria_id}"): ("categorias", "Renomear categoria"),
    ("DELETE", "/categorias/{categoria_id}"): ("categorias", "Remover categoria"),
    ("POST", "/obras"): ("obras", "Cadastrar obra"),
    ("GET", "/obras"): ("obras", "Listar obras"),
    ("DELETE", "/obras/{obra_id}"): ("obras", "Desativar obra (exclusão lógica)"),
    ("PATCH", "/obras/{obra_id}"): ("obras", "Desativar ou reativar obra"),
    ("PATCH", "/obras/{obra_id}/andamento"): ("obras", "Atualizar o andamento da obra"),
    ("POST", "/requisicoes"): ("pedidos", "Pedir um material (uma requisição)"),
    ("POST", "/pedidos"): ("pedidos", "Pedir vários materiais de uma vez"),
    ("GET", "/requisicoes"): ("pedidos", "Listar requisições"),
    ("GET", "/requisicoes/{requisicao_id}"): ("pedidos", "Consultar o status de uma requisição"),
    ("GET", "/movimentacoes"): ("estoque", "Histórico de movimentações (livro-razão)"),
    ("POST", "/movimentacoes/entrada"): ("estoque", "Registrar entrada de material"),
    ("POST", "/movimentacoes/ajuste"): ("estoque", "Registrar ajuste de estoque"),
    ("POST", "/movimentacoes/devolucao"): ("estoque", "Registrar devolução de uma obra"),
    ("GET", "/diagnostico/deficit"): ("diagnóstico", "Diagnóstico do déficit atual"),
    ("POST", "/diagnostico/simular"): ("diagnóstico", "Simular «e se…?» com outro estoque"),
    ("GET", "/relatorios/consumo"): ("relatórios", "Relatório de consumo por material"),
    ("GET", "/relatorios/requisicoes-por-periodo"): ("relatórios", "Requisições por período"),
    ("GET", "/relatorios/estoque-critico"): ("relatórios", "Materiais em estoque crítico"),
    ("GET", "/relatorios/taxa-atendimento"): ("relatórios", "Taxa de atendimento dos pedidos"),
    ("GET", "/relatorios/desempenho"): ("relatórios", "Desempenho do processamento"),
    ("GET", "/relatorios/movimentacoes"): ("relatórios", "Relatório de movimentações"),
    ("GET", "/dashboard/resumo"): ("relatórios", "Indicadores simples do dashboard"),
    ("GET", "/dashboard/completo"): ("relatórios", "Dashboard completo (indicadores e gráficos)"),
    ("GET", "/busca"): ("busca", "Busca global"),
    ("GET", "/auditoria"): ("auditoria", "Consultar a auditoria"),
    ("GET", "/auditoria/acoes"): ("auditoria", "Ações já registradas na auditoria"),
    ("GET", "/health"): ("sistema", "Verificar se a API está no ar"),
}


def aplicar_documentacao(app: FastAPI) -> None:
    """Preenche grupo (tag) e resumo em português nas rotas que não os declaram."""
    for rota in app.routes:
        if not isinstance(rota, APIRoute):
            continue
        for metodo in rota.methods - {"HEAD", "OPTIONS"}:
            item = ROTAS.get((metodo, rota.path))
            if item:
                rota.tags = [item[0]]
                rota.summary = item[1]
    app.openapi_tags = [{"name": nome, "description": desc} for nome, desc in TAGS]
    app.openapi_schema = None      # força regerar com os textos novos
