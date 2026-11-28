# API do ElectroStock

Documento **gerado do código** por `python -m scripts.gerar_docs_api` (Sprint 10, versão 1.0.0). São **44 endpoints** REST em JSON. O contrato completo está em [`openapi.json`](openapi.json) e, com a API no ar, o Swagger interativo fica em `http://127.0.0.1:8000/docs` (ReDoc em `/redoc`).

A coluna **Perfis** vem da política de acesso testada em `tests/test_matriz_permissoes.py` (401 sem login, 403 sem permissão). O engenheiro só enxerga e opera dados da própria obra.

## Índice dos endpoints

| Método | Rota | Perfis | O que faz |
|---|---|---|---|
| `POST` | `/auth/login` | público | Entrar no sistema e obter o token |
| `GET` | `/auth/me` | todos | Dados do usuário logado |
| `GET` | `/usuarios` | gestor | Listar usuários |
| `POST` | `/usuarios` | gestor | Cadastrar usuário |
| `PATCH` | `/usuarios/{usuario_id}` | gestor | Editar ou desativar usuário |
| `POST` | `/usuarios/{usuario_id}/redefinir-senha` | gestor | Redefinir a senha de um usuário |
| `GET` | `/materiais` | todos | Listar materiais |
| `POST` | `/materiais` | gestor, almoxarife | Cadastrar material |
| `PUT` | `/materiais/{material_id}` | gestor, almoxarife | Editar material |
| `PATCH` | `/materiais/{material_id}` | gestor | Desativar ou reativar material |
| `DELETE` | `/materiais/{material_id}` | gestor | Desativar material (exclusão lógica) |
| `GET` | `/resumo` | gestor, almoxarife | Resumo do estoque (totais e críticos) |
| `GET` | `/unidades` | todos | Unidades de medida aceitas |
| `GET` | `/categorias` | todos | Listar categorias |
| `POST` | `/categorias` | gestor, almoxarife | Criar categoria |
| `PUT` | `/categorias/{categoria_id}` | gestor, almoxarife | Renomear categoria |
| `DELETE` | `/categorias/{categoria_id}` | gestor | Remover categoria |
| `GET` | `/obras` | todos | Listar obras |
| `POST` | `/obras` | gestor | Cadastrar obra |
| `PATCH` | `/obras/{obra_id}` | gestor | Desativar ou reativar obra |
| `DELETE` | `/obras/{obra_id}` | gestor | Desativar obra (exclusão lógica) |
| `PATCH` | `/obras/{obra_id}/andamento` | gestor | Atualizar o andamento da obra |
| `POST` | `/pedidos` | gestor, engenheiro | Pedir vários materiais de uma vez |
| `GET` | `/requisicoes` | todos | Listar requisições |
| `POST` | `/requisicoes` | gestor, engenheiro | Pedir um material (uma requisição) |
| `GET` | `/requisicoes/{requisicao_id}` | todos | Consultar o status de uma requisição |
| `GET` | `/movimentacoes` | gestor, almoxarife | Histórico de movimentações (livro-razão) |
| `POST` | `/movimentacoes/ajuste` | gestor, almoxarife | Registrar ajuste de estoque |
| `POST` | `/movimentacoes/devolucao` | gestor, almoxarife | Registrar devolução de uma obra |
| `POST` | `/movimentacoes/entrada` | gestor, almoxarife | Registrar entrada de material |
| `GET` | `/diagnostico/deficit` | gestor, almoxarife | Diagnóstico do déficit atual |
| `POST` | `/diagnostico/simular` | gestor, almoxarife | Simular «e se…?» com outro estoque |
| `GET` | `/dashboard/completo` | todos | Dashboard completo (indicadores e gráficos) |
| `GET` | `/dashboard/resumo` | todos | Indicadores simples do dashboard |
| `GET` | `/relatorios/consumo` | todos | Relatório de consumo por material |
| `GET` | `/relatorios/desempenho` | gestor, almoxarife | Desempenho do processamento |
| `GET` | `/relatorios/estoque-critico` | todos | Materiais em estoque crítico |
| `GET` | `/relatorios/movimentacoes` | gestor, almoxarife | Relatório de movimentações |
| `GET` | `/relatorios/requisicoes-por-periodo` | todos | Requisições por período |
| `GET` | `/relatorios/taxa-atendimento` | todos | Taxa de atendimento dos pedidos |
| `GET` | `/busca` | todos | Busca global |
| `GET` | `/auditoria` | gestor | Consultar a auditoria |
| `GET` | `/auditoria/acoes` | gestor | Ações já registradas na auditoria |
| `GET` | `/health` | público | Verificar se a API está no ar |

