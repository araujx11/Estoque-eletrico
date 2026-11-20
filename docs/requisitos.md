# Requisitos: situação final

Atualizado na Sprint 10. A numeração é a da Sprint 01. As regras de negócio (RN01 a RN29) estão em [`regras-de-negocio.md`](regras-de-negocio.md).

## Requisitos funcionais

| Código | Requisito | Situação | Onde está |
|---|---|---|---|
| RF01 | Cadastro de usuários | Implementado | tela Usuários; `POST /usuarios` |
| RF02 | Autenticação | Implementado | JWT, bcrypt e limite de tentativas |
| RF03 | Perfis de acesso | Adaptado | três perfis (gestor, almoxarife, engenheiro); o perfil Técnico foi retirado (Sprint 08) |
| RF04 | Cadastrar materiais | Implementado | tela Materiais |
| RF05 | Alterar materiais | Implementado | edição; a unidade só muda sem histórico (RN26) |
| RF06 | Categorias de materiais | Implementado | tela Materiais; `/categorias` |
| RF07 | Controlar a quantidade disponível | Implementado | `NUMERIC(14,3)`; unidades inteiras (RN25) |
| RF08 | Registrar entradas | Implementado | tela Movimentações |
| RF09 | Registrar saídas | Adaptado | a saída nasce do pedido aprovado (RN03) |
| RF10 | Cadastrar obras | Implementado | com cliente, responsável e data de início |
| RF11 | Associar materiais às obras | Retirado do escopo | a associação vem dos pedidos (consumo por obra, RF21) |
| RF12 | Solicitar materiais | Implementado | pedido com vários materiais |
| RF13 | Consultar o status das solicitações | Implementado | tela Requisições |
| RF14 | Aprovar ou rejeitar solicitações | Adaptado | decisão automática por saldo e prioridade |
| RF15 | Registrar devoluções | Implementado | limite por obra e material (RN21) |
| RF16 | Responsável por movimentação | Implementado | inclusive nas saídas |
| RF17 | Histórico das movimentações | Implementado | filtros, paginação e CSV |
| RF18 | Alertas de estoque mínimo | Implementado | dashboard e relatório de estoque crítico |
| RF19 | Consultar o estoque | Implementado | listas por tela e Busca global |
| RF20 | Relatórios | Implementado | seis relatórios com CSV |
| RF21 | Materiais utilizados por obra | Implementado | consumo líquido de devoluções |
| RF22 | Processar solicitações simultâneas | Implementado | fila de prioridade e workers |
| RF23 | Impedir estoque inconsistente | Implementado | lock pessimista; testes de estresse |
| RF24 | Logs de operações críticas | Implementado | auditoria e livro-razão |
| RF25 | Testes de carga | Implementado | `benchmarks/` |
| RF26 | Comparar sequencial e paralelo | Implementado | `docs/benchmark.md` |

Resumo: 22 implementados, 3 adaptados (RF03, RF09, RF14) e 1 retirado (RF11), todos justificados na Sprint 08.

## Requisitos não funcionais

| Código | Requisito | Situação | Como é atendido |
|---|---|---|---|
| RNF01, RNF02 | Autenticação e autorização por perfil | Atendido | JWT; `exigir_perfis`; matriz de permissões testada |
| RNF03 | Integridade dos dados | Atendido | transações, chaves estrangeiras, `NUMERIC` |
| RNF04 | Múltiplos usuários simultâneos | Atendido | API assíncrona, pool de conexões, workers |
| RNF05, RNF06, RNF14, RNF16 | Concorrência segura, sem condição de corrida | Atendido | `FOR UPDATE`, senhas por material; teste de estresse e controle negativo |
| RNF07 | Mecanismos transacionais | Atendido | débito, saída e status na mesma transação |
| RNF08 | Arquitetura modular | Atendido | `api/`, `services/`, `core/` |
| RNF09 | Tratamento adequado de erros | Atendido | mensagens em português com rótulo do campo; sem 500 na sondagem (139 casos) |
| RNF10 | Registro para auditoria | Atendido | `auditoria` e `movimentacoes_estoque` |
| RNF11 | Manutenção e evolução | Atendido | migrações Alembic, testes automatizados, documentação gerada do código |
| RNF12 | Versionamento com Git | Parcial | repositório no GitHub; commits por funcionalidade feitos até a Sprint 10 (ainda locais, falta o `git push`); autoria concentrada em uma conta |
| RNF13, RNF15 | Tempo de resposta e volumes variados | Atendido | benchmark com throughput e latência p95 (`docs/benchmark.md`) |
