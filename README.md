# ElectroStock — Controle de Estoque Paralelo para Engenharia Elétrica

Sistema web de controle de estoque com **processamento concorrente de requisições**, feito para uma empresa
fictícia de engenharia elétrica (E&S Engenharia e Consultoria) com várias obras simultâneas (Recife, Jaboatão, Olinda...).

**Versão atual: 1.0.0 (versão final, code freeze na Sprint 12; tag `v1.0.0`).** Projeto da disciplina Fábrica de Software, **Grupo 9**.

**Manuais:** [Manual do Usuário](docs/manual-do-usuario.md) (como usar cada tela, com capturas) · [Manual Técnico](docs/manual-tecnico.md) (arquitetura, instalação, configuração, API e manutenção) · [Apresentação e vídeos](docs/apresentacao.md) (roteiro, falas e checklist).

## Objetivo da solução

Várias obras pedem os mesmos materiais ao mesmo tempo, e o almoxarifado precisa saber **quem recebe primeiro, quanto falta e o que
foi movimentado**. O ElectroStock:

- impede que o estoque fique negativo ou seja «prometido» duas vezes (lock pessimista no banco);
- atende os pedidos por **prioridade** (obra parada, nível da obra, prazo, ordem de chegada), com vários workers em paralelo;
- mostra o **déficit antes de acontecer** (diagnóstico com semáforo e simulação «e se…?»);
- guarda **todo o histórico** (livro-razão de movimentações, devoluções, auditoria) e gera **relatórios com CSV**;
- separa o que cada **perfil** pode fazer (gestor, almoxarife, engenheiro).

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.13, FastAPI, Uvicorn, Pydantic 2 (API REST assíncrona) |
| Banco de dados | PostgreSQL 16 (Docker), SQLAlchemy 2 assíncrono + asyncpg, **Alembic** (migrações) |
| Segurança | JWT (PyJWT), senhas com bcrypt, limite de tentativas de login |
| Frontend | HTML, CSS e JavaScript puros (módulos ES), Chart.js (servido localmente, funciona sem internet); servido pela própria API |
| Testes | pytest + pytest-asyncio (502 testes, 96 % de cobertura), Playwright (roteiros de navegador) |
| Infraestrutura | Docker Compose (PostgreSQL) |

## Requisitos para executar

- **Python 3.13** (versão usada no desenvolvimento e nos testes)
- **Docker Desktop** (para o PostgreSQL) ou um PostgreSQL 16 próprio
- **Git**
- Opcional, só para os roteiros de navegador: Google Chrome e `pip install playwright`

## Equipe (Grupo 9)

| Integrante | Matrícula | Papel |
|---|---|---|
| Paulo Vinicius Feliciano de Souza | 001618133 | Scrum Master / Product Owner |
| Wagner Vinícius Cassimiro da Silva | 01615748 | Desenvolvimento |
| Lucas Araújo da Silva | 01589449 | Desenvolvimento |

Repositório: <https://github.com/araujx11/Estoque-eletrico>

## Documentação

| Documento | Conteúdo |
|---|---|
| [`docs/manual-do-usuario.md`](docs/manual-do-usuario.md) | **manual do usuário**: acesso, perfis, telas, passo a passo dos fluxos, mensagens e situações comuns |
| [`docs/manual-tecnico.md`](docs/manual-tecnico.md) | **manual técnico**: arquitetura, tecnologias, módulos, banco, instalação, variáveis, API, motor de processamento e manutenção |
| [`docs/api.md`](docs/api.md) | **documentação da API**: 44 endpoints com perfis, parâmetros, corpos, respostas, códigos de erro e exemplos reais (contrato em [`docs/openapi.json`](docs/openapi.json); Swagger em `/docs`) |
| [`docs/arquitetura.md`](docs/arquitetura.md) | camadas, fluxo do pedido, **todos os endpoints com os perfis**, variáveis de ambiente, estrutura |
| [`docs/modelo-de-dados.md`](docs/modelo-de-dados.md) | diagrama gerado do código, relacionamentos, regras de integridade, migrações |
| [`docs/requisitos.md`](docs/requisitos.md) | situação final dos requisitos funcionais e não funcionais |
| [`docs/regras-de-negocio.md`](docs/regras-de-negocio.md) | regras RN01 a RN29, com onde cada uma é garantida |
| [`docs/testes.md`](docs/testes.md) | estratégia, como executar, suítes, cobertura (96 %) e roteiros de navegador |
| [`docs/achados.md`](docs/achados.md) | bugs e fragilidades encontrados, com a correção |
| [`docs/benchmark.md`](docs/benchmark.md) | metodologia e resultados do benchmark de concorrência |

