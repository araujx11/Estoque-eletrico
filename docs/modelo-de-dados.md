# Modelo de dados do ElectroStock

Atualizado na Sprint 09. O diagrama, o texto Mermaid e as tabelas de colunas são **gerados a partir de `app/models.py`**, então refletem
o banco atual (migração `0008`). Em relação à Sprint 02, entraram: `categorias`, `materiais.categoria_id`, `obras.cliente/responsavel/data_inicio`,
`materiais.ativo/desativado_em` e `obras.ativo/desativado_em` (exclusão lógica), `movimentacoes_estoque.obra_id` (devoluções), as colunas da fila
em `requisicoes` e a tabela `tentativas_login`. As quantidades passaram de `FLOAT` para `NUMERIC(14,3)`.

![Modelo de dados](img/modelo-de-dados.png)

## Diagrama (Mermaid)

```mermaid
erDiagram
    CATEGORIAS ||--o{ MATERIAIS : "categoria_id"
    OBRAS ||--o{ USUARIOS : "obra_id"
    USUARIOS ||--o{ AUDITORIA : "usuario_id"
    OBRAS ||--o{ REQUISICOES : "obra_id"
    MATERIAIS ||--o{ REQUISICOES : "material_id"
    USUARIOS ||--o{ REQUISICOES : "solicitante_id"
    USUARIOS ||--o{ MOVIMENTACOES_ESTOQUE : "usuario_id"
    REQUISICOES ||--o{ MOVIMENTACOES_ESTOQUE : "requisicao_id"
    OBRAS ||--o{ MOVIMENTACOES_ESTOQUE : "obra_id"
    MATERIAIS ||--o{ MOVIMENTACOES_ESTOQUE : "material_id"
    CATEGORIAS {
        INTEGER id PK
        VARCHAR nome
        DATETIME criado_em
    }
    OBRAS {
        INTEGER id PK
        VARCHAR nome
        VARCHAR cidade
        DATETIME prazo_entrega
        BOOLEAN parada_por_falta_material
        INTEGER nivel_prioridade
        VARCHAR status
        INTEGER progresso
        TEXT descricao_andamento
        DATETIME finalizada_em
        BOOLEAN ativo
        DATETIME desativado_em
        VARCHAR cliente
        VARCHAR responsavel
        DATETIME data_inicio
    }
    TENTATIVAS_LOGIN {
        INTEGER id PK
        VARCHAR email
        VARCHAR ip
        DATETIME criado_em
    }
    MATERIAIS {
        INTEGER id PK
        VARCHAR nome
        VARCHAR unidade
        NUMERIC quantidade_estoque
        NUMERIC estoque_critico
        BOOLEAN ativo
        DATETIME desativado_em
        INTEGER categoria_id FK
    }
    USUARIOS {
        INTEGER id PK
        VARCHAR nome
        VARCHAR email
        VARCHAR senha_hash
        VARCHAR perfil
        BOOLEAN ativo
        INTEGER obra_id FK
        DATETIME criado_em
    }
    AUDITORIA {
        INTEGER id PK
        INTEGER usuario_id FK
        VARCHAR acao
        VARCHAR entidade
        VARCHAR entidade_id
        JSON detalhes
        DATETIME criado_em
    }
    REQUISICOES {
        VARCHAR id PK
        INTEGER obra_id FK
        INTEGER material_id FK
        VARCHAR pedido_id
        INTEGER solicitante_id FK
        NUMERIC quantidade_solicitada
        NUMERIC quantidade_atendida
        VARCHAR status
        DATETIME criado_em
        DATETIME processado_em
        VARCHAR worker_id
        VARCHAR reivindicada_por
        DATETIME reivindicada_em
        INTEGER tentativas
        TEXT ultimo_erro
        DATETIME proxima_tentativa_em
    }
    MOVIMENTACOES_ESTOQUE {
        INTEGER id PK
        INTEGER material_id FK
        VARCHAR tipo
        NUMERIC quantidade
        NUMERIC saldo_apos
        VARCHAR requisicao_id FK
        INTEGER usuario_id FK
        INTEGER obra_id FK
        TEXT observacao
        DATETIME criado_em
    }
```

## Relacionamentos

| Relação | Cardinalidade | Observação |
|---|---|---|
| `obras` → `usuarios` | 1:N (opcional) | só o engenheiro tem obra |
| `obras` → `requisicoes` | 1:N | toda requisição pertence a uma obra |
| `materiais` → `requisicoes` | 1:N | uma requisição pede um material; um pedido com vários materiais vira várias requisições com o mesmo `pedido_id` |
| `usuarios` → `requisicoes` | 1:N (opcional) | solicitante |
| `categorias` → `materiais` | 1:N (opcional) | o material pode ficar sem categoria |
| `materiais` → `movimentacoes_estoque` | 1:N | livro-razão: entrada, saída, ajuste e devolução |
| `requisicoes` → `movimentacoes_estoque` | 1:N (opcional) | a saída aponta para o pedido que a originou |
| `usuarios` → `movimentacoes_estoque` | 1:N (opcional) | responsável pela movimentação |
| `obras` → `movimentacoes_estoque` | 1:N (opcional) | obra de origem das devoluções |
| `usuarios` → `auditoria` | 1:N (opcional) | nulo em falhas de login de e-mail desconhecido |

## Regras de integridade

