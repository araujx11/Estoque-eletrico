import os
from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.database import init_models
from app.core.docs_api import aplicar_documentacao
from app.core.erros import registrar_tratadores
from app.api.auth_routes import router as auth_router
from app.api.busca_routes import router as busca_router
from app.api.categorias_routes import router as categorias_router
from app.api.diagnostico_routes import router as diagnostico_router
from app.api.estoque_routes import router as estoque_router
from app.api.relatorios import router as relatorios_router
from app.api.routes import router
from app.services.fila_service import iniciar_workers, reenfileirar_pendentes
from app.services.usuario_service import criar_admin_inicial

N_WORKERS = int(os.getenv("N_WORKERS", "3"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_models()
    await criar_admin_inicial()
    await reenfileirar_pendentes()
    workers = await iniciar_workers(N_WORKERS)
    yield
    for w in workers:
        w.cancel()


app = FastAPI(
    title="ElectroStock - Controle de Estoque Paralelo",
    description=(
        "Motor de alocação de materiais para obras com processamento "
        "concorrente via fila + pool de workers, e consistência garantida "
        "por lock pessimista no PostgreSQL."
    ),
    version="1.0.0-rc1",
    lifespan=lifespan,
)

# O frontend é servido pela própria API (mesma origem), então o CORS só importa para clientes em outro endereço.
# Em produção, liste as origens permitidas em CORS_ORIGENS (separadas por vírgula); o padrão "*" é só para desenvolvimento.
CORS_ORIGENS = [o.strip() for o in os.getenv("CORS_ORIGENS", "*").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware, allow_origins=CORS_ORIGENS, allow_methods=["*"], allow_headers=["*"],
)
registrar_tratadores(app)      # mensagens de erro em português (422 e textos padrão do framework)

app.include_router(auth_router)
app.include_router(router)
app.include_router(estoque_router)
app.include_router(diagnostico_router)
app.include_router(relatorios_router)
app.include_router(busca_router)
app.include_router(categorias_router)

FRONT_DIR = Path(__file__).resolve().parent.parent / "frontend"


@app.get("/health")
async def health():
    return {"status": "ok", "workers_ativos": N_WORKERS}


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(FRONT_DIR / "index.html")


@app.get("/login", include_in_schema=False)
async def login_page():
    return FileResponse(FRONT_DIR / "login.html")


aplicar_documentacao(app)      # grupos e resumos em português no Swagger (Sprint 10)

app.mount("/static", StaticFiles(directory=FRONT_DIR), name="static")