## O problema que o sistema resolve

Várias equipes podem pedir o mesmo material ao mesmo tempo. Sem controle
de concorrência, isso permite que o sistema "libere" mais material do que
existe em estoque (race condition clássica). Este projeto resolve isso com
**lock pessimista no banco** (`SELECT ... FOR UPDATE`), não com lock na
aplicação — o que garante a integridade mesmo se você escalar para vários
processos/instâncias da API no futuro.

## Arquitetura

```
Cliente ──POST /requisicoes──▶ API (FastAPI)
                                   │
                                   ▼
                         cria Requisicao (PENDENTE)
                                   │
                                   ▼
                     Fila de prioridade (em memória, asyncio)
                                   │
                ┌──────────────────┼──────────────────┐
                ▼                  ▼                  ▼
           worker-1           worker-2           worker-3
                │                  │                  │
                └──────────────────┼──────────────────┘
                                   ▼
                    processar_requisicao()
                    SELECT ... FOR UPDATE no Material
                    (trava a linha até o commit)
                                   ▼
                              PostgreSQL
```

**Por que a fila não é o que garante consistência:** a fila só organiza
a *ordem* de processamento e a prioridade. A garantia real vem da
transação com `FOR UPDATE` em `app/services/estoque_service.py` — é ela
que impede dois workers de debitarem o mesmo estoque ao mesmo tempo.

### Critérios de priorização (em `fila_service.py`)
1. Obra parada por falta de material
2. Nível de prioridade da obra (1 = mais urgente)
3. Prazo de entrega mais próximo
4. Requisição mais antiga (desempate)

## Como rodar

### Antes de começar: baixe o código
```powershell
git clone https://github.com/araujx11/Estoque-eletrico.git
cd Estoque-eletrico
```
Todos os comandos abaixo são executados na pasta do projeto.

### 1. Suba o PostgreSQL
```powershell
docker compose up -d
```

### 2. Configure o `.env`
```powershell
Copy-Item .env.example .env
```
Edite o `.env` (ele está no `.gitignore`):

| Variável | Para que serve | Padrão (só dev) |
|---|---|---|
| `DATABASE_URL` | conexão com o PostgreSQL | usuário/senha do `docker-compose.yml` |
| `SECRET_KEY` | chave que assina os JWT (gere uma: `python -c "import secrets; print(secrets.token_urlsafe(48))"`) | chave fixa de desenvolvimento |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | validade do token | `480` (8 h) |
| `ADMIN_NOME`, `ADMIN_EMAIL`, `ADMIN_SENHA` | gestor criado na 1ª execução | `admin@estoque.local` / `admin12345` |
| `CORS_ORIGENS` | origens aceitas pelo CORS, separadas por vírgula (o frontend da própria API não precisa) | `*` (só desenvolvimento) |