## Autenticação e uso

Todas as rotas, exceto `POST /auth/login` e `GET /health`, exigem o cabeçalho `Authorization: Bearer <token>`.

1. `POST /auth/login` recebe **formulário** (`application/x-www-form-urlencoded`) com `username` (o e-mail) e `password`, e devolve o token.
   O token vale `ACCESS_TOKEN_EXPIRE_MINUTES` (padrão 480 min).
2. Sem token, ou com token inválido ou vencido: **401**. Perfil sem permissão para a rota: **403**.
3. Após `LOGIN_MAX_TENTATIVAS` falhas seguidas para o mesmo e-mail (ou `LOGIN_MAX_TENTATIVAS_IP` por IP), o login é bloqueado por `LOGIN_BLOQUEIO_MIN` minutos (**429**).
4. No Swagger (`/docs`), o botão **Authorize** faz o mesmo login (usuário = e-mail).

Códigos de resposta usados em todo o sistema:

| Código | Quando |
|---|---|
| 200 | consulta ou alteração feita |
| 201 | registro criado e já gravado (cadastros, movimentações) |
| 202 | pedido **aceito** e colocado na fila: o resultado (aprovada, parcial, negada) sai depois, consultando o status |
| 204 | feito, sem corpo (desativações, remoções, troca de senha) |
| 401 | sem login ou sessão vencida |
| 403 | perfil sem permissão, ou engenheiro tentando dados de outra obra |
| 404 | registro inexistente |
| 409 | conflito com uma regra de negócio (nome repetido, estoque insuficiente em ajuste, obra finalizada, etc.) |
| 422 | dados inválidos: a mensagem vem em português e indica o campo |
| 429 | login bloqueado por excesso de tentativas |

Erros têm sempre o formato `{"detail": "mensagem"}`. No 422, `detail` é uma lista com `loc` (onde), `campo` (rótulo em português) e `msg`.
Quantidades são decimais com até 3 casas (`NUMERIC(14,3)` no banco); podem ser enviadas como número ou como texto (`"40"`).

## Exemplos

Todos foram executados de verdade contra a API (banco de demonstração, `http://127.0.0.1:8000`). Trechos longos foram cortados com `…`.

### 1. Login (curl)

```bash
curl -s -X POST http://127.0.0.1:8000/auth/login -d "username=gestor@demo.local&password=demo12345"
```
```json
{"access_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9…","token_type":"bearer"}
```

### 2. Login e consulta (PowerShell)

```powershell
$r = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/auth/login -Body @{ username="gestor@demo.local"; password="demo12345" }
$h = @{ Authorization = "Bearer $($r.access_token)" }
Invoke-RestMethod -Uri http://127.0.0.1:8000/auth/me -Headers $h
```
```json
{"id":1,"nome":"Gestora Demo","email":"gestor@demo.local","perfil":"gestor","ativo":true,"obra_id":null,"criado_em":"2026-11-20T18:57:31.075638"}
```

### 3. Entrada de material (almoxarife)

```bash
curl -s -X POST http://127.0.0.1:8000/movimentacoes/entrada -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"material_id":6,"quantidade":"50","observacao":"Compra NF 1234"}'
```
```json
{"id":6,"nome":"Cabo 16 mm²","unidade":"m","quantidade_estoque":278.0,"estoque_critico":100.0,"ativo":true,"desativado_em":null,"categoria_id":null,"categoria_nome":null}
```

### 4. Pedido de material (engenheiro) e consulta do resultado

O pedido é aceito com **202** e fica `pendente`; um worker o processa em milissegundos, com lock no banco.

