import uuid
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import exigir_perfis, get_current_user
from app.core.database import get_db
from app.models import (
    Categoria, Material, MovimentacaoEstoque, Obra, Perfil, Requisicao, StatusObra, StatusRequisicao, TipoMovimentacao, Usuario,
)
from app.schemas import (
    DashboardOut,
    MaterialCreate, MaterialOut, MaterialUpdate,
    ObraCreate, ObraOut,
    AndamentoUpdate, AtivoUpdate, PedidoCreate, RequisicaoCreate, RequisicaoOut,
    ResumoOut, Unidade, UNIDADES_DESCRICAO,
)
from app.services import auditoria_service
from app.services.regras import UNIDADES_INTEIRAS, exigir_quantidade_da_unidade
from app.services.fila_service import fila_global

router = APIRouter()

# Quem pode o quê (validado aqui no backend; o frontend só esconde botões por conveniência)
somente_gestor = exigir_perfis(Perfil.GESTOR)
gestor_ou_almoxarife = exigir_perfis(Perfil.GESTOR, Perfil.ALMOXARIFE)
pode_requisitar = exigir_perfis(Perfil.GESTOR, Perfil.ENGENHEIRO)


def _checar_obra(usuario: Usuario, obra_id: int):
    """Engenheiro só atua na própria obra (checado antes de consultar a obra, p/ não vazar existência)."""
    if usuario.perfil == Perfil.ENGENHEIRO and usuario.obra_id != obra_id:
        raise HTTPException(403, "Você só pode operar na sua própria obra")


# ---------- Unidades / Resumo ----------

@router.get("/unidades")
async def listar_unidades(_: Usuario = Depends(get_current_user)):
    return [{"valor": u.value, "descricao": UNIDADES_DESCRICAO[u], "inteira": u.value in UNIDADES_INTEIRAS} for u in Unidade]


@router.get("/resumo", response_model=ResumoOut)
async def resumo(db: AsyncSession = Depends(get_db), _: Usuario = Depends(gestor_ou_almoxarife)):
    rows = (await db.execute(
        select(Requisicao.status, func.count()).group_by(Requisicao.status)
    )).all()
    por_status = {s.value: 0 for s in StatusRequisicao}
    for status, n in rows:
        por_status[status.value] = n
    criticos = (await db.execute(
        select(func.count()).select_from(Material)
        .where(Material.quantidade_estoque <= Material.estoque_critico)
    )).scalar_one()
    return ResumoOut(
        total_requisicoes=sum(por_status.values()),
        por_status=por_status,
        materiais_criticos=criticos,
        fila_pendente=fila_global.tamanho(),
    )


# ---------- Materiais ----------

@router.post("/materiais", response_model=MaterialOut)
async def criar_material(
    payload: MaterialCreate, db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(gestor_ou_almoxarife)
):
    dados = payload.model_dump()
    dados["unidade"] = payload.unidade.value
    await _validar_categoria(db, payload.categoria_id)
    # RN24: o nome é único sem diferenciar maiúsculas/minúsculas e sem contar espaços nas pontas
    existente = (await db.execute(select(Material).where(func.lower(Material.nome) == payload.nome.lower()))).scalars().first()
    if existente is not None:
        raise HTTPException(409, "Já existe um material com esse nome, mas ele está desativado. Reative-o em vez de criar outro."
                            if not existente.ativo else "Já existe um material com esse nome")
    material = Material(**dados)
    db.add(material)
    await db.flush()
    if material.quantidade_estoque > 0:
        # o livro-razão começa com o saldo inicial, senão "inicial + entradas - saídas" não fecharia
        db.add(MovimentacaoEstoque(
            material_id=material.id, tipo=TipoMovimentacao.ENTRADA, quantidade=material.quantidade_estoque,
            saldo_apos=material.quantidade_estoque, usuario_id=usuario.id, observacao="Estoque inicial",
        ))
    auditoria_service.registrar(db, usuario.id, "material_criado", "material", material.id, {
        "nome": material.nome, "unidade": material.unidade, "estoque_inicial": material.quantidade_estoque,
        "estoque_critico": material.estoque_critico,
    })
    await db.commit()
    await db.refresh(material)
    return material


