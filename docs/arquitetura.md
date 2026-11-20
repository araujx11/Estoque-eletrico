# Arquitetura do ElectroStock

Atualizada na Sprint 09 para refletir o sistema como ele está hoje (Sprints 01 a 08). A fonte de cada tabela abaixo é o código:
os endpoints e os perfis saem da política declarada em `tests/test_matriz_permissoes.py`.

![Arquitetura](img/arquitetura.png)

## Camadas

| Camada | Tecnologia | Onde fica | Papel |
|---|---|---|---|
| Frontend | HTML, CSS e JavaScript (módulos ES), Chart.js | `frontend/` | 10 telas por perfil, roteador por endereço (`#/rota`), servido pela própria API |
| API | Python 3, FastAPI, Uvicorn (assíncrona) | `app/api/` | Rotas REST, validação (Pydantic), autenticação JWT e autorização por perfil |
| Serviços | Python | `app/services/` | Regras de negócio: estoque (lock), fila e workers, diagnóstico, auditoria, limite de login, CSV, unidades inteiras |
| Núcleo | Python | `app/core/` | Banco, configuração, segurança (bcrypt, JWT), perfis, mensagens em português, fuso do negócio |
| Dados | PostgreSQL 16 (Docker), SQLAlchemy 2 assíncrono, Alembic | `app/models.py`, `alembic/` | Persistência, transações, `SELECT … FOR UPDATE`, migrações versionadas |

## Fluxo de um pedido

1. O engenheiro envia `POST /pedidos` com um ou mais materiais. A API valida (obra, material, unidade inteira, obra finalizada ou desativada) e grava uma requisição `PENDENTE` por item.
2. Cada requisição entra na **fila de prioridade** (em memória): obra parada por falta de material, nível da obra, prazo, mais antiga.
3. Um dos **3 workers** retira o próximo item. A fila dá uma **senha por material**, então pedidos do mesmo material são atendidos na ordem de prioridade, e materiais diferentes seguem em paralelo.
4. Em **uma transação**, o worker trava a requisição e depois o material (`FOR UPDATE`), decide aprovada, parcial ou negada, debita o estoque e grava a saída no livro-razão com o solicitante como responsável.
5. O frontend atualiza a lista sozinho. Requisições em erro são reprocessadas com limite de tentativas; várias instâncias da API reivindicam requisições com `SKIP LOCKED`.

A fila só organiza a ordem. **A garantia de consistência vem da transação com lock no banco**, não da fila.

## Perfis e permissões

Validadas no servidor em cada rota (401 sem login, 403 sem permissão). A política completa está na coluna «Perfis» da tabela de endpoints e
é testada automaticamente (`tests/test_matriz_permissoes.py`: toda rota precisa estar na tabela de política). O engenheiro só vê e opera dados da própria obra.

## Endpoints (42 rotas autenticadas)

