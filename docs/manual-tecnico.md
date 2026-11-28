# Manual Técnico — ElectroStock

Versão **1.0.0** (tag `v1.0.0`) · Sprint 12 · Grupo 9 (Fábrica de Software) · Repositório: <https://github.com/araujx11/Estoque-eletrico>

Este manual é para quem vai instalar, executar, manter ou continuar o desenvolvimento do ElectroStock. Ele resume e aponta para os
documentos detalhados da pasta `docs/`, que são a referência de cada assunto.

## 1. Visão geral da arquitetura

O sistema é uma API REST assíncrona (FastAPI) que também serve o frontend. Os pedidos de material não são processados na requisição HTTP:
eles entram em uma **fila de prioridade** e são consumidos por **workers** concorrentes. A consistência do estoque é garantida por
**lock pessimista no PostgreSQL** (`SELECT … FOR UPDATE`), não pela fila.

![Arquitetura](img/arquitetura.png)

| Camada | Tecnologia | Pasta | Responsabilidade |
|---|---|---|---|
| Frontend | HTML, CSS, JavaScript (módulos ES), Chart.js | `frontend/` | 10 telas, roteamento por `#/rota`, menu por perfil |
| API | FastAPI, Uvicorn, Pydantic 2 | `app/api/` | rotas REST, validação, autenticação JWT, autorização por perfil |
| Serviços | Python | `app/services/` | regras de negócio: estoque (lock), fila e workers, prioridade, diagnóstico, auditoria, limite de login, CSV |
| Núcleo | Python | `app/core/` | conexão ao banco, configuração, segurança, perfis, mensagens em português, fuso |
| Dados | PostgreSQL 16, SQLAlchemy 2 assíncrono, asyncpg, Alembic | `app/models.py`, `alembic/` | persistência, transações, migrações versionadas |

**Fluxo de um pedido** (detalhes em [`arquitetura.md`](arquitetura.md)):

1. `POST /pedidos` valida obra, materiais, unidades e permissões e grava uma `Requisicao` **PENDENTE** por item (resposta `202`).
2. Cada requisição entra na fila de prioridade (obra parada → nível da obra → prazo → mais antiga).
3. Um worker retira o item. Uma **senha por material** garante que pedidos do mesmo material sejam alocados na ordem de prioridade, enquanto materiais diferentes seguem em paralelo.
4. Em **uma transação**: trava a requisição e o material (`FOR UPDATE`), decide **aprovada / parcial / negada**, debita o estoque e grava a saída no livro-razão.
5. Falhas viram status **ERRO** e são reprocessadas com limite de tentativas e espera crescente. Várias instâncias da API dividem o trabalho com `FOR UPDATE SKIP LOCKED`.

## 2. Tecnologias, linguagens e bibliotecas

| Item | Versão | Uso |
|---|---|---|
| Python | 3.13 | linguagem do backend, testes e scripts |
| FastAPI | 0.115.0 | framework da API |
| Uvicorn | 0.32.0 | servidor ASGI |
| Pydantic | 2.9.2 | validação de entrada e saída |
| SQLAlchemy (asyncio) | 2.0.35 | ORM assíncrono |
| asyncpg | 0.30.0 | driver do PostgreSQL |
| Alembic | 1.14.0 | migrações do esquema |
| PyJWT | 2.10.1 | tokens de acesso |
| bcrypt | 4.2.1 | hash de senhas |
| python-dotenv | 1.0.1 | leitura do `.env` |
| python-multipart | 0.0.12 | formulário de login (OAuth2) |
| httpx | 0.27.2 | cliente HTTP (testes e `demo_concorrencia.py`) |
| PostgreSQL | 16 (imagem `postgres:16-alpine`) | banco de dados |
| Chart.js | 4.4.1, em `frontend/vendor/` | gráficos do dashboard (sem depender de internet) |
| pytest, pytest-asyncio | 8.3.3, 0.26.0 | testes automatizados (`requirements-dev.txt`) |
| matplotlib | 3.11.2 | gráficos do benchmark |
| Playwright (opcional) | — | roteiros de navegador em `tests_interface/` |

## 3. Organização dos módulos e componentes