@router.get("/materiais", response_model=list[MaterialOut])
async def listar_materiais(
    busca: str | None = Query(default=None, max_length=100, description="texto no nome do material"),
    somente_criticos: bool = False,
    categoria_id: int | None = Query(default=None, description="só os materiais desta categoria (0 = sem categoria)"),
    incluir_inativos: bool = Query(default=False, description="só o gestor: inclui os desativados"),
    db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(get_current_user),
):
    consulta = select(Material).order_by(Material.nome)
    if not (incluir_inativos and usuario.perfil == Perfil.GESTOR):
        consulta = consulta.where(Material.ativo)
    if busca:
        consulta = consulta.where(Material.nome.ilike(f"%{busca.strip()}%"))
    if somente_criticos:
        consulta = consulta.where(Material.quantidade_estoque <= Material.estoque_critico)
    if categoria_id is not None:
        consulta = consulta.where(Material.categoria_id.is_(None) if categoria_id == 0 else Material.categoria_id == categoria_id)
    return (await db.execute(consulta)).scalars().all()


async def _validar_categoria(db: AsyncSession, categoria_id: int | None) -> None:
    if categoria_id is not None and await db.get(Categoria, categoria_id) is None:
        raise HTTPException(404, "Categoria não encontrada")


@router.put("/materiais/{material_id}", response_model=MaterialOut)
async def editar_material(
    material_id: int, payload: MaterialUpdate,
    db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(gestor_ou_almoxarife),
):
    """Edita nome, unidade, categoria e estoque crítico. O estoque NÃO muda por aqui (achados 10 e 29): use
    /movimentacoes/entrada ou /movimentacoes/ajuste, que exigem o motivo. `quantidade_estoque` é opcional e, se
    vier, precisa ser igual ao saldo atual (senão 409). Trava a linha (FOR UPDATE) como os workers."""
    material = (await db.execute(
        select(Material).where(Material.id == material_id).with_for_update()
    )).scalar_one_or_none()
    if material is None:
        raise HTTPException(404, "Material não encontrado")
    if not material.ativo:
        raise HTTPException(409, "Material desativado não pode ser editado. Reative-o primeiro.")
    if payload.quantidade_estoque is not None and payload.quantidade_estoque != material.quantidade_estoque:
        # antes a diferença virava AJUSTE sem motivo; e a tela reenviava o saldo que tinha carregado, então um pedido
        # processado durante a edição era «devolvido» ao estoque ao salvar (achado 29)
        raise HTTPException(409, "O estoque não é alterado pela edição do material. Para mudar o saldo, registre uma entrada "
                                 "ou um ajuste em Movimentações (o motivo fica registrado).")
    duplicado = (await db.execute(
        select(Material.id).where(func.lower(Material.nome) == payload.nome.lower(), Material.id != material_id)
    )).first()
    if duplicado:
        raise HTTPException(409, "Já existe um material com esse nome")
    await _validar_categoria(db, payload.categoria_id)
    if payload.unidade.value != material.unidade:
        # RN26: a unidade só pode mudar enquanto o material não tem histórico (senão «100 m» vira «100 un» no passado)
        historico = (await db.execute(select(func.count()).select_from(MovimentacaoEstoque).where(MovimentacaoEstoque.material_id == material.id))).scalar_one() \
            + (await db.execute(select(func.count()).select_from(Requisicao).where(Requisicao.material_id == material.id))).scalar_one()
        if historico:
            raise HTTPException(409, f"A unidade não pode ser trocada: este material já tem {historico} registro(s) de histórico em «{material.unidade}». "
                                     "Cadastre um material novo com a outra unidade.")
    antes = {"nome": material.nome, "unidade": material.unidade, "estoque": material.quantidade_estoque,
             "estoque_critico": material.estoque_critico}
    material.nome = payload.nome
    material.unidade = payload.unidade.value
    material.categoria_id = payload.categoria_id
    material.estoque_critico = payload.estoque_critico
    auditoria_service.registrar(db, usuario.id, "material_editado", "material", material.id, {
        "antes": antes, "depois": {"nome": material.nome, "unidade": material.unidade,
                                   "estoque": material.quantidade_estoque, "estoque_critico": material.estoque_critico},
    })
    await db.commit()
    await db.refresh(material)
    return material


