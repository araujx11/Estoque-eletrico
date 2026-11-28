# Testes do ElectroStock

Documento da Sprint 09. Reúne o plano, como executar, o que cada suíte cobre, a cobertura medida e os roteiros de navegador.

## Estratégia

| Nível | Ferramenta | O que verifica |
|---|---|---|
| Regras e API | pytest + httpx contra o PostgreSQL real (`estoque_test`) | regras de negócio, validação, permissões, concorrência, relatórios, CSV |
| Concorrência | pytest (estresse de 200 requisições) e benchmark | consistência do estoque e prioridade com vários workers |
| Validação ampla | pytest parametrizado (`test_validacao_ampla.py`) | 116 entradas inválidas: sem erro 500, em português, com rótulo do campo |
| Permissões | pytest (`test_matriz_permissoes.py`) | toda rota × gestor, almoxarife, engenheiro e sem login |
| Interface e navegação | Playwright (Chrome) em `tests_interface/` | menus, rotas, links, sessão, formulários, downloads, tela estreita, XSS |
| Sondagem | `tests_interface/sondagem_api.py` | 139 casos de borda contra a API em execução |

## Como executar

```powershell
docker compose up -d
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest                                   # 502 testes (~3 min)
pytest -m "not stress"                   # sem o teste de estresse
pip install coverage
coverage run --concurrency=greenlet,thread --source=app -m pytest
coverage report                          # cobertura de app/ (96% na Sprint 09)
```

Os testes usam o banco `estoque_test`, criado e recriado automaticamente; o `estoque_db` nunca é tocado.
O `--concurrency=greenlet,thread` é necessário: o SQLAlchemy assíncrono roda em greenlets e, sem isso, o coverage não enxerga as linhas executadas nas rotas.

Roteiros de navegador (precisam da API no ar, de `pip install playwright httpx` e do Chrome; criam registros com uma etiqueta numérica no nome):

```powershell
python tests_interface/ui_navegacao.py <pasta-de-saida>     # 34 casos: menus, rotas, permissões, links, sessão, XSS, tela estreita
python tests_interface/ui_funcional.py <pasta-de-saida>     # 31 casos: cadastros, edição, desativação, pedidos, devoluções, CSV
python tests_interface/ui_robustez.py <pasta-de-saida>      # 7 casos: clique duplo, navegação rápida, sessão expirada, bloqueio de login
python tests_interface/sondagem_api.py <arquivo.json>       # 139 casos de entrada inválida
```

## Suítes automatizadas (502 testes)

| Arquivo | Testes | Cobre |
|---|---:|---|
| `test_api_ponta_a_ponta.py` | 2 | fluxo completo pela API com workers reais |
| `test_api_validacao.py` | 11 | validação de entrada (404, 409, 422) |
| `test_auditoria.py` | 7 | registro de auditoria |
| `test_auth.py` | 11 | login, token, 401 e 403 |
| `test_concorrencia.py` | 3 | 200 requisições disputando um material; cenário do enunciado |
| `test_consulta_e_historico.py` | 14 | relatório de movimentações, CSV, busca global, dashboard |
| `test_decimal.py` | 8 | quantidades exatas (NUMERIC) |
| `test_devolucoes.py` | 15 | devoluções e seus limites |
| `test_diagnostico.py` | 19 | diagnóstico de déficit e semáforo |
| `test_docs_api.py` | 3 | documentação da API em dia: toda rota com resumo e `docs/api.md`/`openapi.json` iguais ao gerado (Sprint 10) |
| `test_exclusao_logica.py` | 13 | desativar e reativar materiais e obras |
| `test_fila_erros.py` | 13 | fila com vários processos, reprocessamento de erros e retomada de pendentes (achado 4) |
| `test_fila_prioridade.py` | 2 | ordem da fila |
| `test_fuso.py` | 6 | dia do usuário no fuso do negócio (achado 9) |
| `test_login_limite.py` | 12 | bloqueio por tentativas de login |
| `test_matriz_permissoes.py` | 88 | política de acesso: toda rota × perfil × sem login |
| `test_mensagens_erro.py` | 34 | mensagens em português, sem devolver o valor digitado |
| `test_movimentacoes.py` | 21 | entradas, ajustes, histórico e edição sem alterar o estoque (achado 29) |
| `test_permissoes.py` | 36 | permissões por perfil e isolamento por obra |
| `test_prioridade_concorrente.py` | 3 | prioridade com vários workers |
| `test_prioridade_refator.py` | 2 | chave de prioridade |
| `test_regras_estoque.py` | 6 | aprovada, parcial e negada |
| `test_regras_sprint8.py` | 17 | regras RN24 a RN28, categorias e dados da obra |
| `test_relatorios.py` | 18 | relatórios, filtros e CSV |
| `test_reprocessamento.py` | 8 | idempotência |
| `test_responsavel_saidas.py` | 5 | responsável nas saídas |
| `test_seed_demo.py` | 1 | dados de demonstração |
| `test_senhas_fila.py` | 8 | senhas por material |
| `test_validacao_ampla.py` | 116 | 116 entradas inválidas em todas as rotas e rótulos dos campos |