### 3. Crie o ambiente virtual e instale as dependências
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1                # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
```

### 4. Suba a API
```powershell
uvicorn app.main:app --reload
```
Sobe também os **3 workers** da fila (`N_WORKERS` em `app/main.py`).

- **Frontend:** http://127.0.0.1:8000/
- **Swagger:** http://127.0.0.1:8000/docs (botão **Authorize**: `username` = e-mail, `password` = senha). Referência completa em [`docs/api.md`](docs/api.md).

No Windows, prefira `127.0.0.1` a `localhost` (o `localhost` pode demorar por causa do IPv6).

### Configuração do banco de dados
O `docker compose up -d` (passo 1) cria o PostgreSQL com o banco `estoque_db`, usuário `estoque_user` e senha `estoque_pass` (só para desenvolvimento;
veja `docker-compose.yml`). **Não é preciso criar tabelas à mão:** ao subir, a API aplica as migrações do Alembic (`alembic/versions/0001` a `0008`) e cria o
gestor inicial do `.env`. Para usar outro PostgreSQL, ajuste só o `DATABASE_URL` do `.env`. Detalhes e comandos em [Migrações com Alembic](#migrações-com-alembic);
o esquema final (tabelas, chaves e regras) está em [`docs/modelo-de-dados.md`](docs/modelo-de-dados.md).

### Primeiro acesso
Se a tabela de usuários estiver vazia, a API cria um **gestor** com as credenciais
`ADMIN_EMAIL` / `ADMIN_SENHA` do `.env` e avisa no log para trocar a senha. Entre com ele em
http://localhost:8000/, abra **Usuários** e cadastre almoxarifes e engenheiros
(engenheiro precisa de uma obra). Para trocar a senha do gestor, use "Redefinir senha" na mesma tela.

### Perfis e permissões
Validadas no backend (401 sem login, 403 sem permissão); o frontend só esconde o que o perfil não pode usar. A política de **todas as rotas** está em
[`docs/arquitetura.md`](docs/arquitetura.md) e é testada em `tests/test_matriz_permissoes.py` (rota nova sem política declarada derruba a suíte).

| Recurso | gestor | almoxarife | engenheiro |
|---|:-:|:-:|:-:|
| Usuários (criar, listar, editar, redefinir senha) e Auditoria | ✅ | ❌ | ❌ |
| Obras: consultar | todas | todas | só a sua |
| Obras: cadastrar, andamento, desativar, reativar | ✅ | ❌ | ❌ |
| Materiais: consultar | ✅ | ✅ | ✅ (leitura) |
| Materiais e categorias: cadastrar e editar | ✅ | ✅ | ❌ |
| Materiais e categorias: desativar, reativar, remover | ✅ | ❌ | ❌ |
| Entradas, ajustes, devoluções e histórico de movimentações | ✅ | ✅ | ❌ |
| Pedidos: consultar | todos | todos | só os da sua obra |
| Pedidos: criar | qualquer obra | ❌ | só a sua obra |
| Dashboard e Busca | completos | completos | só a sua obra |
| Diagnóstico de déficit | ✅ | ✅ | ❌ |
| Relatórios de consumo, período, estoque crítico e taxa | todos | todos | só a sua obra |
| Relatórios de movimentações e de desempenho | ✅ | ✅ | ❌ |

Cada requisição guarda o `solicitante_id` (usuário logado) e a saída no livro-razão guarda o mesmo responsável.

### Telas
| Tela (menu) | Para quê | Perfis |
|---|---|---|
| **Dashboard** | 6 indicadores clicáveis, 5 gráficos, atividade recente do estoque, alertas de estoque crítico, seletor de período | todos (engenheiro: só a sua obra) |
| **Busca** | procura em materiais, obras, pedidos, movimentações e usuários, conforme o perfil | todos |
| **Diagnóstico de déficit** | simula a distribuição do estoque atual entre os pedidos abertos, com semáforo e simulação «e se…?» | gestor, almoxarife |
| **Materiais** | cadastro e edição, categorias, filtros (categoria, só críticos), desativar e reativar | todos (edição: gestor e almoxarife) |
| **Movimentações** | entrada, ajuste e devolução; histórico com filtros e **CSV** | gestor, almoxarife |
| **Obras** | cadastro com cliente, responsável, início e prazo; andamento; desativar e reativar | gestor (almoxarife consulta; engenheiro vê a sua) |
| **Requisições** | pedidos com vários materiais, filtros, atualização automática, atalho «Devolver» | todos |
| **Relatórios** | seis relatórios (consumo, período, estoque crítico, taxa, movimentações, desempenho) com **CSV** | todos (escopo por perfil) |
| **Usuários** | cadastro, edição, desativação e redefinição de senha | gestor |
| **Auditoria** | quem fez o quê, histórico de um registro, **CSV**; nunca grava senhas | gestor |

A lista completa de endpoints, com os perfis de cada um, está em [`docs/arquitetura.md`](docs/arquitetura.md). Regras de cálculo dos relatórios e do semáforo do diagnóstico:
[`docs/relatorios-e-diagnostico.md`](docs/relatorios-e-diagnostico.md).

### Dados de demonstração (para vídeos/apresentação)
Dados **fictícios** (25+ materiais elétricos, 3 obras, ~30 dias de pedidos e movimentações, pedidos abertos para o diagnóstico mostrar 🟢🟡🔴):
```powershell
python -m scripts.seed_demo            # idempotente: se a demo já existe, não faz nada
python -m scripts.seed_demo --reset    # APAGA TODO o banco apontado por DATABASE_URL e recria a demo (pede confirmação)
$env:N_WORKERS = "0"; uvicorn app.main:app   # mantém os pedidos abertos para o Diagnóstico (sem workers)
```
Usuários de demonstração (senha de todos: `demo12345`): `gestor@demo.local`, `almoxarife@demo.local`,
`eng.recife@demo.local`, `eng.jaboatao@demo.local`, `eng.olinda@demo.local`.
Roteiro sugerido: com `N_WORKERS=0`, mostre o Diagnóstico (🔴 Cabo 10 mm²: estoque 100 m, demanda 120 m, déficit 20 m); depois reinicie a API
com **`N_WORKERS=1`** e veja os pedidos serem processados exatamente como o diagnóstico previu (conferido: 8 de 8 pedidos).
Até a Sprint 05, com `N_WORKERS=3` o resultado podia divergir da previsão quando dois pedidos do mesmo material eram processados ao mesmo tempo
(achado 14); com as **senhas por material** a prioridade vale na alocação também com vários workers (ver `docs/achados.md` e `docs/relatorios-e-diagnostico.md`).

### Testes automatizados e benchmark

Rodam em bancos **separados** do de desenvolvimento, no mesmo PostgreSQL do `docker-compose`:
`estoque_test` (testes) e `estoque_bench` (benchmark). Eles são **criados automaticamente** (a ferramenta
conecta no banco `postgres` com isolamento AUTOCOMMIT e faz `CREATE DATABASE` se não existir) e o schema do
`estoque_test` é recriado a cada execução. Por segurança, `devtools/dbutil.py` recusa qualquer banco cujo
nome não termine em `_test` ou `_bench`, então o `estoque_db` nunca é tocado.

| Variável | Padrão |
|---|---|
| `TEST_DATABASE_URL` | `postgresql+asyncpg://estoque_user:estoque_pass@localhost:5432/estoque_test` |
| `BENCH_DATABASE_URL` | `postgresql+asyncpg://estoque_user:estoque_pass@localhost:5432/estoque_bench` |
| `N_WORKERS` | `3` (número de workers da API; ver `app/main.py`) |
| `FILA_LEASE_S` | `300` (segundos que uma reivindicação da fila vale antes de outro processo retomá-la) |
| `ERRO_REPROCESSAR_INTERVALO_S` | `30` (de quanto em quanto tempo a API reprocessa requisições em erro; `0` desliga) |
| `ERRO_MAX_TENTATIVAS` | `3` (falhas aceitas antes do erro definitivo) |
| `ERRO_BACKOFF_BASE_S` | `5` (espera após a 1ª falha; dobra a cada falha) |
| `AUTO_MIGRAR` | `1` (aplica as migrações do Alembic ao subir a API; `0` desliga) |
| `FUSO_HORAS` | `-3` (fuso do negócio em relação ao UTC; vale para filtros de data, relatórios por dia e CSV) |
| `LOGIN_MAX_TENTATIVAS` | `5` (falhas de login por e-mail antes do bloqueio) |
| `LOGIN_MAX_TENTATIVAS_IP` | `20` (falhas por IP; maior porque vários usuários podem dividir um IP) |
| `LOGIN_BLOQUEIO_MIN` | `15` (minutos de bloqueio / janela de contagem) |

