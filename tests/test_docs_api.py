"""Sprint 10 — a documentação da API não pode ficar para trás do código.

* toda rota aparece em `app/core/docs_api.py` (grupo e resumo em português);
* `docs/api.md` e `docs/openapi.json` são exatamente o que `python -m scripts.gerar_docs_api` produz hoje.
  Se este teste falhar depois de mudar uma rota, rode o gerador e inclua os arquivos no commit.
"""
import json
from pathlib import Path

from fastapi.routing import APIRoute

from app.core.docs_api import ROTAS, TAGS
from app.main import app
from scripts.gerar_docs_api import montar

RAIZ = Path(__file__).resolve().parent.parent


def _rotas_publicadas():
    achadas = set()
    for r in app.routes:
        if isinstance(r, APIRoute) and r.include_in_schema:
            for m in r.methods - {"HEAD", "OPTIONS"}:
                achadas.add((m, r.path))
    return achadas


def test_toda_rota_tem_grupo_e_resumo_em_portugues():
    achadas = _rotas_publicadas()
    assert not (achadas - set(ROTAS)), f"rotas sem texto em docs_api.py: {sorted(achadas - set(ROTAS))}"
    assert not (set(ROTAS) - achadas), f"texto para rota que não existe: {sorted(set(ROTAS) - achadas)}"
    grupos = {nome for nome, _ in TAGS}
    assert all(g in grupos for g, _ in ROTAS.values())


def test_openapi_expoe_os_resumos_e_a_versao_candidata():
    spec = app.openapi()
    assert spec["info"]["version"].startswith("1.0.0")
    for caminho, metodos in spec["paths"].items():
        for metodo, op in metodos.items():
            assert op["summary"] == ROTAS[(metodo.upper(), caminho)][1]


def test_docs_api_md_e_openapi_json_estao_atualizados():
    spec, texto = montar()
    assert (RAIZ / "docs" / "api.md").read_text(encoding="utf-8") == texto, "docs/api.md desatualizado: rode python -m scripts.gerar_docs_api"
    assert json.loads((RAIZ / "docs" / "openapi.json").read_text(encoding="utf-8")) == spec, "docs/openapi.json desatualizado"