- **Livro-razão:** saldo inicial + entradas + ajustes + devoluções − saídas = estoque atual (`saldo_apos` em cada linha; conferido em consulta SQL nas Sprints 06 a 08).
- `materiais.nome` é único no banco; a regra **RN24** compara sem diferenciar maiúsculas/minúsculas na API. `categorias.nome` é único em `lower(nome)` no próprio banco.
- Quantidades em `NUMERIC(14,3)`: até 3 casas e 11 dígitos inteiros; valores além disso são recusados, nunca arredondados.
- Exclusão lógica: material e obra desativados continuam no banco com todo o histórico.
- Horários em UTC sem fuso; o fuso do negócio (`FUSO_HORAS`, padrão −3) é aplicado nos filtros de data, nos relatórios por dia e nos CSVs.

## Migrações (Alembic)

| Migração | O que faz |
|---|---|
| `0001` | esquema inicial |
| `0002` | quantidades de `FLOAT` para `NUMERIC(14,3)` |
| `0003` | colunas da fila com vários processos e do reprocessamento de erros |
| `0004` | preenche o responsável das saídas antigas |
| `0005` | `obra_id` nas movimentações (devoluções) |
| `0006` | `ativo` e `desativado_em` em materiais e obras |
| `0007` | tabela `tentativas_login` |
| `0008` | tabela `categorias`, `materiais.categoria_id` e `obras.cliente/responsavel/data_inicio` |

## Tabelas e colunas

### `categorias`

| Coluna | Tipo | Restrições |
|---|---|---|
| `id` | integer | PK |
| `nome` | varchar(80) | NOT NULL |
| `criado_em` | datetime | NOT NULL |

### `obras`

| Coluna | Tipo | Restrições |
|---|---|---|
| `id` | integer | PK |
| `nome` | varchar(120) | NOT NULL |
| `cidade` | varchar(80) | NOT NULL |
| `prazo_entrega` | datetime |  |
| `parada_por_falta_material` | boolean | NOT NULL |
| `nivel_prioridade` | integer | NOT NULL |
| `status` | varchar(20) | NOT NULL |
| `progresso` | integer | NOT NULL |
| `descricao_andamento` | text |  |
| `finalizada_em` | datetime |  |
| `ativo` | boolean | NOT NULL |
| `desativado_em` | datetime |  |
| `cliente` | varchar(120) |  |
| `responsavel` | varchar(120) |  |
| `data_inicio` | datetime |  |

### `tentativas_login`

| Coluna | Tipo | Restrições |
|---|---|---|
| `id` | integer | PK |
| `email` | varchar(254) | NOT NULL |
| `ip` | varchar(45) | NOT NULL |
| `criado_em` | datetime | NOT NULL |

### `materiais`

| Coluna | Tipo | Restrições |
|---|---|---|
| `id` | integer | PK |
| `nome` | varchar(120) | NOT NULL, UNIQUE |
| `unidade` | varchar(10) | NOT NULL |
| `quantidade_estoque` | numeric(14, 3) | NOT NULL |
| `estoque_critico` | numeric(14, 3) | NOT NULL |
| `ativo` | boolean | NOT NULL |
| `desativado_em` | datetime |  |
| `categoria_id` | integer | FK → categorias.id |

### `usuarios`

| Coluna | Tipo | Restrições |
|---|---|---|
| `id` | integer | PK |
| `nome` | varchar(120) | NOT NULL |
| `email` | varchar(254) | NOT NULL, UNIQUE |
| `senha_hash` | varchar(128) | NOT NULL |
| `perfil` | varchar(20) | NOT NULL |
| `ativo` | boolean | NOT NULL |
| `obra_id` | integer | FK → obras.id |
| `criado_em` | datetime | NOT NULL |

### `auditoria`

| Coluna | Tipo | Restrições |
|---|---|---|
| `id` | integer | PK |
| `usuario_id` | integer | FK → usuarios.id |
| `acao` | varchar(50) | NOT NULL |
| `entidade` | varchar(50) |  |
| `entidade_id` | varchar(40) |  |
| `detalhes` | json |  |
| `criado_em` | datetime | NOT NULL |

### `requisicoes`

| Coluna | Tipo | Restrições |
|---|---|---|
| `id` | varchar(36) | PK |
| `obra_id` | integer | FK → obras.id, NOT NULL |
| `material_id` | integer | FK → materiais.id, NOT NULL |
| `pedido_id` | varchar(36) |  |
| `solicitante_id` | integer | FK → usuarios.id |
| `quantidade_solicitada` | numeric(14, 3) | NOT NULL |
| `quantidade_atendida` | numeric(14, 3) | NOT NULL |
| `status` | varchar(16) | NOT NULL |
| `criado_em` | datetime | NOT NULL |
| `processado_em` | datetime |  |
| `worker_id` | varchar(20) |  |
| `reivindicada_por` | varchar(60) |  |
| `reivindicada_em` | datetime |  |
| `tentativas` | integer | NOT NULL |
| `ultimo_erro` | text |  |
| `proxima_tentativa_em` | datetime |  |

### `movimentacoes_estoque`

| Coluna | Tipo | Restrições |
|---|---|---|
| `id` | integer | PK |
| `material_id` | integer | FK → materiais.id, NOT NULL |
| `tipo` | varchar(10) | NOT NULL |
| `quantidade` | numeric(14, 3) | NOT NULL |
| `saldo_apos` | numeric(14, 3) | NOT NULL |
| `requisicao_id` | varchar(36) | FK → requisicoes.id |
| `usuario_id` | integer | FK → usuarios.id |
| `obra_id` | integer | FK → obras.id |
| `observacao` | text |  |
| `criado_em` | datetime | NOT NULL |
