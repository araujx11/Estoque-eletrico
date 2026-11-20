"""Gera a documentação da API (Sprint 10) a partir do próprio código.

    python -m scripts.gerar_docs_api

Escreve `docs/api.md` (rotas, perfis, parâmetros, corpos, respostas e exemplos) e `docs/openapi.json` (contrato OpenAPI).
Os perfis saem da tabela POLITICA de `tests/test_matriz_permissoes.py`, a mesma que os testes usam para barrar rotas sem política.
Não precisa de banco nem de servidor no ar. Depois de mudar uma rota, rode de novo e confira o `git diff`.
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app.main import app                                          # noqa: E402
from app.core.docs_api import TAGS                                # noqa: E402
from tests.test_matriz_permissoes import POLITICA                 # noqa: E402

NOME_PERFIL = {"gestor": "gestor", "almox": "almoxarife", "eng": "engenheiro"}
ORDEM_METODO = {"GET": 0, "POST": 1, "PUT": 2, "PATCH": 3, "DELETE": 4}

EXEMPLOS = r'''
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
'''


def resolver(esquema, componentes):
    """Segue $ref e devolve o esquema 'achatado'."""
    if "$ref" in esquema:
        return resolver(componentes[esquema["$ref"].split("/")[-1]], componentes)
    return esquema


def tipo_de(esq, componentes):
    if "$ref" in esq:
        nome = esq["$ref"].split("/")[-1]
        alvo = componentes[nome]
        if "enum" in alvo:
            return "uma de: " + ", ".join(f"`{v}`" for v in alvo["enum"])
        return f"objeto `{nome}`"
    if "anyOf" in esq:
        partes = [tipo_de(p, componentes) for p in esq["anyOf"]]
        partes = [p for p in partes if p != "nulo"]
        return " ou ".join(dict.fromkeys(partes)) or "nulo"
    t = esq.get("type")
    if t == "array":
        return "lista de " + tipo_de(esq.get("items", {}), componentes)
    if t == "null":
        return "nulo"
    base = {"integer": "inteiro", "number": "número", "string": "texto", "boolean": "verdadeiro/falso", "object": "objeto"}.get(t, t or "qualquer")
    if esq.get("format") == "date-time":
        base = "data e hora"
    if esq.get("format") == "date":
        base = "data"
    if "enum" in esq:
        base = "um de: " + ", ".join(f"`{v}`" for v in esq["enum"])
    return base


def tabela_campos(esq, componentes):
    esq = resolver(esq, componentes)
    props = esq.get("properties", {})
    if not props:
        return []
    obrig = set(esq.get("required", []))
    linhas = ["| Campo | Tipo | Obrigatório | Observações |", "|---|---|:-:|---|"]
    for nome, p in props.items():
        obs = []
        for chave, rotulo in (("minLength", "mín. {} caracteres"), ("maxLength", "máx. {} caracteres"), ("minimum", "mín. {}"),
                              ("maximum", "máx. {}"), ("exclusiveMinimum", "maior que {}"), ("maxItems", "máx. {} itens"),
                              ("minItems", "mín. {} itens")):
            for alvo in [p] + p.get("anyOf", []):
                if chave in alvo:
                    obs.append(rotulo.format(alvo[chave]))
                    break
        if p.get("description"):
            obs.append(p["description"])
        linhas.append(f"| `{nome}` | {tipo_de(p, componentes)} | {'sim' if nome in obrig else 'não'} | {'; '.join(obs)} |")
    return linhas


def descricao_resposta(resp, componentes):
    conteudo = resp.get("content", {}).get("application/json", {}).get("schema")
    if not conteudo:
        return resp.get("description", "")
    return tipo_de(conteudo, componentes)


def montar():
    spec = app.openapi()
    comp = spec.get("components", {}).get("schemas", {})
    politica = {(m, c): ps for (m, c), ps in POLITICA.items()}
    por_grupo = {nome: [] for nome, _ in TAGS}
    total = 0
    for caminho, metodos in spec["paths"].items():
        for metodo, op in metodos.items():
            metodo_up = metodo.upper()
            grupo = (op.get("tags") or ["sistema"])[0]
            por_grupo.setdefault(grupo, []).append((metodo_up, caminho, op))
            total += 1

    L = []
    L += ["# API do ElectroStock", "",
          f"Documento **gerado do código** por `python -m scripts.gerar_docs_api` (Sprint 10, versão {spec['info']['version']}). "
          f"São **{total} endpoints** REST em JSON. O contrato completo está em [`openapi.json`](openapi.json) e, com a API no ar, "
          "o Swagger interativo fica em `http://127.0.0.1:8000/docs` (ReDoc em `/redoc`).", "",
          "A coluna **Perfis** vem da política de acesso testada em `tests/test_matriz_permissoes.py` "
          "(401 sem login, 403 sem permissão). O engenheiro só enxerga e opera dados da própria obra.", "",
          "## Índice dos endpoints", "", "| Método | Rota | Perfis | O que faz |", "|---|---|---|---|"]
    for nome, _ in TAGS:
        for metodo, caminho, op in sorted(por_grupo.get(nome, []), key=lambda x: (x[1], ORDEM_METODO.get(x[0], 9))):
            ps = politica.get((metodo, caminho))
            perfis = "público" if ps is None else ("todos" if len(ps) == 3 else ", ".join(NOME_PERFIL[p] for p in ("gestor", "almox", "eng") if p in ps))
            L.append(f"| `{metodo}` | `{caminho}` | {perfis} | {op.get('summary', '')} |")
    L.append("")
    L.append(EXEMPLOS.strip("\n"))
    L += ["", "## Referência detalhada", ""]
    for nome, desc in TAGS:
        itens = sorted(por_grupo.get(nome, []), key=lambda x: (x[1], ORDEM_METODO.get(x[0], 9)))
        if not itens:
            continue
        L += [f"### Grupo {nome}", "", f"_{desc}_", ""]
        for metodo, caminho, op in itens:
            ps = politica.get((metodo, caminho))
            perfis = "público (sem login)" if ps is None else ("todos os perfis" if len(ps) == 3 else ", ".join(NOME_PERFIL[p] for p in ("gestor", "almox", "eng") if p in ps))
            L += [f"#### `{metodo} {caminho}`", "", f"**{op.get('summary', '')}.** Perfis: {perfis}.", ""]
            if op.get("description"):
                L += [op["description"].strip(), ""]
            params = op.get("parameters", [])
            if params:
                L += ["Parâmetros:", "", "| Nome | Em | Tipo | Obrigatório | Observações |", "|---|---|---|:-:|---|"]
                for p in params:
                    L.append(f"| `{p['name']}` | {'caminho' if p['in'] == 'path' else 'consulta'} | {tipo_de(p.get('schema', {}), comp)} | "
                             f"{'sim' if p.get('required') else 'não'} | {p.get('description', '')} |")
                L.append("")
            corpo = op.get("requestBody", {}).get("content", {})
            if "application/json" in corpo:
                tab = tabela_campos(corpo["application/json"]["schema"], comp)
                if tab:
                    L += ["Corpo (JSON):", ""] + tab + [""]
            elif "application/x-www-form-urlencoded" in corpo:
                tab = tabela_campos(corpo["application/x-www-form-urlencoded"]["schema"], comp)
                L += ["Corpo (formulário `application/x-www-form-urlencoded`):", ""] + tab + [""]
            L += ["Respostas:", ""]
            for cod, resp in op["responses"].items():
                if cod == "422":
                    L.append("- **422**: dados inválidos (mensagem em português, com o campo).")
                else:
                    L.append(f"- **{cod}**: {descricao_resposta(resp, comp)}")
            if ps is not None:
                L.append("- **401** sem login ou token vencido; **403** perfil sem permissão; **404** e **409** quando o registro não existe ou uma regra de negócio impede a operação (veja a tabela de códigos).")
            L.append("")
    return spec, "\n".join(L).rstrip() + "\n"


def main():
    spec, texto = montar()
    (RAIZ / "docs").mkdir(exist_ok=True)
    (RAIZ / "docs" / "api.md").write_text(texto, encoding="utf-8")
    (RAIZ / "docs" / "openapi.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"docs/api.md ({len(texto.splitlines())} linhas) e docs/openapi.json gerados.")


if __name__ == "__main__":
    main()