```powershell
docker compose up -d                       # o Postgres precisa estar no ar
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt        # pytest, pytest-asyncio, matplotlib

pytest                                     # tudo: 502 testes (~3 min)
pytest -m "not stress"                     # pula o teste de estresse (200 requisições simultâneas)
pytest tests/test_senhas_fila.py tests/test_prioridade_concorrente.py tests/test_reprocessamento.py   # achados 14 e 1 (corrigidos)
```

O que os testes cobrem: regras de alocação (aprovada/parcial/negada), o cenário do enunciado (100 m, 40/30/50
simultâneos), estresse com 200 requisições disputando um material, isolamento entre materiais, ordem da
fila de prioridade, priorização de ponta a ponta com 1 worker, reprocessamento e reinício, validação de
entradas (404/422/409), login/401/403 por perfil e um fluxo completo pela API com workers reais.
Os **achados 1** (reprocessamento duplicava o débito) e **14** (com vários workers a prioridade podia inverter na alocação) foram
**corrigidos na Sprint 05**: os testes que os documentavam (`xfail`) agora passam, e há testes novos de idempotência, de senhas por
material e de mensagens de erro em português (`tests/test_mensagens_erro.py`). Regras de negócio: `docs/regras-de-negocio.md`.

#### Benchmark de concorrência
```powershell
python -m benchmarks.bench_concorrencia --rapido     # versão curta (~2 min)
python -m benchmarks.bench_concorrencia              # completa (~30-40 min)
python -m benchmarks.bench_concorrencia --requisicoes 1000 --workers 1,2,4,8,16,32 --execucoes 3
python -m benchmarks.relatorio                       # regenera resumo.md e gráficos a partir do CSV
```
Parâmetros: `--requisicoes` (2000), `--materiais` (50), `--workers` (1,2,4,8,16), `--execucoes` (5, mais 1 de
aquecimento descartada), `--processos` (2,4: modo multiprocesso), `--workers-controle` (1,4,16),
`--sem-controle`, `--semente`, `--saida`, `--rapido`.