```bash
curl -s -X POST http://127.0.0.1:8000/pedidos -H "Authorization: Bearer $TOKEN_ENG" -H "Content-Type: application/json" \
  -d '{"obra_id":1,"itens":[{"material_id":6,"quantidade_solicitada":"40"}]}'
```
```json
[{"id":"e7b8fa21-f846-464b-9035-9eb3df55dfbe","obra_id":1,"material_id":6,"quantidade_solicitada":40.0,"quantidade_atendida":0.0,"status":"pendente","processado_em":null,"worker_id":null,"solicitante_id":3,"tentativas":0,"ultimo_erro":null,…}]
```
```bash
curl -s http://127.0.0.1:8000/requisicoes/e7b8fa21-f846-464b-9035-9eb3df55dfbe -H "Authorization: Bearer $TOKEN_ENG"
```
```json
{"id":"e7b8fa21-f846-464b-9035-9eb3df55dfbe","obra_id":1,"material_id":6,"quantidade_solicitada":40.0,"quantidade_atendida":40.0,"status":"aprovada","processado_em":"2026-11-20T18:58:54.071277","worker_id":"worker-1",…}
```
`status` final: `aprovada` (atendida por inteiro), `parcial` (atendida em parte) ou `negada` (sem estoque). O estoque nunca fica negativo.

### 5. Histórico de movimentações com paginação

```bash
curl -s "http://127.0.0.1:8000/movimentacoes?material_id=6&limit=2" -H "Authorization: Bearer $TOKEN_ALMOX"
```
```json
{"total":12,"pagina":1,"tamanho":20,"itens":[{"id":316,"material_nome":"Cabo 16 mm²","tipo":"saida","quantidade":40.0,"saldo_apos":238.0,"usuario_nome":"Engenharia Recife (demo)","criado_em":"2026-11-20T18:58:54.071672",…},{"id":315,"tipo":"entrada","quantidade":50.0,"saldo_apos":278.0,"observacao":"Compra NF 1234",…}]}
```

### 6. Relatório em CSV (compatível com Excel pt-BR: `;` e vírgula decimal)

```bash
curl -s "http://127.0.0.1:8000/relatorios/estoque-critico?formato=csv" -H "Authorization: Bearer $TOKEN" -o estoque-critico.csv
```
```
Material;Categoria;Unidade;Estoque atual;Estoque crítico;Falta para o crítico;% do crítico;Situação
Cabo 10 mm²;Sem categoria;m;0;20;20;0,0;Zerado
```

### 7. Erros

```text
GET  /materiais                       (sem token)            → 401 {"detail":"É preciso entrar no sistema para acessar este recurso."}
POST /movimentacoes/entrada           (token de engenheiro)  → 403 {"detail":"Seu perfil não tem permissão para esta operação"}
POST /auth/login                      (senha errada)         → 401 {"detail":"E-mail ou senha incorretos"}
POST /movimentacoes/entrada  {"material_id":1,"quantidade":-5}
                                                             → 422 {"detail":[{"loc":["body","quantidade"],"campo":"Quantidade","msg":"deve ser maior que 0","type":"greater_than"}]}
```

## Referência detalhada

### Grupo autenticação

_Login com e-mail e senha (JWT) e dados do usuário logado._

#### `POST /auth/login`

**Entrar no sistema e obter o token.** Perfis: público (sem login).

Login por formulário (campo `username` = e-mail), compatível com o botão Authorize do Swagger.

Corpo (formulário `application/x-www-form-urlencoded`):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `grant_type` | texto | não |  |
| `username` | texto | sim |  |
| `password` | texto | sim |  |
| `scope` | texto | não |  |
| `client_id` | texto | não |  |
| `client_secret` | texto | não |  |

Respostas:

- **200**: objeto `TokenOut`
- **422**: dados inválidos (mensagem em português, com o campo).

#### `GET /auth/me`

**Dados do usuário logado.** Perfis: todos os perfis.

Respostas:

- **200**: objeto `UsuarioOut`
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo usuários

_Cadastro e manutenção de usuários. Só o gestor._