| Método | Rota | Perfis | O que faz |
|---|---|---|---|
| `GET` | `/auditoria` | gestor | Registro de ações (filtros, histórico de um registro, CSV) |
| `GET` | `/auditoria/acoes` | gestor | Ações já registradas (para o filtro) |
| `GET` | `/auth/me` | todos | Dados do usuário logado |
| `GET` | `/busca` | todos | Busca global em materiais, obras, pedidos, movimentações e usuários |
| `GET` | `/categorias` | todos | Lista categorias com a contagem de materiais |
| `POST` | `/categorias` | gestor, almoxarife | Cadastra categoria |
| `DELETE` | `/categorias/{categoria_id}` | gestor | Remove categoria sem materiais |
| `PUT` | `/categorias/{categoria_id}` | gestor, almoxarife | Renomeia categoria |
| `GET` | `/dashboard/completo` | todos | Tudo o que o painel precisa em uma chamada |
| `GET` | `/dashboard/resumo` | todos | Números do painel (versão curta) |
| `GET` | `/diagnostico/deficit` | gestor, almoxarife | Previsão da distribuição do estoque entre os pedidos abertos |
| `POST` | `/diagnostico/simular` | gestor, almoxarife | Simula um pedido hipotético |
| `GET` | `/materiais` | todos | Lista materiais (filtros: busca, críticos, categoria) |
| `POST` | `/materiais` | gestor, almoxarife | Cadastra material |
| `DELETE` | `/materiais/{material_id}` | gestor | Desativa material (exclusão lógica) |
| `PATCH` | `/materiais/{material_id}` | gestor | Reativa (ou desativa) material |
| `PUT` | `/materiais/{material_id}` | gestor, almoxarife | Edita material |
| `GET` | `/movimentacoes` | gestor, almoxarife | Histórico do livro-razão (filtros, paginação, CSV) |
| `POST` | `/movimentacoes/ajuste` | gestor, almoxarife | Registra ajuste de inventário |
| `POST` | `/movimentacoes/devolucao` | gestor, almoxarife | Registra devolução de uma obra |
| `POST` | `/movimentacoes/entrada` | gestor, almoxarife | Registra entrada de material |
| `GET` | `/obras` | todos | Lista obras |
| `POST` | `/obras` | gestor | Cadastra obra (cliente, responsável, início, prazo, prioridade) |
| `DELETE` | `/obras/{obra_id}` | gestor | Desativa obra (exclusão lógica) |
| `PATCH` | `/obras/{obra_id}` | gestor | Reativa (ou desativa) obra |
| `PATCH` | `/obras/{obra_id}/andamento` | gestor | Atualiza progresso e finaliza a obra |
| `POST` | `/pedidos` | gestor, engenheiro | Cria um pedido com vários materiais (202: processado pela fila) |
| `GET` | `/relatorios/consumo` | todos | Consumo líquido por obra e material (CSV) |
| `GET` | `/relatorios/desempenho` | gestor, almoxarife | Espera na fila e pedidos processados (CSV) |
| `GET` | `/relatorios/estoque-critico` | todos | Materiais no nível crítico (CSV) |
| `GET` | `/relatorios/movimentacoes` | gestor, almoxarife | Entradas, saídas, devoluções e ajustes por material (CSV) |
| `GET` | `/relatorios/requisicoes-por-periodo` | todos | Pedidos por dia ou semana (CSV) |
| `GET` | `/relatorios/taxa-atendimento` | todos | Aprovados, parciais e negados (CSV) |
| `GET` | `/requisicoes` | todos | Lista requisições (filtros) |
| `POST` | `/requisicoes` | gestor, engenheiro | Cria uma requisição avulsa |
| `GET` | `/requisicoes/{requisicao_id}` | todos | Situação de uma requisição |
| `GET` | `/resumo` | gestor, almoxarife | Contagem de pedidos por status |
| `GET` | `/unidades` | todos | Unidades de medida (e quais só aceitam inteiros) |
| `GET` | `/usuarios` | gestor | Lista usuários |
| `POST` | `/usuarios` | gestor | Cadastra usuário |
| `PATCH` | `/usuarios/{usuario_id}` | gestor | Edita nome, perfil, obra e situação |
| `POST` | `/usuarios/{usuario_id}/redefinir-senha` | gestor | Redefine a senha de um usuário |

Sem login existem apenas `POST /auth/login`, `GET /health` e as páginas estáticas (`/`, `/login`, `/static/*`). A documentação interativa fica em `/docs`.

## Configuração (variáveis de ambiente)

| Variável | Padrão | Para que serve |
|---|---|---|
| `DATABASE_URL` | PostgreSQL do `docker-compose.yml` | conexão com o banco |
| `SECRET_KEY` | chave de desenvolvimento | assina os tokens JWT (troque em produção) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `480` | validade do token |
| `ADMIN_NOME`, `ADMIN_EMAIL`, `ADMIN_SENHA` | `admin@estoque.local` / `admin12345` | gestor criado na primeira execução |
| `N_WORKERS` | `3` | workers da fila |
| `FUSO_HORAS` | `-3` | fuso do negócio em relação ao UTC: vale para filtros de data, relatórios por dia e CSV |
| `AUTO_MIGRAR` | `1` | aplica as migrações do Alembic ao subir a API |
| `LOGIN_MAX_TENTATIVAS`, `LOGIN_MAX_TENTATIVAS_IP`, `LOGIN_BLOQUEIO_MIN` | `5`, `20`, `15` | limite de tentativas de login |
| `FILA_LEASE_S`, `ERRO_REPROCESSAR_INTERVALO_S`, `ERRO_MAX_TENTATIVAS`, `ERRO_BACKOFF_BASE_S` | `300`, `30`, `3`, `5` | fila com vários processos e reprocessamento de erros |

## Estrutura do repositório

```
app/
  main.py                       entrada da aplicação; sobe os workers e serve o frontend
  models.py, schemas.py         modelos SQLAlchemy e validação Pydantic
  core/                         database, config, security, auth (perfis), erros (pt-BR), fuso
  services/                     estoque_service, fila_service, prioridade, diagnostico_service, auditoria_service,
                                login_limite, usuario_service, csv_export, regras
  api/                          routes, auth_routes, estoque_routes, categorias_routes, relatorios, busca_routes, diagnostico_routes
alembic/versions/               migrações 0001 a 0008
frontend/                       index.html, login.html, css/, js/ (api.js, app.js, pages/*.js)
tests/                          pytest: 500 testes (ver docs/testes.md)
tests_interface/                roteiros de navegador (Playwright) e sondagem da API
benchmarks/                     benchmark de concorrência e controle negativo
scripts/seed_demo.py            dados fictícios de demonstração
docs/                           arquitetura, modelo de dados, requisitos, regras de negócio, testes, achados, benchmark
```