async def _desativar(db: AsyncSession, entidade, coluna_req, usuario: Usuario, acao: str):
    """Exclusão lógica (achado 11): marca como inativo e mantém TUDO (requisições, movimentações, auditoria).
    Requisições ainda na fila/processando bloqueiam a desativação (precisam terminar antes)."""
    abertas = (await db.execute(
        select(func.count()).select_from(Requisicao).where(
            coluna_req == entidade.id,
            Requisicao.status.in_([StatusRequisicao.PENDENTE, StatusRequisicao.EM_PROCESSAMENTO]),
        )
    )).scalar_one()
    if abertas:
        raise HTTPException(409, f"Há {abertas} requisição(ões) pendente(s)/em processamento. Aguarde o processamento.")
    if not entidade.ativo:
        return                                   # já desativado: idempotente
    entidade.ativo = False
    entidade.desativado_em = datetime.now(timezone.utc).replace(tzinfo=None)
    auditoria_service.registrar(db, usuario.id, acao, type(entidade).__name__.lower(), entidade.id, {"nome": entidade.nome})
    await db.commit()


async def _reativar(db: AsyncSession, entidade, usuario: Usuario, acao: str):
    if entidade.ativo:
        return
    entidade.ativo = True
    entidade.desativado_em = None
    auditoria_service.registrar(db, usuario.id, acao, type(entidade).__name__.lower(), entidade.id, {"nome": entidade.nome})
    await db.commit()


@router.delete("/materiais/{material_id}", status_code=204)
async def desativar_material(
    material_id: int,
    db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(somente_gestor),
):
    """Desativa o material (exclusão lógica): some das listagens e não aceita pedidos nem entradas; o histórico permanece."""
    material = await db.get(Material, material_id)
    if material is None:
        raise HTTPException(404, "Material não encontrado")
    await _desativar(db, material, Requisicao.material_id, usuario, "material_desativado")


@router.patch("/materiais/{material_id}", response_model=MaterialOut)
async def alterar_situacao_material(
    material_id: int, payload: AtivoUpdate,
    db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(somente_gestor),
):
    """Reativa (`{"ativo": true}`) um material desativado, em vez de recriá-lo. `{"ativo": false}` equivale ao DELETE."""
    material = await db.get(Material, material_id)
    if material is None:
        raise HTTPException(404, "Material não encontrado")
    if payload.ativo:
        await _reativar(db, material, usuario, "material_reativado")
    else:
        await _desativar(db, material, Requisicao.material_id, usuario, "material_desativado")
    await db.refresh(material)
    return material


# ---------- Obras ----------

@router.delete("/obras/{obra_id}", status_code=204)
async def desativar_obra(
    obra_id: int,
    db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(somente_gestor),
):
    """Desativa a obra (exclusão lógica): some das listagens e não aceita novos pedidos; o histórico permanece."""
    obra = await db.get(Obra, obra_id)
    if obra is None:
        raise HTTPException(404, "Obra não encontrada")
    vinculados = (await db.execute(
        select(func.count()).select_from(Usuario).where(Usuario.obra_id == obra_id)
    )).scalar_one()
    if vinculados:
        raise HTTPException(409, f"Há {vinculados} usuário(s) vinculados a esta obra. Desvincule-os antes de desativar.")
    await _desativar(db, obra, Requisicao.obra_id, usuario, "obra_desativada")