#### `GET /usuarios`

**Listar usuários.** Perfis: gestor.

Respostas:

- **200**: lista de objeto `UsuarioOut`
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `POST /usuarios`

**Cadastrar usuário.** Perfis: gestor.

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `nome` | texto | sim | mín. 1 caracteres; máx. 120 caracteres |
| `email` | texto | sim | máx. 254 caracteres |
| `senha` | texto | sim | mín. 8 caracteres |
| `perfil` | uma de: `gestor`, `almoxarife`, `engenheiro` | sim |  |
| `obra_id` | inteiro | não |  |

Respostas:

- **201**: objeto `UsuarioOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `PATCH /usuarios/{usuario_id}`

**Editar ou desativar usuário.** Perfis: gestor.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `usuario_id` | caminho | inteiro | sim |  |

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `nome` | texto | não | mín. 1 caracteres; máx. 120 caracteres |
| `perfil` | uma de: `gestor`, `almoxarife`, `engenheiro` | não |  |
| `ativo` | verdadeiro/falso | não |  |
| `obra_id` | inteiro | não |  |

Respostas:

- **200**: objeto `UsuarioOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `POST /usuarios/{usuario_id}/redefinir-senha`

**Redefinir a senha de um usuário.** Perfis: gestor.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `usuario_id` | caminho | inteiro | sim |  |

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `nova_senha` | texto | sim | mín. 8 caracteres |

Respostas:

- **204**: Successful Response
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo materiais

_Cadastro de materiais, unidades e resumo do estoque._

#### `GET /materiais`

**Listar materiais.** Perfis: todos os perfis.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `busca` | consulta | texto | não | texto no nome do material |
| `somente_criticos` | consulta | verdadeiro/falso | não |  |
| `categoria_id` | consulta | inteiro | não | só os materiais desta categoria (0 = sem categoria) |
| `incluir_inativos` | consulta | verdadeiro/falso | não | só o gestor: inclui os desativados |

Respostas:

- **200**: lista de objeto `MaterialOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `POST /materiais`

**Cadastrar material.** Perfis: gestor, almoxarife.

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `nome` | texto | sim | mín. 1 caracteres; máx. 120 caracteres |
| `unidade` | uma de: `m`, `un`, `cx`, `rolo`, `barra`, `pç`, `par`, `kg`, `L` | não |  |
| `quantidade_estoque` | número ou texto | sim | mín. 0.0 |
| `estoque_critico` | número ou texto | não | mín. 0.0 |
| `categoria_id` | inteiro | não |  |

Respostas:

- **200**: objeto `MaterialOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `PUT /materiais/{material_id}`

**Editar material.** Perfis: gestor, almoxarife.

Edita nome, unidade, categoria e estoque crítico. O estoque NÃO muda por aqui (achados 10 e 29): use
/movimentacoes/entrada ou /movimentacoes/ajuste, que exigem o motivo. `quantidade_estoque` é opcional e, se
vier, precisa ser igual ao saldo atual (senão 409). Trava a linha (FOR UPDATE) como os workers.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `material_id` | caminho | inteiro | sim |  |

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `nome` | texto | sim | mín. 1 caracteres; máx. 120 caracteres |
| `unidade` | uma de: `m`, `un`, `cx`, `rolo`, `barra`, `pç`, `par`, `kg`, `L` | não |  |
| `quantidade_estoque` | número ou texto | não | mín. 0.0 |
| `estoque_critico` | número ou texto | não | mín. 0.0 |
| `categoria_id` | inteiro | não |  |

Respostas:

- **200**: objeto `MaterialOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `PATCH /materiais/{material_id}`

**Desativar ou reativar material.** Perfis: gestor.

Reativa (`{"ativo": true}`) um material desativado, em vez de recriá-lo. `{"ativo": false}` equivale ao DELETE.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `material_id` | caminho | inteiro | sim |  |

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `ativo` | verdadeiro/falso | sim |  |

Respostas:

- **200**: objeto `MaterialOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `DELETE /materiais/{material_id}`

**Desativar material (exclusão lógica).** Perfis: gestor.

