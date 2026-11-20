import {api, dataHora, esc, fmt, qs, toast, $, STATUS} from '../api.js';

export const titulo = 'Busca';
export const perfis = ['gestor', 'almoxarife', 'engenheiro'];

const TIPOS = {entrada: 'Entrada', saida: 'Saída', ajuste: 'Ajuste', devolucao: 'Devolução'};

export async function montar(el, usuario, params = new URLSearchParams()) {
  el.innerHTML = `<h1 class="pagina-titulo">Busca</h1>
    <section><form id="fBusca" class="linha" style="gap:8px">
        <input id="q" class="grow" type="search" minlength="2" maxlength="100" placeholder="Material, obra, código do pedido, observação${usuario.perfil === 'gestor' ? ', usuário' : ''}…" aria-label="Texto a procurar" autofocus>
        <button type="submit">Pesquisar</button></form>
      <p class="mut" style="margin:6px 0 0">Mínimo de 2 caracteres. Mostra só o que o seu perfil pode ver.</p></section>
    <div id="res"></div>`;

  const grupo = (titulo, itens, cab, linha) => itens.length
    ? `<section><h2>${titulo} <small class="mut">(${itens.length})</small></h2><div class="tw"><table><tr>${cab.map(c => `<th>${c}</th>`).join('')}</tr>${itens.map(linha).join('')}</table></div></section>` : '';

  async function pesquisar(texto) {
    const q = texto.trim();
    if (q.length < 2) return toast('Digite pelo menos 2 caracteres', 'err');
    history.replaceState(null, '', '#/busca' + qs({q}));
    try {
      const d = await api('/busca' + qs({q, limite: 10}));
      $('#res', el).innerHTML = d.total === 0 ? `<section><div class="empty">Nada encontrado para «${esc(d.termo)}».</div></section>` :
        `<p class="mut">${d.total} resultado(s) para «${esc(d.termo)}».</p>` +
        grupo('Materiais', d.materiais, ['Material', 'Estoque', 'Crítico', ''], m => `<tr><td>${esc(m.nome)}</td><td>${fmt(m.estoque)} ${esc(m.unidade)}</td>
          <td>${fmt(m.critico)} ${esc(m.unidade)}</td><td><a class="btnlink" href="${esc(m.rota)}">Abrir</a></td></tr>`) +
        grupo('Obras', d.obras, ['Obra', 'Cidade', 'Andamento', ''], o => `<tr><td>${esc(o.nome)}</td><td>${esc(o.cidade)}</td>
          <td>${o.progresso}% · ${o.status === 'finalizada' ? 'finalizada' : 'em andamento'}</td><td><a class="btnlink" href="${esc(o.rota)}">Pedidos da obra</a></td></tr>`) +
        grupo('Requisições', d.requisicoes, ['Pedido', 'Obra', 'Material', 'Atendido / pedido', 'Status', 'Criado'], r => `<tr>
          <td class="pedido">${r.pedido ? '#' + esc(r.pedido) : '—'}</td><td>${esc(r.obra)}</td><td>${esc(r.material)}</td>
          <td>${fmt(r.atendido)} / ${fmt(r.solicitado)} ${esc(r.unidade)}</td><td><span class="badge s-${esc(r.status)}">${esc(STATUS[r.status] ?? r.status)}</span></td><td>${dataHora(r.criado_em)}</td></tr>`) +
        grupo('Movimentações', d.movimentacoes, ['Quando', 'Material', 'Tipo', 'Quantidade', 'Observação', ''], m => `<tr><td>${dataHora(m.criado_em)}</td>
          <td>${esc(m.material)}</td><td>${esc(TIPOS[m.tipo] ?? m.tipo)}</td><td>${fmt(m.quantidade)} ${esc(m.unidade)}</td><td class="desc">${esc(m.observacao ?? '—')}</td>
          <td><a class="btnlink" href="${esc(m.rota)}">Ver no histórico</a></td></tr>`) +
        grupo('Usuários', d.usuarios, ['Nome', 'E-mail', 'Perfil', 'Situação'], u => `<tr><td>${esc(u.nome)}</td><td>${esc(u.email)}</td><td>${esc(u.perfil)}</td><td>${u.ativo ? 'ativo' : 'desativado'}</td></tr>`);
    } catch (e) { toast(e.message, 'err'); }
  }
  $('#fBusca', el).addEventListener('submit', e => { e.preventDefault(); pesquisar($('#q', el).value); });
  const inicial = params.get('q');
  if (inicial) { $('#q', el).value = inicial; await pesquisar(inicial); }
}