@router.patch("/obras/{obra_id}", response_model=ObraOut)
async def alterar_situacao_obra(
    obra_id: int, payload: AtivoUpdate,
    db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(somente_gestor),
):
    """Reativa (`{"ativo": true}`) uma obra desativada, em vez de recriá-la."""
    obra = await db.get(Obra, obra_id)
    if obra is None:
        raise HTTPException(404, "Obra não encontrada")
    if payload.ativo:
        await _reativar(db, obra, usuario, "obra_reativada")
    else:
        await desativar_obra(obra_id, db, usuario)
    await db.refresh(obra)
    return obra


@router.patch("/obras/{obra_id}/andamento", response_model=ObraOut)
async def atualizar_andamento(
    obra_id: int, payload: AndamentoUpdate,
    db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(somente_gestor),
):
    """Atualiza progresso (0-100) e descrição. progresso=100 ou finalizada=true encerra a obra;
    diminuir o progresso de uma obra finalizada a reabre."""
    obra = await db.get(Obra, obra_id)
    if obra is None:
        raise HTTPException(404, "Obra não encontrada")
    finalizar = payload.finalizada or payload.progresso == 100
    if finalizar:
        obra.descricao_andamento = None  # obra concluída: o comentário de andamento perde o sentido
        obra.progresso = 100
        obra.parada_por_falta_material = False
        if obra.status != StatusObra.FINALIZADA.value:
            obra.status = StatusObra.FINALIZADA.value
            obra.finalizada_em = datetime.now(timezone.utc).replace(tzinfo=None)
    else:
        obra.descricao_andamento = payload.descricao_andamento
        obra.progresso = payload.progresso
        obra.status = StatusObra.EM_ANDAMENTO.value
        obra.finalizada_em = None
    auditoria_service.registrar(db, usuario.id, "obra_andamento", "obra", obra.id, {
        "nome": obra.nome, "progresso": obra.progresso, "status": obra.status,
    })
    await db.commit()
    await db.refresh(obra)
    return obra

@router.post("/obras", response_model=ObraOut)
async def criar_obra(payload: ObraCreate, db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(somente_gestor)):
    # RN27: não pode haver duas obras com o mesmo nome na mesma cidade (sem diferenciar maiúsculas/minúsculas)
    repetida = (await db.execute(select(Obra.id).where(
        func.lower(Obra.nome) == payload.nome.lower(), func.lower(Obra.cidade) == payload.cidade.lower()))).first()
    if repetida:
        raise HTTPException(409, "Já existe uma obra com esse nome nesta cidade")
    obra = Obra(**payload.model_dump())
    db.add(obra)
    await db.flush()
    auditoria_service.registrar(db, usuario.id, "obra_criada", "obra", obra.id, {
        "nome": obra.nome, "cidade": obra.cidade, "nivel_prioridade": obra.nivel_prioridade,
    })
    await db.commit()
    await db.refresh(obra)
    return obra


@router.get("/obras", response_model=list[ObraOut])
async def listar_obras(
    busca: str | None = Query(default=None, max_length=100, description="texto no nome ou na cidade"),
    status: StatusObra | None = None,
    incluir_inativos: bool = Query(default=False, description="só o gestor: inclui as desativadas"),
    db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(get_current_user),
):
    """Gestor/almoxarife veem todas as ativas; engenheiro vê apenas a própria obra."""
    consulta = select(Obra).order_by(Obra.id)
    if not (incluir_inativos and usuario.perfil == Perfil.GESTOR):
        consulta = consulta.where(Obra.ativo)
    if busca:
        like = f"%{busca.strip()}%"
        consulta = consulta.where(Obra.nome.ilike(like) | Obra.cidade.ilike(like))
    if status:
        consulta = consulta.where(Obra.status == status.value)
    if usuario.perfil == Perfil.ENGENHEIRO:
        consulta = consulta.where(Obra.id == usuario.obra_id)
    return (await db.execute(consulta)).scalars().all()