O benchmark **não usa a fila global**: cria a sua `FilaRequisicoes` e inicia N `worker_loop` reais. Mede alta
contenção (1 material) e baixa contenção (50 materiais), um baseline sequencial, o modo multiprocesso e um
**controle negativo** (processamento sem `FOR UPDATE`, só em `benchmarks/sem_lock.py`) que mostra a condição
de corrida. Resultados em `benchmarks/resultados/` (`resultados.csv`, `resumo.md`, `ambiente.json`, gráficos
`grafico_*.png`; a versão `--rapido` fica em `resultados/rapido/`). A análise completa está em
[`docs/benchmark.md`](docs/benchmark.md) e os bugs/fragilidades encontrados em [`docs/achados.md`](docs/achados.md).

### Migrações com Alembic
O esquema agora é versionado com o Alembic (`alembic/`, configuração assíncrona; usa a mesma `DATABASE_URL` da aplicação).

```powershell
python -m alembic current                  # versão do banco
python -m alembic upgrade head             # aplica o que falta
```

| Migração | O que faz |
|---|---|
| `0001` | esquema inicial: cria só as tabelas que ainda não existem (não altera as existentes) |
| `0002` | quantidades de `FLOAT` para `NUMERIC(14,3)` (achado 8), **sem apagar dados** (`ALTER COLUMN ... USING ROUND(col::numeric, 3)`) |
| `0003` | colunas da fila com vários processos e do reprocessamento de erros (`reivindicada_*`, `tentativas`, `ultimo_erro`, `proxima_tentativa_em`) |
| `0004` | preenche o responsável (`usuario_id`) das saídas já existentes a partir do solicitante da requisição (RF16) |
| `0005` | `obra_id` nas movimentações, usado pelas devoluções (RF15) |
| `0006` | `ativo` e `desativado_em` em materiais e obras (exclusão lógica, achado 11) |
| `0007` | tabela `tentativas_login` (limite de tentativas de login, achado 12) |
| `0008` | tabela `categorias`, `materiais.categoria_id` e `obras.cliente`, `responsavel`, `data_inicio` (RF06 e RF10) |

**Ao subir a API, as migrações são aplicadas sozinhas** (`init_models()` roda `alembic upgrade head`; um lock do Postgres impede que vários processos migrem ao mesmo tempo).
Banco novo: basta subir a API. `AUTO_MIGRAR=0` desliga isso, para quem prefere rodar `python -m alembic upgrade head` à mão antes. Fora do PostgreSQL (SQLite) só há `create_all`.

**Banco de desenvolvimento já existente** (criado antes do Alembic): na primeira subida a migração `0002` converte as quantidades de `FLOAT` para `NUMERIC` (reescreve as tabelas e trava as linhas, sem apagar dados).
Faça um backup antes (`docker exec estoque_postgres pg_dump -U estoque_user estoque_db > backup.sql`) e, se preferir controlar o momento, suba com `AUTO_MIGRAR=0` e rode o `upgrade` com a API parada.
O histórico antigo **não tem movimentações** de antes do livro-razão: os materiais já cadastrados só terão `ENTRADA` de saldo inicial se forem recriados.

