"""Pesquisa global: uma consulta localiza materiais, obras, requisições, movimentações e usuários.

Cada perfil só enxerga o que já poderia ver nas telas: o engenheiro, apenas a própria obra e os pedidos dela
(sem movimentações nem usuários); o almoxarife não pesquisa usuários; o gestor pesquisa tudo.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models import Material, MovimentacaoEstoque, Obra, Perfil, Requisicao, Usuario

router = APIRouter(tags=["busca"])


def _like(q: str) -> str:
    # escapa os curingas do LIKE para que «50%» ou «a_b» sejam procurados como texto
    return "%" + q.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_") + "%"


@router.get("/busca")
async def busca_global(
    q: str = Query(min_length=2, max_length=100, description="texto a procurar (mínimo de 2 caracteres)"),
    limite: int = Query(default=8, ge=1, le=50, description="máximo de resultados por grupo"),
    db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(get_current_user),
):
    q = q.strip()
    if len(q) < 2:
        return {"termo": q, "total": 0, "materiais": [], "obras": [], "requisicoes": [], "movimentacoes": [], "usuarios": []}
    like = _like(q)
    eng = usuario.perfil == Perfil.ENGENHEIRO
    nome = lambda col: col.ilike(like, escape="\\")  # noqa: E731

    materiais = [{"id": m.id, "nome": m.nome, "unidade": m.unidade, "estoque": float(m.quantidade_estoque), "critico": float(m.estoque_critico),
                  "rota": f"#/materiais?busca={m.nome}"}
                 for m in (await db.execute(select(Material).where(Material.ativo, nome(Material.nome)).order_by(Material.nome).limit(limite))).scalars()]

    q_obras = select(Obra).where(Obra.ativo, or_(nome(Obra.nome), nome(Obra.cidade))).order_by(Obra.nome).limit(limite)
    if eng:
        q_obras = q_obras.where(Obra.id == usuario.obra_id)
    obras = [{"id": o.id, "nome": o.nome, "cidade": o.cidade, "status": o.status, "progresso": o.progresso, "rota": f"#/requisicoes?obra={o.id}"}
             for o in (await db.execute(q_obras)).scalars()]

    # requisições: pelo código do pedido, pelo código da requisição ou pelo nome do material/obra
    q_req = (select(Requisicao, Material.nome, Material.unidade, Obra.nome)
             .join(Material, Material.id == Requisicao.material_id).join(Obra, Obra.id == Requisicao.obra_id)
             .where(or_(nome(Material.nome), nome(Obra.nome), Requisicao.id.ilike(like.replace("%", "", 1), escape="\\"),
                        Requisicao.pedido_id.ilike(like.replace("%", "", 1), escape="\\")))
             .order_by(Requisicao.criado_em.desc()).limit(limite))
    if eng:
        q_req = q_req.where(Requisicao.obra_id == usuario.obra_id)
    requisicoes = [{"id": r.id, "pedido": (r.pedido_id or "")[:6], "obra": o, "material": m, "unidade": u, "status": r.status.value,
                    "solicitado": float(r.quantidade_solicitada), "atendido": float(r.quantidade_atendida),
                    "criado_em": r.criado_em, "rota": f"#/requisicoes?obra={r.obra_id}"}
                   for r, m, u, o in (await db.execute(q_req)).all()]

    movimentacoes, usuarios = [], []
    if not eng:
        movimentacoes = [{"id": mv.id, "material": m, "unidade": u, "tipo": mv.tipo.value, "quantidade": float(mv.quantidade),
                          "observacao": mv.observacao, "criado_em": mv.criado_em, "rota": f"#/movimentacoes?material={mv.material_id}"}
                         for mv, m, u in (await db.execute(
                             select(MovimentacaoEstoque, Material.nome, Material.unidade)
                             .join(Material, Material.id == MovimentacaoEstoque.material_id)
                             .where(or_(nome(MovimentacaoEstoque.observacao), nome(Material.nome)))
                             .order_by(MovimentacaoEstoque.criado_em.desc()).limit(limite))).all()]
    if usuario.perfil == Perfil.GESTOR:
        usuarios = [{"id": u.id, "nome": u.nome, "email": u.email, "perfil": u.perfil.value, "ativo": u.ativo, "rota": "#/usuarios"}
                    for u in (await db.execute(select(Usuario).where(or_(nome(Usuario.nome), nome(Usuario.email)))
                                               .order_by(Usuario.nome).limit(limite))).scalars()]
    total = len(materiais) + len(obras) + len(requisicoes) + len(movimentacoes) + len(usuarios)
    return {"termo": q, "total": total, "materiais": materiais, "obras": obras, "requisicoes": requisicoes,
            "movimentacoes": movimentacoes, "usuarios": usuarios}