Desativa o material (exclusão lógica): some das listagens e não aceita pedidos nem entradas; o histórico permanece.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `material_id` | caminho | inteiro | sim |  |

Respostas:

- **204**: Successful Response
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /resumo`

**Resumo do estoque (totais e críticos).** Perfis: gestor, almoxarife.

Respostas:

- **200**: objeto `ResumoOut`
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /unidades`

**Unidades de medida aceitas.** Perfis: todos os perfis.

Respostas:

- **200**: Successful Response
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo categorias

_Categorias de material (RF06)._

#### `GET /categorias`

**Listar categorias.** Perfis: todos os perfis.

Categorias com a quantidade de materiais ativos em cada uma.

Respostas:

- **200**: lista de objeto `CategoriaOut`
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `POST /categorias`

**Criar categoria.** Perfis: gestor, almoxarife.

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `nome` | texto | sim | mín. 1 caracteres; máx. 80 caracteres |

Respostas:

- **201**: objeto `CategoriaOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `PUT /categorias/{categoria_id}`

**Renomear categoria.** Perfis: gestor, almoxarife.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `categoria_id` | caminho | inteiro | sim |  |

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `nome` | texto | sim | mín. 1 caracteres; máx. 80 caracteres |

Respostas:

- **200**: objeto `CategoriaOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `DELETE /categorias/{categoria_id}`

**Remover categoria.** Perfis: gestor.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `categoria_id` | caminho | inteiro | sim |  |

Respostas:

- **204**: Successful Response
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo obras

_Cadastro de obras, andamento e situação (ativa ou desativada)._

#### `GET /obras`

**Listar obras.** Perfis: todos os perfis.

Gestor/almoxarife veem todas as ativas; engenheiro vê apenas a própria obra.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `busca` | consulta | texto | não | texto no nome ou na cidade |
| `status` | consulta | uma de: `em_andamento`, `finalizada` | não |  |
| `incluir_inativos` | consulta | verdadeiro/falso | não | só o gestor: inclui as desativadas |

Respostas:

- **200**: lista de objeto `ObraOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `POST /obras`

**Cadastrar obra.** Perfis: gestor.

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `nome` | texto | sim | mín. 1 caracteres; máx. 120 caracteres |
| `cidade` | texto | sim | mín. 1 caracteres; máx. 80 caracteres |
| `prazo_entrega` | data e hora | não |  |
| `parada_por_falta_material` | verdadeiro/falso | não |  |
| `nivel_prioridade` | inteiro | não | mín. 1.0; máx. 5.0 |
| `cliente` | texto | não | máx. 120 caracteres |
| `responsavel` | texto | não | máx. 120 caracteres |
| `data_inicio` | data e hora | não |  |

Respostas:

- **200**: objeto `ObraOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `PATCH /obras/{obra_id}`

**Desativar ou reativar obra.** Perfis: gestor.

Reativa (`{"ativo": true}`) uma obra desativada, em vez de recriá-la.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `obra_id` | caminho | inteiro | sim |  |

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `ativo` | verdadeiro/falso | sim |  |

Respostas:

- **200**: objeto `ObraOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `DELETE /obras/{obra_id}`

**Desativar obra (exclusão lógica).** Perfis: gestor.

Desativa a obra (exclusão lógica): some das listagens e não aceita novos pedidos; o histórico permanece.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `obra_id` | caminho | inteiro | sim |  |

Respostas:

- **204**: Successful Response
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `PATCH /obras/{obra_id}/andamento`

**Atualizar o andamento da obra.** Perfis: gestor.

Atualiza progresso (0-100) e descrição. progresso=100 ou finalizada=true encerra a obra;
diminuir o progresso de uma obra finalizada a reabre.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `obra_id` | caminho | inteiro | sim |  |

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `progresso` | inteiro | sim | mín. 0.0; máx. 100.0 |
| `descricao_andamento` | texto | não | máx. 1000 caracteres |
| `finalizada` | verdadeiro/falso | não |  |

Respostas:

- **200**: objeto `ObraOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo pedidos

_Requisições de material, processadas pela fila de prioridade com lock no banco._

#### `POST /pedidos`