Para começar do zero, com o livro-razão completo **(apaga TODOS os dados locais — confirme antes)**:
```powershell
docker compose down -v      # remove o contêiner E o volume do Postgres (todos os dados)
docker compose up -d
uvicorn app.main:app --reload   # recria as tabelas e o gestor inicial do .env
python -m scripts.seed_demo     # (opcional) popula os dados de demonstração
```
Alternativa sem destruir o volume inteiro: `python -m scripts.seed_demo --reset` limpa **apenas o banco apontado por `DATABASE_URL`**
e pede confirmação.

### 5. Rode a demonstração do cenário de concorrência
Em outro terminal, com a API rodando (faz login com o gestor do `.env`):
```bash
python demo_concorrencia.py
```
Isso simula exatamente o cenário do enunciado: 100m de cabo em estoque,
3 obras pedindo 40m/30m/50m ao mesmo tempo (120m total). Você vai ver
no output quem foi atendido integralmente, quem ficou parcial, e que o
estoque nunca fica negativo.

## Estrutura do projeto

```
app/
├── main.py                  # entrada da aplicação, sobe os workers
├── models.py                 # Usuario, Obra, Categoria, Material, Requisicao, MovimentacaoEstoque, LogAuditoria, TentativaLogin
├── schemas.py                 # validação de entrada/saída (Pydantic)
├── core/
│   ├── database.py            # engine assíncrona + sessão do banco
│   ├── config.py              # variáveis do .env
│   ├── security.py            # bcrypt + JWT
│   ├── auth.py                # get_current_user, exigir_perfis
│   ├── erros.py               # mensagens de erro em português (422 e textos padrão), com rótulo de cada campo
│   └── fuso.py                # fuso do negócio (dia do usuário, CSV)
├── services/
│   ├── estoque_service.py     # <- lógica crítica de lock/consistência (+ saída no livro-razão)
│   ├── fila_service.py        # fila de prioridade + pool de workers
│   ├── prioridade.py          # chave de prioridade (compartilhada pela fila e pelo diagnóstico)
│   ├── diagnostico_service.py # simulação do déficit + semáforo
│   ├── auditoria_service.py   # registro de auditoria (sem segredos)
│   ├── csv_export.py          # CSV compatível com Excel pt-BR
│   ├── login_limite.py        # limite de tentativas de login
│   └── regras.py              # unidades que só aceitam inteiros (RN25)
└── api/
    ├── routes.py               # materiais, obras, pedidos e requisições
    ├── categorias_routes.py    # /categorias
    ├── busca_routes.py         # /busca (pesquisa global)
    ├── auth_routes.py          # /auth e /usuarios
    ├── estoque_routes.py       # /movimentacoes (entrada, ajuste, devolução) e /auditoria
    ├── diagnostico_routes.py   # /diagnostico (déficit e simulação)
    └── relatorios.py           # /relatorios/* (+CSV) e /dashboard/completo
frontend/                        # HTML+CSS+JS puros, servidos pela API (/, /login, /static)
├── index.html, login.html
├── css/style.css
└── js/ api.js, app.js, login.js, pages/{dashboard,busca,diagnostico,materiais,movimentacoes,obras,requisicoes,relatorios,usuarios,auditoria}.js
scripts/seed_demo.py             # dados fictícios de demonstração (idempotente, --reset)
tests/                           # pytest no Postgres (502 testes): regras, concorrência, fila, API, permissões, validação, relatórios
tests_interface/                 # roteiros de navegador (Playwright) e sondagem da API (ver docs/testes.md)
benchmarks/                      # benchmark de concorrência + controle negativo + relatório
devtools/dbutil.py               # cria/limpa os bancos descartáveis (_test, _bench)
docs/                            # arquitetura, modelo de dados, requisitos, regras, testes, achados e benchmark
demo_concorrencia.py            # script que reproduz o cenário de disputa
docker-compose.yml               # sobe o Postgres local
```

## Próximos passos sugeridos (bons temas para a monografia)

