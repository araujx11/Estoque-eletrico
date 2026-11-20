# Testes de interface e sondagem (Sprint 09)

Roteiros que usam o **navegador real** (Playwright + Chrome) e a **API em execução**. Não fazem parte do `pytest` (ficam fora de `tests/`,
com nomes que o pytest não coleta) porque precisam do sistema no ar e criam registros com uma etiqueta numérica no nome.

Pré-requisitos: PostgreSQL e API no ar (`uvicorn app.main:app`), gestor padrão do `.env` (`admin@estoque.local`), `pip install playwright httpx` e Google Chrome.

| Roteiro | Casos | O que faz |
|---|---:|---|
| `ui_navegacao.py <pasta>` | 34 | menus e rotas dos três perfis, rotas proibidas, rota inexistente, sessão (sair, voltar, token inválido), links entre telas, histórico do navegador, XSS, tela estreita, título da aba |
| `ui_funcional.py <pasta>` | 31 | cadastros, edição, desativação e reativação, validações na tela, usuários, movimentações, pedidos, devolução pelo atalho, relatórios, CSV, dashboard, auditoria, busca |
| `ui_robustez.py <pasta>` | 7 | clique duplo, navegação rápida, nome longo, Enter na busca, sessão que expira no meio do uso, bloqueio de login |
| `sondagem_api.py <arquivo.json>` | 139 | entradas inválidas em todas as rotas; procura erro 500, mensagem em inglês e campo sem rótulo |

Cada roteiro imprime `OK` ou `FALHA` por caso e grava um JSON com procedimento, esperado e obtido. Dados criados ficam no banco apontado por `DATABASE_URL`
(todos com a etiqueta no nome, para desativar depois pela tela).