# ---------- Requisições ----------

@router.post("/requisicoes", response_model=RequisicaoOut, status_code=202)
async def criar_requisicao(
    payload: RequisicaoCreate, db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(pode_requisitar)
):
    """
    Cria a requisição com status PENDENTE e a coloca na fila.
    A resposta 202 (Accepted) reflete que o processamento é assíncrono:
    o cliente deve consultar GET /requisicoes/{id} para saber o resultado.
    """
    _checar_obra(usuario, payload.obra_id)
    obra = await db.get(Obra, payload.obra_id)
    if obra is None:
        raise HTTPException(404, "Obra não encontrada")
    if obra.status == StatusObra.FINALIZADA.value:
        raise HTTPException(409, "Obra finalizada não aceita novas requisições")
    if not obra.ativo:
        raise HTTPException(409, "Obra desativada não aceita novas requisições")
    material = await db.get(Material, payload.material_id)
    if material is None:
        raise HTTPException(404, "Material não encontrado")
    if not material.ativo:
        raise HTTPException(409, "Material desativado não aceita novos pedidos")
    exigir_quantidade_da_unidade(material.unidade, payload.quantidade_solicitada, "Quantidade solicitada")

    requisicao = Requisicao(
        obra_id=payload.obra_id,
        material_id=payload.material_id,
        quantidade_solicitada=payload.quantidade_solicitada,
        solicitante_id=usuario.id,
    )
    db.add(requisicao)
    await db.flush()
    auditoria_service.registrar(db, usuario.id, "requisicao_criada", "requisicao", requisicao.id, {
        "obra_id": obra.id, "obra": obra.nome, "material_id": material.id, "material": material.nome,
        "quantidade": payload.quantidade_solicitada,
    })
    await db.commit()
    await db.refresh(requisicao)

    await fila_global.adicionar(
        requisicao_id=requisicao.id,
        parada_por_falta_material=obra.parada_por_falta_material,
        nivel_prioridade=obra.nivel_prioridade,
        prazo_entrega=obra.prazo_entrega,
        criado_em=requisicao.criado_em or datetime.now(timezone.utc),
        material_id=requisicao.material_id,
    )
    return requisicao


@router.post("/pedidos", response_model=list[RequisicaoOut], status_code=202)
async def criar_pedido(
    payload: PedidoCreate, db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(pode_requisitar)
):
    """Uma requisição com vários materiais: gera 1 Requisicao por item, todas com o mesmo pedido_id."""
    _checar_obra(usuario, payload.obra_id)
    obra = await db.get(Obra, payload.obra_id)
    if obra is None:
        raise HTTPException(404, "Obra não encontrada")
    if obra.status == StatusObra.FINALIZADA.value:
        raise HTTPException(409, "Obra finalizada não aceita novas requisições")
    if not obra.ativo:
        raise HTTPException(409, "Obra desativada não aceita novas requisições")
    for item in payload.itens:
        material = await db.get(Material, item.material_id)
        if material is None:
            raise HTTPException(404, f"Material {item.material_id} não encontrado")
        if not material.ativo:
            raise HTTPException(409, f"O material {material.nome} está desativado e não aceita novos pedidos")
        exigir_quantidade_da_unidade(material.unidade, item.quantidade_solicitada, f"Quantidade de {material.nome}")

    pedido_id = str(uuid.uuid4())
    requisicoes = [
        Requisicao(obra_id=obra.id, material_id=i.material_id,
                   quantidade_solicitada=i.quantidade_solicitada, pedido_id=pedido_id,
                   solicitante_id=usuario.id)
        for i in payload.itens
    ]
    db.add_all(requisicoes)
    auditoria_service.registrar(db, usuario.id, "pedido_criado", "pedido", pedido_id, {
        "obra_id": obra.id, "obra": obra.nome,
        "itens": [{"material_id": i.material_id, "quantidade": i.quantidade_solicitada} for i in payload.itens],
    })
    await db.commit()
    for r in requisicoes:
        await db.refresh(r)
        await fila_global.adicionar(
            requisicao_id=r.id,
            parada_por_falta_material=obra.parada_por_falta_material,
            nivel_prioridade=obra.nivel_prioridade,
            prazo_entrega=obra.prazo_entrega,
            criado_em=r.criado_em or datetime.now(timezone.utc),
            material_id=r.material_id,
        )
    return requisicoes