**Pedir vários materiais de uma vez.** Perfis: gestor, engenheiro.

Uma requisição com vários materiais: gera 1 Requisicao por item, todas com o mesmo pedido_id.

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `obra_id` | inteiro | sim |  |
| `itens` | lista de objeto `ItemPedido` | sim | máx. 50 itens; mín. 1 itens |

Respostas:

- **202**: lista de objeto `RequisicaoOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /requisicoes`

**Listar requisições.** Perfis: todos os perfis.

Gestor/almoxarife veem todas; engenheiro vê apenas as da sua obra. Aceita filtros e busca.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `status` | consulta | uma de: `pendente`, `em_processamento`, `aprovada`, `parcial`, `negada`, `erro` | não |  |
| `obra_id` | consulta | inteiro | não |  |
| `material_id` | consulta | inteiro | não |  |
| `busca` | consulta | texto | não | texto no nome da obra, do material ou no worker |
| `de` | consulta | data | não |  |
| `ate` | consulta | data | não |  |
| `limite` | consulta | inteiro | não |  |

Respostas:

- **200**: lista de objeto `RequisicaoOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `POST /requisicoes`

**Pedir um material (uma requisição).** Perfis: gestor, engenheiro.

Cria a requisição com status PENDENTE e a coloca na fila.
A resposta 202 (Accepted) reflete que o processamento é assíncrono:
o cliente deve consultar GET /requisicoes/{id} para saber o resultado.

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `obra_id` | inteiro | sim |  |
| `material_id` | inteiro | sim |  |
| `quantidade_solicitada` | número ou texto | sim | maior que 0.0 |

Respostas:

- **202**: objeto `RequisicaoOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /requisicoes/{requisicao_id}`

**Consultar o status de uma requisição.** Perfis: todos os perfis.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `requisicao_id` | caminho | texto | sim |  |

Respostas:

- **200**: objeto `RequisicaoOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo estoque

_Livro-razão: entradas, ajustes, devoluções e histórico de movimentações._

#### `GET /movimentacoes`

**Histórico de movimentações (livro-razão).** Perfis: gestor, almoxarife.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `material_id` | consulta | inteiro | não |  |
| `tipo` | consulta | uma de: `entrada`, `saida`, `ajuste`, `devolucao` | não |  |
| `de` | consulta | data | não |  |
| `ate` | consulta | data | não |  |
| `busca` | consulta | texto | não | texto no nome do material ou na observação |
| `pagina` | consulta | inteiro | não |  |
| `tamanho` | consulta | inteiro | não |  |
| `formato` | consulta | um de: `json`, `csv` | não |  |

Respostas:

- **200**: objeto `MovimentacoesPagina`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `POST /movimentacoes/ajuste`

**Registrar ajuste de estoque.** Perfis: gestor, almoxarife.

Ajuste de inventário (quantidade com sinal). Nunca deixa o estoque negativo.

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `material_id` | inteiro | sim |  |
| `quantidade` | número ou texto | sim |  |
| `observacao` | texto | sim | mín. 3 caracteres; máx. 500 caracteres |

Respostas:

- **201**: objeto `MaterialOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `POST /movimentacoes/devolucao`

**Registrar devolução de uma obra.** Perfis: gestor, almoxarife.

Devolução de material por uma obra (RF15/RN10): AUMENTA o saldo. Não pode devolver mais do que foi atendido
para a obra e o material, descontadas as devoluções já feitas. Tudo na mesma transação, com o lock do material
(as devoluções do mesmo material se serializam, então o limite não é furado por duas ao mesmo tempo).

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `material_id` | inteiro | sim |  |
| `quantidade` | número ou texto | sim | maior que 0.0 |
| `observacao` | texto | sim | mín. 3 caracteres; máx. 500 caracteres |
| `obra_id` | inteiro | não |  |
| `requisicao_id` | texto | não | máx. 36 caracteres |

Respostas:

- **201**: objeto `MaterialOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `POST /movimentacoes/entrada`

**Registrar entrada de material.** Perfis: gestor, almoxarife.