## Cobertura de `app/` (96%)

| Arquivo | Linhas | Cobertas | Cobertura |
|---|---:|---:|---:|
| `app/__init__.py` | 0 | 0 | 100% |
| `app/api/__init__.py` | 0 | 0 | 100% |
| `app/api/auth_routes.py` | 90 | 87 | 97% |
| `app/api/busca_routes.py` | 33 | 32 | 97% |
| `app/api/categorias_routes.py` | 54 | 54 | 100% |
| `app/api/diagnostico_routes.py` | 15 | 15 | 100% |
| `app/api/estoque_routes.py` | 137 | 135 | 99% |
| `app/api/relatorios.py` | 228 | 225 | 99% |
| `app/api/routes.py` | 280 | 260 | 93% |
| `app/core/__init__.py` | 0 | 0 | 100% |
| `app/core/auth.py` | 23 | 23 | 100% |
| `app/core/config.py` | 11 | 11 | 100% |
| `app/core/database.py` | 36 | 31 | 86% |
| `app/core/erros.py` | 73 | 71 | 97% |
| `app/core/fuso.py` | 11 | 11 | 100% |
| `app/core/security.py` | 28 | 26 | 93% |
| `app/main.py` | 49 | 39 | 80% |
| `app/models.py` | 127 | 127 | 100% |
| `app/schemas.py` | 348 | 345 | 99% |
| `app/services/__init__.py` | 0 | 0 | 100% |
| `app/services/auditoria_service.py` | 13 | 13 | 100% |
| `app/services/csv_export.py` | 31 | 29 | 94% |
| `app/services/diagnostico_service.py` | 95 | 95 | 100% |
| `app/services/estoque_service.py` | 43 | 43 | 100% |
| `app/services/fila_service.py` | 169 | 155 | 92% |
| `app/services/login_limite.py` | 45 | 43 | 96% |
| `app/services/prioridade.py` | 10 | 10 | 100% |
| `app/services/regras.py` | 10 | 10 | 100% |
| `app/services/usuario_service.py` | 17 | 8 | 47% |

As linhas não cobertas estão, em sua maioria, em tratamentos de falha de infraestrutura (queda de conexão, partida em vários processos) e em ramos de configuração.

## Verificação da versão Release Candidate (Sprint 10)

Executada em 20/11/2026, em bancos descartáveis (`estoque_test`, `estoque_ui_test`, `estoque_rc_test`), sem tocar o `estoque_db`:

| Verificação | Resultado |
|---|---|
| `pytest` completo | **500 passed** (2 min 38 s), cobertura de `app/` **96 %** (1993 linhas, 78 não cobertas) |
| Esquema: `alembic upgrade head` em banco vazio + autogenerate contra os modelos | **0 diferenças** (migrações 0001 a 0008) |
| `ui_navegacao.py` / `ui_funcional.py` / `ui_robustez.py` | 34/34, 31/31 e 7/7 |
| `sondagem_api.py` | 139 casos; só os 3 falsos alarmes já documentados |
| Revisão visual das 10 telas (desktop 1366 px) e do celular (390 px) | 3 ajustes de layout corrigidos (achado 27) |
