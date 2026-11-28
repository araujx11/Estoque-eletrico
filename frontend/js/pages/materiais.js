import {ajustarCampoQuantidade, api, apiJson, carregarUnidades, comBotao, confirmar, esc, fmt, formJson, toast, $} from '../api.js';

export const titulo = 'Materiais';
export const perfis = ['gestor', 'almoxarife', 'engenheiro'];

export async function montar(el, usuario, params = new URLSearchParams()) {
  const podeEditar = usuario.perfil !== 'engenheiro';
  const podeRemover = usuario.perfil === 'gestor';
  let lista = [], editando = null, categorias = [], editandoCat = null;

  el.innerHTML = `<h1 class="pagina-titulo">Materiais</h1>
    <div class="grid2">
      ${podeEditar ? `<section><h2 id="fTitulo">Novo material</h2>
        <form id="fMat">
          <label class="full">Nome<input name="nome" required maxlength="120"></label>
          <label>Quantidade em estoque<input name="quantidade_estoque" type="number" min="0" step="any" required></label>
          <label>Unidade<select name="unidade" id="selUn"></select></label>
          <label>Estoque crítico<input name="estoque_critico" type="number" min="0" step="any" value="0"></label>
          <label class="full">Categoria<select name="categoria_id" id="selCat"><option value="">Sem categoria</option></select></label>
          <div class="full linha"><button class="grow" type="submit">Salvar</button><button type="button" class="sm" id="cancelar" hidden>Cancelar edição</button></div>
        </form></section>` : ''}
      <section><h2>Categorias</h2>
        <div id="listaCat" class="cats"></div>
        ${podeEditar ? `<form id="fCat" class="linha" style="margin-top:10px">
          <input name="nome" class="grow" required maxlength="80" placeholder="Nome da categoria" aria-label="Nome da categoria">
          <button type="submit" id="btnCat">Adicionar</button><button type="button" class="sm" id="cancelaCat" hidden>Cancelar</button></form>` : ''}
      </section>
      <section style="grid-column:1/-1">
        <div class="linha" style="margin-bottom:10px"><h2 style="margin:0" class="grow">Estoque</h2>
          <select id="fCategoria" aria-label="Filtrar por categoria"><option value="">Todas as categorias</option><option value="0">Sem categoria</option></select>
          <label class="chk"><input id="soCriticos" type="checkbox"> Só críticos</label>
          ${podeRemover ? '<label class="chk"><input id="verInativos" type="checkbox"> Mostrar desativados</label>' : ''}
          <input id="busca" type="search" placeholder="Buscar por nome…" aria-label="Buscar material"></div>
        <div class="tw"><table id="tab"></table></div>
      </section>
    </div>`;

  if (podeEditar) await carregarUnidades($('#selUn', el));

  function renderTabela() {
    const termo = $('#busca', el).value.trim().toLowerCase();
    const cat = $('#fCategoria', el).value, soCrit = $('#soCriticos', el).checked;
    const itens = lista.filter(m => m.nome.toLowerCase().includes(termo)
      && (cat === '' || (cat === '0' ? m.categoria_id === null : String(m.categoria_id) === cat))
      && (!soCrit || m.quantidade_estoque <= m.estoque_critico));
    $('#tab', el).innerHTML = itens.length
      ? `<tr><th>Material</th><th>Categoria</th><th>Estoque</th><th>Crítico</th><th>Nível</th><th></th></tr>` + itens.map(m => {
        const crit = m.quantidade_estoque <= m.estoque_critico;
        const max = Math.max(m.quantidade_estoque, m.estoque_critico * 3, 1);
        const off = m.ativo === false;
        return `<tr class="${off ? 'inativo' : (crit ? 'critico' : '')}"><td>${esc(m.nome)}${off ? ' <span class="badge">desativado</span>' : ''}</td>
          <td>${m.categoria_nome ? esc(m.categoria_nome) : '<span class="mut">—</span>'}</td>
          <td>${fmt(m.quantidade_estoque)} ${esc(m.unidade)}</td><td>${fmt(m.estoque_critico)} ${esc(m.unidade)}</td>
          <td><div class="bar ${crit ? 'crit' : ''}" title="${crit ? 'Abaixo do crítico' : 'OK'}"><i style="width:${m.quantidade_estoque / max * 100}%"></i></div></td>
          <td>${podeEditar && !off ? `<button class="sm" data-editar="${m.id}">Editar</button>
                <a class="btnlink" href="#/movimentacoes?entrada=${m.id}">+ Entrada</a>` : ''}
              ${podeRemover ? (off ? `<button class="sm" data-reativar="${m.id}">Reativar</button>`
                                   : `<button class="sm del" data-remover="${m.id}">Desativar</button>`) : ''}</td></tr>`;
      }).join('')
      : `<tr><td class="empty">Nenhum material encontrado${(termo || cat || soCrit) ? ' com estes filtros. <a href="#" id="limparFiltros">Limpar filtros</a>' : '.'}</td></tr>`;
  }

  // ---- categorias (RF06) ----
  function renderCategorias() {
    $('#listaCat', el).innerHTML = categorias.length ? categorias.map(c => `<div class="cat-item"><b>${esc(c.nome)}</b>
        <span class="mut">${c.materiais} material(is)</span>
        ${podeEditar ? `<button class="sm" data-cat-edit="${c.id}">Renomear</button>` : ''}
        ${podeRemover ? `<button class="sm del" data-cat-rm="${c.id}" ${c.materiais ? 'disabled title="Há materiais nesta categoria"' : ''}>Remover</button>` : ''}</div>`).join('')
      : '<div class="empty">Nenhuma categoria cadastrada ainda.</div>';
    const opcoes = categorias.map(c => `<option value="${c.id}">${esc(c.nome)}</option>`).join('');
    if (podeEditar) { const sel = $('#selCat', el), v = sel.value; sel.innerHTML = '<option value="">Sem categoria</option>' + opcoes; sel.value = v; }
    const fc = $('#fCategoria', el), vf = fc.value;
    fc.innerHTML = '<option value="">Todas as categorias</option><option value="0">Sem categoria</option>' + opcoes; fc.value = vf;
  }
  async function carregarCategorias() { categorias = await api('/categorias'); renderCategorias(); }

  async function carregar() {
    const inativos = podeRemover && $('#verInativos', el)?.checked;
    [lista] = await Promise.all([api('/materiais' + (inativos ? '?incluir_inativos=true' : '')), carregarCategorias()]); renderTabela();
  }

  function entrarEdicao(m) {
    editando = m;
    const f = $('#fMat', el);
    f.nome.value = m.nome; f.quantidade_estoque.value = m.quantidade_estoque;
    f.unidade.value = m.unidade; f.estoque_critico.value = m.estoque_critico;
    f.categoria_id.value = m.categoria_id ?? '';
    f.unidade.title = 'A unidade só pode ser trocada enquanto o material não tem histórico';
    ajustarPassos();
    // o saldo só muda por movimentação (entrada/ajuste), que registra quem, quando e por quê
    f.quantidade_estoque.readOnly = true;
    f.quantidade_estoque.title = 'Para alterar o estoque, registre uma entrada ou ajuste em Movimentações';
    $('#fTitulo', el).textContent = 'Editar material';
    $('#cancelar', el).hidden = false;
    f.nome.focus();
  }
  function sairEdicao() {
    editando = null;
    $('#fMat', el).reset();
    $('#fMat', el).quantidade_estoque.readOnly = false;
    $('#fMat', el).quantidade_estoque.title = '';
    $('#fMat', el).unidade.title = '';
    ajustarPassos();
    $('#fTitulo', el).textContent = 'Novo material';
    $('#cancelar', el).hidden = true;
  }

  // RN25: o campo de quantidade acompanha a unidade (inteira ou fracionável)
  function ajustarPassos() {
    const f = $('#fMat', el);
    if (!f) return;
    ajustarCampoQuantidade(f.quantidade_estoque, f.unidade.value, 0);
    ajustarCampoQuantidade(f.estoque_critico, f.unidade.value, 0);
  }
  $('#busca', el).addEventListener('input', renderTabela);
  $('#fCategoria', el).addEventListener('change', renderTabela);
  $('#soCriticos', el).addEventListener('change', renderTabela);
  $('#fMat', el)?.unidade.addEventListener('change', ajustarPassos);
  $('#verInativos', el)?.addEventListener('change', () => carregar().catch(e => toast(e.message, 'err')));

  if (podeEditar) {
    $('#cancelar', el).onclick = sairEdicao;
    $('#fMat', el).addEventListener('submit', async e => {
      e.preventDefault();
      await comBotao($('[type=submit]', e.target), async () => {
        try {
          const corpo = formJson(e.target);
          corpo.categoria_id = corpo.categoria_id ? Number(corpo.categoria_id) : null;
          if (editando) delete corpo.quantidade_estoque;   // o saldo só muda por Movimentações (achado 29)
          if (editando) await apiJson(`/materiais/${editando.id}`, 'PUT', corpo);
          else await apiJson('/materiais', 'POST', corpo);
          toast(editando ? 'Material atualizado' : 'Material cadastrado', 'ok');
          sairEdicao(); await carregar();
        } catch (err) { toast(err.message, 'err'); }
      });
    });
  }

  if (podeEditar) {
    const fCat = $('#fCat', el);
    const sairEdicaoCat = () => { editandoCat = null; fCat.reset(); $('#btnCat', el).textContent = 'Adicionar'; $('#cancelaCat', el).hidden = true; };
    $('#cancelaCat', el).onclick = sairEdicaoCat;
    fCat.addEventListener('submit', async e => {
      e.preventDefault();
      await comBotao($('#btnCat', el), async () => {
        try {
          if (editandoCat) await apiJson(`/categorias/${editandoCat}`, 'PUT', formJson(fCat));
          else await apiJson('/categorias', 'POST', formJson(fCat));
          toast(editandoCat ? 'Categoria renomeada' : 'Categoria cadastrada', 'ok');
          sairEdicaoCat(); await carregar();
        } catch (err) { toast(err.message, 'err'); }
      });
    });
    el.addEventListener('click', e => {
      const b = e.target.closest('[data-cat-edit]');
      if (!b) return;
      const c = categorias.find(x => x.id === Number(b.dataset.catEdit));
      editandoCat = c.id; fCat.nome.value = c.nome; fCat.nome.focus();
      $('#btnCat', el).textContent = 'Salvar nome'; $('#cancelaCat', el).hidden = false;
    });
  }

  el.addEventListener('click', async e => {
    if (e.target.closest('#limparFiltros')) {
      e.preventDefault();
      $('#busca', el).value = ''; $('#fCategoria', el).value = ''; $('#soCriticos', el).checked = false; renderTabela();
      return;
    }
    const bCatRm = e.target.closest('[data-cat-rm]');
    if (bCatRm) {
      const c = categorias.find(x => x.id === Number(bCatRm.dataset.catRm));
      if (!await confirmar(`Remover a categoria "${c.nome}"?`, 'Remover')) return;
      try { await api(`/categorias/${c.id}`, {method: 'DELETE'}); toast('Categoria removida', 'ok'); await carregar(); }
      catch (err) { toast(err.message, 'err'); }
      return;
    }
    const bEd = e.target.closest('[data-editar]'), bRm = e.target.closest('[data-remover]'), bRe = e.target.closest('[data-reativar]');
    if (bEd) {
      entrarEdicao(lista.find(m => m.id === Number(bEd.dataset.editar)));
      scrollTo({top: 0, behavior: 'smooth'});
    }
    if (bRm) {
      const m = lista.find(x => x.id === Number(bRm.dataset.remover));
      if (!await confirmar(`Desativar "${m.nome}"? O histórico é mantido e você pode reativá-lo depois.`, 'Desativar')) return;
      try { await api(`/materiais/${m.id}`, {method: 'DELETE'}); toast('Material desativado', 'ok'); await carregar(); }
      catch (err) { toast(err.message, 'err'); }
    }
    if (bRe) {
      try { await apiJson(`/materiais/${bRe.dataset.reativar}`, 'PATCH', {ativo: true}); toast('Material reativado', 'ok'); await carregar(); }
      catch (err) { toast(err.message, 'err'); }
    }
  });

  if (params.get('busca')) $('#busca', el).value = params.get('busca');   // vindo da Busca: #/materiais?busca=texto
  if (params.get('criticos')) $('#soCriticos', el).checked = true;           // vindo do Dashboard: #/materiais?criticos=1
  await carregar();
  ajustarPassos();
}