```
app/
  main.py                 cria a aplicação, aplica migrações, cria o gestor inicial, sobe os workers e serve o frontend
  models.py               tabelas (SQLAlchemy): Usuario, Obra, Categoria, Material, Requisicao, MovimentacaoEstoque, LogAuditoria, TentativaLogin
  schemas.py              contratos de entrada e saída (Pydantic)
  core/
    database.py           engine assíncrona (pool 20 + 10), sessão, init_models() → alembic upgrade head com lock
    config.py             variáveis de ambiente
    security.py, auth.py  bcrypt, JWT, usuário atual, exigir_perfis(...)
    erros.py              tratadores de erro: mensagens em português com o rótulo de cada campo
    fuso.py               «dia» do negócio (FUSO_HORAS) para filtros, relatórios e CSV
    docs_api.py           grupos e resumos em português no Swagger
  services/
    estoque_service.py    processar_requisicao(): a seção crítica com FOR UPDATE
    fila_service.py       FilaRequisicoes, senhas por material, worker_loop, reprocessamento, SKIP LOCKED
    prioridade.py         chave de prioridade (usada pela fila e pelo diagnóstico)
    diagnostico_service.py simulação do déficit e semáforo
    auditoria_service.py, login_limite.py, usuario_service.py, csv_export.py, regras.py
  api/
    routes.py             materiais, obras, pedidos, requisições
    auth_routes.py        /auth e /usuarios
    estoque_routes.py     /movimentacoes e /auditoria
    categorias_routes.py, busca_routes.py, diagnostico_routes.py, relatorios.py
alembic/versions/         migrações 0001 a 0008
frontend/                 index.html, login.html, css/style.css, js/api.js, js/app.js, js/pages/*.js
scripts/                  seed_demo.py (dados de demonstração), gerar_docs_api.py (docs da API)
tests/                    502 testes pytest
tests_interface/          roteiros Playwright e sondagem da API
benchmarks/               benchmark de concorrência e controle negativo (sem lock)
devtools/dbutil.py        cria e limpa bancos descartáveis (só nomes *_test e *_bench)
docs/                     documentação (ver seção 11)
```

## 4. Estrutura do banco de dados

PostgreSQL 16, esquema versionado pelo Alembic (versão atual **0008**). O diagrama é gerado a partir de `app/models.py`.
Descrição completa em [`modelo-de-dados.md`](modelo-de-dados.md).

![Modelo de dados](img/modelo-de-dados.png)

| Tabela | Papel |
|---|---|
| `usuarios` | contas e perfis (gestor, almoxarife, engenheiro); engenheiro ligado a uma obra |
| `obras` | obras, prioridade, prazo, «parada por falta de material», andamento; exclusão lógica |
| `categorias` | categorias de material (nome único sem diferenciar maiúsculas) |
| `materiais` | catálogo e saldo (`NUMERIC(14,3)`), nível crítico, unidade; exclusão lógica |
| `requisicoes` | um item de pedido: quantidades, status, worker, controle da fila (reivindicação, tentativas, último erro) |
| `movimentacoes_estoque` | livro-razão: entrada, saída, ajuste, devolução, saldo após, responsável, obra |
| `auditoria` | quem fez o quê (nunca grava senha) |
| `tentativas_login` | falhas de login para o bloqueio temporário |
| `alembic_version` | versão do esquema |

Integridade: 10 chaves estrangeiras; quantidades em `NUMERIC(14,3)` e `Decimal` no código; débito, saída no livro-razão e status do pedido
na **mesma transação**; materiais e obras nunca são apagados (`ativo`, `desativado_em`).

## 5. Requisitos de ambiente e dependências

- **Python 3.13** (versão usada no desenvolvimento e nos testes).
- **Docker Desktop** (para o PostgreSQL) ou um PostgreSQL 16 acessível.
- **Git**.
- Navegador moderno para o frontend.
- Opcional: Google Chrome e `pip install playwright` para os roteiros de navegador.

Dependências Python: `requirements.txt` (execução) e `requirements-dev.txt` (testes e benchmark; inclui o anterior).

## 6. Instalação e configuração

```powershell
git clone https://github.com/araujx11/Estoque-eletrico.git
cd Estoque-eletrico
docker compose up -d                       # PostgreSQL 16 com o banco estoque_db
python -m venv venv
.\venv\Scripts\Activate.ps1                # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt            # ou requirements-dev.txt para rodar os testes
Copy-Item .env.example .env                # Linux/macOS: cp .env.example .env
```

Depois edite o `.env` (seção 8). **Não é preciso criar tabelas**: ao subir, a API aplica as migrações.

## 7. Procedimentos para executar o sistema

| Ação | Comando |
|---|---|
| Subir o banco | `docker compose up -d` |
| Subir a API, os workers e o frontend | `uvicorn app.main:app --reload` |
| Abrir o sistema | `http://127.0.0.1:8000/` (no Windows, prefira `127.0.0.1` a `localhost`) |
| Documentação interativa da API | `http://127.0.0.1:8000/docs` |
| Verificar se está no ar | `GET http://127.0.0.1:8000/health` → `{"status":"ok","workers_ativos":3}` |
| Carregar dados de demonstração | `python -m scripts.seed_demo` (senha dos usuários de demonstração: `demo12345`) |
| Cenário de concorrência do enunciado | `python demo_concorrencia.py` (com a API no ar; outro endereço: `DEMO_URL`) |
| Testes automatizados | `pytest` (502 testes, ~3 min; usa o banco `estoque_test`) |
| Benchmark | `python -m benchmarks.bench_concorrencia --rapido` |
| Versão do esquema / aplicar migrações | `python -m alembic current` / `python -m alembic upgrade head` |
| Regenerar a documentação da API | `python -m scripts.gerar_docs_api` |