Recebimento/compra: soma ao estoque e registra a movimentação (mesma transação).

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `material_id` | inteiro | sim |  |
| `quantidade` | número ou texto | sim | maior que 0.0 |
| `observacao` | texto | não | máx. 500 caracteres |

Respostas:

- **201**: objeto `MaterialOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo diagnóstico

_Simulação do déficit de estoque frente aos pedidos abertos._

#### `GET /diagnostico/deficit`

**Diagnóstico do déficit atual.** Perfis: gestor, almoxarife.

Simula a distribuição do estoque atual entre a demanda aberta (pendente + em processamento),
na mesma ordem de prioridade da fila. Não grava nada.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `material_id` | consulta | inteiro | não |  |

Respostas:

- **200**: objeto `DiagnosticoOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `POST /diagnostico/simular`

**Simular «e se…?» com outro estoque.** Perfis: gestor, almoxarife.

"E se a obra X pedir N?": junta requisições hipotéticas à demanda aberta e simula. Não grava nada.

Corpo (JSON):

| Campo | Tipo | Obrigatório | Observações |
|---|---|:-:|---|
| `requisicoes` | lista de objeto `ItemHipotetico` | sim | máx. 50 itens; mín. 1 itens |
| `material_id` | inteiro | não |  |

Respostas:

- **200**: objeto `DiagnosticoOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo relatórios

_Relatórios gerenciais (JSON ou CSV) e indicadores do dashboard._

#### `GET /dashboard/completo`

**Dashboard completo (indicadores e gráficos).** Perfis: todos os perfis.

Tudo o que a tela inicial precisa em uma chamada. Engenheiro: só a própria obra.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `periodo` | consulta | um de: `7`, `30`, `todos` | não |  |

Respostas:

- **200**: Successful Response
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /dashboard/resumo`

**Indicadores simples do dashboard.** Perfis: todos os perfis.

Números do painel inicial. Para engenheiro, obras e requisições são só as da sua obra.

Respostas:

- **200**: objeto `DashboardOut`
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /relatorios/consumo`

**Relatório de consumo por material.** Perfis: todos os perfis.

Consumo (quantidade atendida menos as devoluções) por obra e material no período. Padrão: pedidos aprovados ou parciais.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `agrupar` | consulta | um de: `obra_material`, `material`, `obra` | não |  |
| `de` | consulta | data | não |  |
| `ate` | consulta | data | não |  |
| `obra_id` | consulta | inteiro | não |  |
| `material_id` | consulta | inteiro | não |  |
| `status` | consulta | uma de: `pendente`, `em_processamento`, `aprovada`, `parcial`, `negada`, `erro` | não |  |
| `categoria_id` | consulta | inteiro | não | só materiais desta categoria (0 = sem categoria) |
| `ordenar` | consulta | texto | não |  |
| `direcao` | consulta | um de: `asc`, `desc` | não |  |
| `pagina` | consulta | inteiro | não |  |
| `tamanho` | consulta | inteiro | não |  |
| `formato` | consulta | um de: `json`, `csv` | não |  |

Respostas:

- **200**: objeto `TabelaOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /relatorios/desempenho`

**Desempenho do processamento.** Perfis: gestor, almoxarife.

Espera na fila (processado_em - criado_em) e requisições processadas por worker.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `de` | consulta | data | não |  |
| `ate` | consulta | data | não |  |
| `ordenar` | consulta | texto | não |  |
| `direcao` | consulta | um de: `asc`, `desc` | não |  |
| `pagina` | consulta | inteiro | não |  |
| `tamanho` | consulta | inteiro | não |  |
| `formato` | consulta | um de: `json`, `csv` | não |  |

Respostas:

- **200**: objeto `TabelaOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /relatorios/estoque-critico`

**Materiais em estoque crítico.** Perfis: todos os perfis.

Materiais no nível crítico ou abaixo, com quanto falta para atingir o crítico.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `busca` | consulta | texto | não |  |
| `categoria_id` | consulta | inteiro | não | só esta categoria (0 = sem categoria) |
| `ordenar` | consulta | texto | não |  |
| `direcao` | consulta | um de: `asc`, `desc` | não |  |
| `pagina` | consulta | inteiro | não |  |
| `tamanho` | consulta | inteiro | não |  |
| `formato` | consulta | um de: `json`, `csv` | não |  |

Respostas:

- **200**: objeto `TabelaOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /relatorios/movimentacoes`

**Relatório de movimentações.** Perfis: gestor, almoxarife.

Livro-razão consolidado por material no período: entradas, saídas, devoluções e ajustes (RF20).

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `de` | consulta | data | não |  |
| `ate` | consulta | data | não |  |
| `material_id` | consulta | inteiro | não |  |
| `busca` | consulta | texto | não |  |
| `ordenar` | consulta | texto | não |  |
| `direcao` | consulta | um de: `asc`, `desc` | não |  |
| `pagina` | consulta | inteiro | não |  |
| `tamanho` | consulta | inteiro | não |  |
| `formato` | consulta | um de: `json`, `csv` | não |  |

Respostas:

- **200**: objeto `TabelaOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /relatorios/requisicoes-por-periodo`

**Requisições por período.** Perfis: todos os perfis.

Série temporal de requisições por status (por dia ou por semana).

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `agrupar` | consulta | um de: `dia`, `semana` | não |  |
| `de` | consulta | data | não |  |
| `ate` | consulta | data | não |  |
| `obra_id` | consulta | inteiro | não |  |
| `material_id` | consulta | inteiro | não |  |
| `direcao` | consulta | um de: `asc`, `desc` | não |  |
| `pagina` | consulta | inteiro | não |  |
| `tamanho` | consulta | inteiro | não |  |
| `formato` | consulta | um de: `json`, `csv` | não |  |

Respostas:

- **200**: objeto `TabelaOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /relatorios/taxa-atendimento`

**Taxa de atendimento dos pedidos.** Perfis: todos os perfis.

% de pedidos aprovados/parciais/negados e déficit acumulado por material (só pedidos já resolvidos).

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `de` | consulta | data | não |  |
| `ate` | consulta | data | não |  |
| `obra_id` | consulta | inteiro | não |  |
| `material_id` | consulta | inteiro | não |  |
| `ordenar` | consulta | texto | não |  |
| `direcao` | consulta | um de: `asc`, `desc` | não |  |
| `pagina` | consulta | inteiro | não |  |
| `tamanho` | consulta | inteiro | não |  |
| `formato` | consulta | um de: `json`, `csv` | não |  |

Respostas:

- **200**: objeto `TabelaOut`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo busca

_Pesquisa global, restrita ao que o perfil pode ver._

#### `GET /busca`

**Busca global.** Perfis: todos os perfis.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `q` | consulta | texto | sim | texto a procurar (mínimo de 2 caracteres) |
| `limite` | consulta | inteiro | não | máximo de resultados por grupo |

Respostas:

- **200**: Successful Response
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo auditoria

_Registro de quem fez o quê. Só o gestor._

#### `GET /auditoria`

**Consultar a auditoria.** Perfis: gestor.

Parâmetros:

| Nome | Em | Tipo | Obrigatório | Observações |
|---|---|---|:-:|---|
| `usuario_id` | consulta | inteiro | não |  |
| `acao` | consulta | texto | não |  |
| `entidade` | consulta | texto | não |  |
| `entidade_id` | consulta | texto | não | histórico de um registro específico |
| `de` | consulta | data | não |  |
| `ate` | consulta | data | não |  |
| `pagina` | consulta | inteiro | não |  |
| `tamanho` | consulta | inteiro | não |  |
| `formato` | consulta | um de: `json`, `csv` | não |  |

Respostas:

- **200**: objeto `AuditoriaPagina`
- **422**: dados inválidos (mensagem em português, com o campo).
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

#### `GET /auditoria/acoes`

**Ações já registradas na auditoria.** Perfis: gestor.

Ações já registradas (para o filtro da tela).

Respostas:

- **200**: lista de texto
- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).

### Grupo sistema

_Verificação de saúde da API._

#### `GET /health`

**Verificar se a API está no ar.** Perfis: público (sem login).

Respostas:

- **200**: Successful Response
