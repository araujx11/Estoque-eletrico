"""Categorias de material (RF06): cadastro, renomeação e remoção.

* Todos os perfis consultam; gestor e almoxarife cadastram e renomeiam; só o gestor remove.
* RN28 — o nome é único sem diferenciar maiúsculas/minúsculas; uma categoria só é removida se nenhum material
  (ativo ou desativado) a usa, para não apagar a classificação do histórico.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import exigir_perfis, get_current_user
from app.core.database import get_db
from app.models import Categoria, Material, Perfil, Usuario
from app.schemas import CategoriaCreate, CategoriaOut
from app.services import auditoria_service

router = APIRouter(tags=["categorias"])
gestor_ou_almoxarife = exigir_perfis(Perfil.GESTOR, Perfil.ALMOXARIFE)
somente_gestor = exigir_perfis(Perfil.GESTOR)


async def _nome_em_uso(db: AsyncSession, nome: str, ignorar_id: int | None = None) -> bool:
    q = select(Categoria.id).where(func.lower(Categoria.nome) == nome.lower())
    if ignorar_id is not None:
        q = q.where(Categoria.id != ignorar_id)
    return (await db.execute(q)).first() is not None


@router.get("/categorias", response_model=list[CategoriaOut])
async def listar_categorias(db: AsyncSession = Depends(get_db), _: Usuario = Depends(get_current_user)):
    """Categorias com a quantidade de materiais ativos em cada uma."""
    q = (select(Categoria.id, Categoria.nome, func.count(Material.id).filter(Material.ativo))
         .outerjoin(Material, Material.categoria_id == Categoria.id)
         .group_by(Categoria.id, Categoria.nome).order_by(func.lower(Categoria.nome)))
    return [CategoriaOut(id=i, nome=n, materiais=c) for i, n, c in (await db.execute(q)).all()]


@router.post("/categorias", response_model=CategoriaOut, status_code=201)
async def criar_categoria(payload: CategoriaCreate, db: AsyncSession = Depends(get_db),
                          usuario: Usuario = Depends(gestor_ou_almoxarife)):
    if await _nome_em_uso(db, payload.nome):
        raise HTTPException(409, "Já existe uma categoria com esse nome")
    categoria = Categoria(nome=payload.nome)
    db.add(categoria)
    await db.flush()
    auditoria_service.registrar(db, usuario.id, "categoria_criada", "categoria", categoria.id, {"nome": categoria.nome})
    await db.commit()
    return CategoriaOut(id=categoria.id, nome=categoria.nome, materiais=0)


@router.put("/categorias/{categoria_id}", response_model=CategoriaOut)
async def renomear_categoria(categoria_id: int, payload: CategoriaCreate, db: AsyncSession = Depends(get_db),
                             usuario: Usuario = Depends(gestor_ou_almoxarife)):
    categoria = await db.get(Categoria, categoria_id)
    if categoria is None:
        raise HTTPException(404, "Categoria não encontrada")
    if await _nome_em_uso(db, payload.nome, ignorar_id=categoria_id):
        raise HTTPException(409, "Já existe uma categoria com esse nome")
    antes = categoria.nome
    categoria.nome = payload.nome
    auditoria_service.registrar(db, usuario.id, "categoria_editada", "categoria", categoria.id, {"antes": antes, "depois": categoria.nome})
    await db.commit()
    n = (await db.execute(select(func.count()).select_from(Material).where(Material.categoria_id == categoria_id, Material.ativo))).scalar_one()
    return CategoriaOut(id=categoria.id, nome=categoria.nome, materiais=n)


@router.delete("/categorias/{categoria_id}", status_code=204)
async def remover_categoria(categoria_id: int, db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(somente_gestor)):
    categoria = await db.get(Categoria, categoria_id)
    if categoria is None:
        raise HTTPException(404, "Categoria não encontrada")
    usados = (await db.execute(select(func.count()).select_from(Material).where(Material.categoria_id == categoria_id))).scalar_one()
    if usados:
        raise HTTPException(409, f"Há {usados} material(is) nesta categoria. Mude a categoria deles antes de removê-la.")
    auditoria_service.registrar(db, usuario.id, "categoria_removida", "categoria", categoria.id, {"nome": categoria.nome})
    await db.delete(categoria)
    await db.commit()