Ao subir, a API executa nesta ordem: `alembic upgrade head` (com lock do Postgres para um processo por vez) → cria o gestor inicial
se não houver usuários → recoloca na fila as requisições pendentes → sobe `N_WORKERS` workers e a rotina de reprocessamento de erros.

**Primeiro acesso:** entre com `ADMIN_EMAIL` / `ADMIN_SENHA` do `.env`, abra **Usuários** e cadastre almoxarifes e engenheiros.

## 8. Variáveis de ambiente e serviços

O arquivo `.env` **não é versionado** (está no `.gitignore`); o modelo é o `.env.example`. Os padrões abaixo servem só para desenvolvimento:
em qualquer outro ambiente defina `SECRET_KEY`, `ADMIN_SENHA` e as credenciais do banco. Se a `SECRET_KEY` padrão estiver em uso,
a API avisa no log.

| Variável | Para que serve | Padrão |
|---|---|---|
| `DATABASE_URL` | conexão com o PostgreSQL (`postgresql+asyncpg://usuario:senha@host:porta/banco`) | banco do `docker-compose.yml` |
| `SECRET_KEY` | assina os tokens JWT; gere com `python -c "import secrets; print(secrets.token_urlsafe(48))"` | chave de desenvolvimento |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | validade da sessão | `480` |
| `ADMIN_NOME`, `ADMIN_EMAIL`, `ADMIN_SENHA` | gestor criado na primeira execução | `admin@estoque.local` |
| `N_WORKERS` | workers da fila (`0` = não processa) | `3` |
| `CORS_ORIGENS` | origens aceitas pelo CORS, separadas por vírgula | `*` |
| `FUSO_HORAS` | fuso do negócio em relação ao UTC | `-3` |
| `AUTO_MIGRAR` | aplica as migrações ao subir (`0` desliga) | `1` |
| `LOGIN_MAX_TENTATIVAS`, `LOGIN_MAX_TENTATIVAS_IP`, `LOGIN_BLOQUEIO_MIN` | bloqueio de login por e-mail e por IP | `5`, `20`, `15` |
| `FILA_LEASE_S`, `ERRO_REPROCESSAR_INTERVALO_S`, `ERRO_MAX_TENTATIVAS`, `ERRO_BACKOFF_BASE_S` | fila com vários processos e reprocessamento | `300`, `30`, `3`, `5` |
| `TEST_DATABASE_URL`, `BENCH_DATABASE_URL` | bancos descartáveis dos testes e do benchmark (nome deve terminar em `_test` / `_bench`) | `estoque_test`, `estoque_bench` |

Serviço externo necessário: **somente o PostgreSQL**. Não há serviço de e-mail, fila externa ou API de terceiros.

## 9. APIs e mecanismos de integração

API REST com **44 endpoints** (42 autenticados + login e saúde). Toda a documentação é **gerada do código**:

- [`api.md`](api.md): rotas, perfis, parâmetros, corpos, respostas, códigos de erro e exemplos (curl e PowerShell);
- [`openapi.json`](openapi.json): contrato OpenAPI 3.1;
- Swagger interativo em `/docs` (botão **Authorize**: usuário = e-mail).

Autenticação: `POST /auth/login` (formulário `username` + `password`) devolve `access_token`; as demais chamadas enviam
`Authorization: Bearer <token>`. Códigos: `401` sem login ou token inválido, `403` perfil sem permissão, `404` não encontrado,
`409` conflito de regra de negócio, `422` validação (com `campo` e `msg` em português), `429` login bloqueado.

Integração com outros sistemas: qualquer cliente HTTP pode usar a API. Os relatórios, o histórico e a auditoria aceitam `formato=csv`
(separador `;`, UTF-8 com BOM, vírgula decimal: abre direto no Excel).

## 10. Componente de processamento e otimização

O ElectroStock **não usa IA generativa nem aprendizado de máquina**. O componente inteligente do projeto é o **motor de processamento
paralelo com priorização e previsão de déficit**:

| Parte | Onde | O que faz |
|---|---|---|
| Fila de prioridade | `fila_service.py`, `prioridade.py` | ordena por obra parada, nível da obra, prazo e chegada |
| Workers concorrentes | `fila_service.worker_loop` | `N_WORKERS` tarefas asyncio processam em paralelo |
| Senhas por material | `fila_service.py` | prioridade respeitada na alocação mesmo com vários workers (achado 14) |
| Lock pessimista | `estoque_service.processar_requisicao` | `SELECT … FOR UPDATE`: estoque nunca negativo nem entregue duas vezes |
| Vários processos | `reivindicar_e_enfileirar` | `FOR UPDATE SKIP LOCKED` e prazo de reivindicação |
| Reprocessamento | `reprocessar_erros_loop` | tentativas com espera crescente; idempotente (não debita duas vezes) |
| Diagnóstico de déficit | `diagnostico_service.py` | simula a distribuição com a mesma chave de prioridade; semáforo e «e se…?» |

**Resultado medido** ([`benchmark.md`](benchmark.md), 2 000 requisições): vários workers dão **≈ 2,2× (alta contenção) a ≈ 2,8× (baixa)**
sobre o processamento sequencial; 4 processos chegaram a **4,8×** com materiais diferentes. Sem o lock (controle negativo), 4 workers
entregaram **2 394 unidades a mais** do que havia; com o lock, **0 violações** em todas as execuções, a um custo de ≈ 14–22 % de throughput.

## 11. Documentação relacionada

| Documento | Conteúdo |
|---|---|
| [`manual-do-usuario.md`](manual-do-usuario.md) | uso das telas e fluxos, com capturas |
| [`arquitetura.md`](arquitetura.md) | camadas, fluxo do pedido, todos os endpoints com perfis |
| [`modelo-de-dados.md`](modelo-de-dados.md) | diagrama, relacionamentos, integridade, migrações |
| [`requisitos.md`](requisitos.md) | situação final dos requisitos funcionais e não funcionais |
| [`regras-de-negocio.md`](regras-de-negocio.md) | regras RN01 a RN29 e onde cada uma é garantida |
| [`relatorios-e-diagnostico.md`](relatorios-e-diagnostico.md) | cálculos dos relatórios e do semáforo |
| [`api.md`](api.md), [`openapi.json`](openapi.json) | referência da API |
| [`testes.md`](testes.md) | estratégia, execução, cobertura e roteiros de navegador |
| [`achados.md`](achados.md) | defeitos e limitações encontrados, correções e pendências |
| [`benchmark.md`](benchmark.md) | metodologia e resultados do benchmark |

## 12. Manutenção e continuidade do desenvolvimento

**Antes de cada commit:** `pytest` deve passar inteiro. Ele protege o que é fácil de quebrar sem perceber:

- `test_matriz_permissoes.py` falha se uma rota nova não declarar quais perfis podem usá-la;
- `test_docs_api.py` falha se `docs/api.md` / `docs/openapi.json` ficarem desatualizados (rode `python -m scripts.gerar_docs_api`);
- `test_validacao_ampla.py` falha se um campo novo não tiver rótulo em português em `app/core/erros.py`.

**Receitas comuns:**

| Tarefa | Passos |
|---|---|
| Nova coluna ou tabela | alterar `app/models.py` → `python -m alembic revision --autogenerate -m "descricao"` → revisar o arquivo em `alembic/versions/` (numerar `0009_…`) → `python -m alembic upgrade head` → testes |
| Nova rota | criar no módulo de `app/api/` com `Depends(exigir_perfis(...))` → incluir na política de `test_matriz_permissoes.py` → rótulos dos campos em `erros.py` → regenerar a documentação da API |
| Nova tela | criar `frontend/js/pages/<tela>.js` exportando `titulo`, `perfis` e `montar(el, usuario)` → registrar em `ROTAS` de `frontend/js/app.js`; usar `esc()` de `api.js` em todo texto inserido no HTML |
| Mudar a regra de alocação | `app/services/estoque_service.py` (seção crítica) e `prioridade.py`; manter o débito dentro da transação com `FOR UPDATE` e rodar `test_concorrencia.py` e o benchmark |

**Cuidados:**

- Nunca debitar estoque fora de `processar_requisicao` nem sem `FOR UPDATE`.
- Nunca apagar materiais ou obras: usar a exclusão lógica (o histórico depende deles).
- Testes e benchmark só rodam em bancos `*_test` / `*_bench`; `devtools/dbutil.py` recusa os demais.
- Não versionar `.env`, `venv/`, caches nem logs (já no `.gitignore`).
- Backup do banco: `docker exec estoque_postgres pg_dump -U estoque_user estoque_db > backup.sql`.

**Próximos passos técnicos** (pendências registradas em [`achados.md`](achados.md)): fila externa (Redis ou RabbitMQ) para prioridade
global entre processos (achados 6 e 17), reavaliar a prioridade de pedidos já na fila (7), varredura periódica de pendentes antigos (4),
recusar alteração de quantidade no `PUT /materiais` (10) e fundir débito e registro em um só comando SQL (13).