@router.get("/requisicoes/{requisicao_id}", response_model=RequisicaoOut)
async def status_requisicao(
    requisicao_id: str, db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(get_current_user)
):
    requisicao = await db.get(Requisicao, requisicao_id)
    if requisicao is None:
        raise HTTPException(404, "Requisição não encontrada")
    _checar_obra(usuario, requisicao.obra_id)
    return requisicao


@router.get("/requisicoes", response_model=list[RequisicaoOut])
async def listar_requisicoes(
    status: StatusRequisicao | None = None,
    obra_id: int | None = None,
    material_id: int | None = None,
    busca: str | None = Query(default=None, max_length=100, description="texto no nome da obra, do material ou no worker"),
    de: date | None = None,
    ate: date | None = None,
    limite: int | None = Query(default=None, ge=1, le=1000),
    db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(get_current_user),
):
    """Gestor/almoxarife veem todas; engenheiro vê apenas as da sua obra. Aceita filtros e busca."""
    consulta = select(Requisicao).order_by(Requisicao.criado_em.desc())
    if usuario.perfil == Perfil.ENGENHEIRO:
        consulta = consulta.where(Requisicao.obra_id == usuario.obra_id)
    if status:
        consulta = consulta.where(Requisicao.status == status)
    if obra_id:
        consulta = consulta.where(Requisicao.obra_id == obra_id)
    if material_id:
        consulta = consulta.where(Requisicao.material_id == material_id)
    if de:
        consulta = consulta.where(Requisicao.criado_em >= datetime.combine(de, datetime.min.time()))
    if ate:
        consulta = consulta.where(Requisicao.criado_em < datetime.combine(ate, datetime.min.time()) + timedelta(days=1))
    if busca:
        like = f"%{busca.strip()}%"
        consulta = (consulta.join(Obra, Obra.id == Requisicao.obra_id).join(Material, Material.id == Requisicao.material_id)
                    .where(Obra.nome.ilike(like) | Material.nome.ilike(like) | Requisicao.worker_id.ilike(like)))
    if limite:
        consulta = consulta.limit(limite)
    return (await db.execute(consulta)).scalars().all()


# ---------- Dashboard ----------

@router.get("/dashboard/resumo", response_model=DashboardOut)
async def dashboard_resumo(db: AsyncSession = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    """Números do painel inicial. Para engenheiro, obras e requisições são só as da sua obra."""
    eh_eng = usuario.perfil == Perfil.ENGENHEIRO

    q_status = select(Requisicao.status, func.count()).group_by(Requisicao.status)
    q_obras = select(func.count()).select_from(Obra).where(Obra.ativo)
    if eh_eng:
        q_status = q_status.where(Requisicao.obra_id == usuario.obra_id)
        q_obras = q_obras.where(Obra.id == usuario.obra_id)
    por_status = {s.value: 0 for s in StatusRequisicao}
    for status, n in (await db.execute(q_status)).all():
        por_status[status.value] = n

    materiais = (await db.execute(select(Material).where(Material.ativo).order_by(Material.nome))).scalars().all()
    criticos = [m for m in materiais if m.quantidade_estoque <= m.estoque_critico]
    return DashboardOut(
        total_materiais=len(materiais),
        materiais_criticos=len(criticos),
        lista_criticos=criticos,
        total_obras=(await db.execute(q_obras)).scalar_one(),
        total_requisicoes=sum(por_status.values()),
        por_status=por_status,
        fila_pendente=fila_global.tamanho(),
    )