- [ ] Métricas: tempo médio de fila, throughput por worker, contenção de lock
- [ ] Testes de carga simulando N obras x M materiais concorrentes
- [ ] Trocar a fila em memória por Redis Streams/RabbitMQ e comparar
- [x] Endpoint de "diagnóstico de déficit" (o que o enunciado descreveu:
      "Cabo insuficiente, déficit de 20m, Obra C pendente")
- [x] Autenticação/autorização por perfil e obra
- [x] Alembic para migrações versionadas do schema (aplicado na partida; `AUTO_MIGRAR=0` desliga)

## Sprint 08: regras revisadas, categorias e permissões
- **Categorias de material** (`/categorias`, tela Materiais) e **dados da obra** (cliente, responsável, início): migração `0008`.
- **Regras RN24 a RN28** em `docs/regras-de-negocio.md`: nome de material único sem caixa, unidades inteiras, unidade fixa com histórico, obra única por cidade.
- **Matriz de permissões** testada rota a rota em `tests/test_matriz_permissoes.py`.

## Sprint 09: testes completos
- **497 testes automatizados** (eram 375) e **96 % de cobertura** de `app/` (`docs/testes.md`); roteiros de navegador em `tests_interface/` (72 casos) e sondagem de 139 casos de entrada inválida.
- **Bugs corrigidos:** o «dia» do usuário agora é o do fuso do negócio (achado 9, `FUSO_HORAS`), campos sem rótulo nas mensagens de validação (achado 23) e título da aba (achado 24).
- **Documentação atualizada e gerada do código:** `docs/arquitetura.md`, `docs/modelo-de-dados.md`, `docs/requisitos.md`, `docs/testes.md`.

## Sprint 10: Release Candidate
- **API documentada:** [`docs/api.md`](docs/api.md) e [`docs/openapi.json`](docs/openapi.json), **gerados do código** (`python -m scripts.gerar_docs_api`); Swagger com grupos e resumos em português.
- **Banco conferido:** `alembic upgrade head` em banco vazio produz exatamente o esquema dos modelos (0 diferenças no autogenerate do Alembic).
- **Interface revisada:** botões e «Situação» que ficavam cortados nas tabelas de Obras e do Diagnóstico, rótulo cortado no gráfico do Dashboard; a demonstração agora traz categorias e cliente/responsável/início das obras.
- **Correção:** `python -m scripts.seed_demo` quebrava no fim, no console do Windows (emoji em cp1252), depois de gravar os dados.
- **Verificação final:** 500 testes automatizados, 72 casos de navegador (34 + 31 + 7) e sondagem de 139 entradas inválidas, todos sem falha.
- **Pendências conhecidas** (tabela com o plano em `docs/achados.md`): achados 4, 5, 6, 7, 10, 13 e 17. São limitações da fila em memória e de prioridade com vários processos, mais uma fragilidade menor no `PUT /materiais`; nenhuma impede os fluxos principais.

## Sprint 11: preparação para a entrega
- **Manual do Usuário** ([`docs/manual-do-usuario.md`](docs/manual-do-usuario.md)) com 20 capturas do sistema em execução e **Manual Técnico** ([`docs/manual-tecnico.md`](docs/manual-tecnico.md)).
- **Revisão completa do código** (registrada em [`docs/achados.md`](docs/achados.md)): imports e código duplicado removidos, CORS configurável (`CORS_ORIGENS`), `.gitignore` completado; 500 testes passando.

## Sprint 12: versão final 1.0.0 (code freeze)
- **Versão 1.0.0**, marcada com a tag `v1.0.0`. Depois dela, só correções críticas.
- **Bugs corrigidos:** editar um material enquanto um pedido dele era processado devolvia ao estoque o material já entregue (achado 29); a edição não muda mais o saldo (achado 10). Pedido fora da fila agora tem teste provando a retomada automática (achado 4). Gráficos sem internet (Chart.js local) e demonstração de concorrência mais rápida no Windows (achado 30).
- **Ensaio técnico** completo a partir de um clone limpo e **plano da apresentação e dos vídeos** em [`docs/apresentacao.md`](docs/apresentacao.md).
- 502 testes automatizados. Limitações de arquitetura que ficam (fila em memória com vários processos etc.) estão justificadas em [`docs/achados.md`](docs/achados.md).
