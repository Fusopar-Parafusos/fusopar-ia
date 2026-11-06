/* =====================================================================
 * fusopar-tema.js  -  Fusopar Vision / Logistica
 * Seletor de tema do padrao de design dos paineis (v2, 02/10/2026 -- secao 5 e anexos A.2/A.3):
 * tres temas, classe no <html>:  Claro = .light-mode  ·  Escuro = nenhuma  ·  Fusopar = .tema-fusopar
 *
 * Carregar SINCRONO no <head>, ANTES do CSS: a primeira parte aplica o tema salvo antes da pagina
 * pintar (sem "nascer clara e escurecer"). A segunda parte (seletor dentro de Configuracoes) roda
 * no DOMContentLoaded.
 *
 * Migracao: ate' 10/2026 o painel guardava 'fusoTheme' = 'light'|'dark' e marcava body.light-mode.
 * Quem ja tinha escolha continua com ela; e as paginas que ainda nao migraram (fase 2 do redesign)
 * continuam lendo 'fusoTheme' -- por isso ele e' gravado junto (Fusopar conta como escuro la').
 * TV (?tv=1 ou /tv): sem escolha salva, fica no Escuro -- nao segue o sistema operacional da TV.
 * ===================================================================== */
(function () {
  'use strict';
  var raiz = document.documentElement;
  var CHAVE = 'tema';

  function ler(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function gravar(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* bloqueado: vale so' nesta visita */ } }

  var tema = ler(CHAVE);
  if (tema !== 'claro' && tema !== 'escuro' && tema !== 'fusopar') {
    var antigo = ler('fusoTheme');
    var tv = new URLSearchParams(location.search).get('tv') === '1' || /\/tv$/.test(location.pathname);
    if (antigo === 'light') tema = 'claro';
    else if (antigo === 'dark' || tv) tema = 'escuro';
    else tema = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'escuro' : 'claro';
  }
  raiz.classList.toggle('light-mode', tema === 'claro');
  raiz.classList.toggle('tema-fusopar', tema === 'fusopar');

  function temaAtual() {
    if (raiz.classList.contains('light-mode')) return 'claro';
    if (raiz.classList.contains('tema-fusopar')) return 'fusopar';
    return 'escuro';
  }

  function aplicar(t) {
    raiz.classList.toggle('light-mode', t === 'claro');
    raiz.classList.toggle('tema-fusopar', t === 'fusopar');
    gravar(CHAVE, t);
    gravar('fusoTheme', t === 'claro' ? 'light' : 'dark');
    marcar();
    document.dispatchEvent(new CustomEvent('tema-mudou', { detail: { tema: t } }));
  }

  var timer = null;
  function trocar(t) {
    if (t === temaAtual()) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { aplicar(t); return; }
    if (document.startViewTransition) { document.startViewTransition(function () { aplicar(t); }); return; }
    if (timer) clearTimeout(timer);
    raiz.classList.add('tema-trocando');
    aplicar(t);
    timer = setTimeout(function () { raiz.classList.remove('tema-trocando'); timer = null; }, 220);
  }

  function marcar() {
    var atual = temaAtual();
    Array.prototype.forEach.call(document.querySelectorAll('.seletor-tema [data-tema]'), function (b) {
      var ativo = b.dataset.tema === atual;
      b.setAttribute('aria-checked', String(ativo));
      b.tabIndex = ativo ? 0 : -1;
    });
  }

  /* Atalho "Configurar TV" dentro de Configuracoes (pedido de 16/10/2026: a tela painel-tv.html
     nao fica no menu lateral, so' aqui). Inserido por este script para valer em todas as telas
     sem repetir o HTML em cada uma. */
  var ICO_TV = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" ' +
    'stroke-linejoin="round" aria-hidden="true"><rect x="2" y="4" width="20" height="13" rx="2"/><path d="M8 21h8M12 17v4"/></svg>';
  function atalhoTv(painel) {
    if (painel.querySelector('.cfg-tv')) return;
    var aqui = /painel-tv\.html$/.test(location.pathname);
    var rot = document.createElement('p');
    rot.className = 'cfg-rot'; rot.textContent = 'TV';
    var a = document.createElement('a');
    a.className = 'btn cfg-tv'; a.href = 'painel-tv.html';
    a.innerHTML = ICO_TV + '<span>Configurar TV</span>';
    if (aqui) a.setAttribute('aria-current', 'page');
    painel.appendChild(rot); painel.appendChild(a);
  }

  /* Menu "Configuracoes" (engrenagem na barra superior): abre/fecha o painel com o seletor. */
  function ligarConfig() {
    Array.prototype.forEach.call(document.querySelectorAll('.cfg'), function (cfg) {
      var btn = cfg.querySelector('.cfg-btn'), painel = cfg.querySelector('.cfg-painel');
      if (!btn || !painel) return;
      atalhoTv(painel);
      function fechar() { painel.hidden = true; btn.setAttribute('aria-expanded', 'false'); }
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        var abrir = painel.hidden;
        painel.hidden = !abrir;
        btn.setAttribute('aria-expanded', String(abrir));
        if (abrir) { var m = painel.querySelector('[aria-checked="true"]'); if (m) m.focus(); }
      });
      painel.addEventListener('click', function (e) { e.stopPropagation(); });
      document.addEventListener('click', fechar);
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !painel.hidden) { fechar(); btn.focus(); } });
    });

    Array.prototype.forEach.call(document.querySelectorAll('.seletor-tema'), function (grupo) {
      var opcoes = Array.prototype.slice.call(grupo.querySelectorAll('[data-tema]'));
      opcoes.forEach(function (b, i) {
        b.addEventListener('click', function () { trocar(b.dataset.tema); });
        b.addEventListener('keydown', function (e) {
          var passo = (e.key === 'ArrowRight' || e.key === 'ArrowDown') ? 1
                    : (e.key === 'ArrowLeft' || e.key === 'ArrowUp') ? -1 : 0;
          if (!passo) return;
          e.preventDefault();
          var prox = opcoes[(i + passo + opcoes.length) % opcoes.length];
          prox.focus();
          trocar(prox.dataset.tema);
        });
      });
    });
    marcar();
  }

  /* Voltar (<-) e Inicio (casinha) a esquerda do titulo de cada tela (pedido de 16/10/2026: so'
     dava pra sair pela casinha do menu lateral). Inserido aqui pra valer nas 26 telas de uma vez.
     Voltar = tela anterior do historico, se ela for DESTE painel; senao sobe um nivel da trilha
     (o ultimo link do "Inicio / ... / Tela") -- link aberto direto/aba nova nao fica sem saida.
     Nao entra no Inicio (nao ha' pra onde voltar) nem no modo TV (o titulo inteiro some la'). */
  var ICO_VOLTAR = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" ' +
    'stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5"/><path d="M12 19l-7-7 7-7"/></svg>';
  var ICO_CASA = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" ' +
    'stroke-linejoin="round" aria-hidden="true"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M10 21v-6h4v6"/></svg>';
  function navegacaoDaTela() {
    var cab = document.querySelector('.cabecalho-tela');
    if (!cab || cab.querySelector('.tela-nav')) return;
    if (/(^|\/)(index\.html)?$/.test(location.pathname)) return;     // o proprio Inicio
    var links = document.querySelectorAll('.trilha a[href]');
    var pai = links.length ? links[links.length - 1].getAttribute('href') : 'index.html';
    var nav = document.createElement('div');
    nav.className = 'tela-nav';
    nav.innerHTML =
      '<button type="button" class="btn btn-ico-q" data-voltar title="Voltar para a tela anterior" aria-label="Voltar para a tela anterior">' + ICO_VOLTAR + '</button>' +
      '<a class="btn btn-ico-q" href="index.html" title="Ir para a tela inicial" aria-label="Ir para a tela inicial">' + ICO_CASA + '</a>';
    nav.querySelector('[data-voltar]').addEventListener('click', function () {
      var mesmoPainel = false;
      try {
        var ref = document.referrer ? new URL(document.referrer) : null;
        mesmoPainel = !!ref && ref.origin === location.origin &&
          ref.pathname.replace(/[^/]*$/, '') === location.pathname.replace(/[^/]*$/, '') && ref.href !== location.href;
      } catch (e) { /* referrer invalido: usa o pai */ }
      if (mesmoPainel && history.length > 1) history.back();
      else location.href = pai;
    });
    cab.insertBefore(nav, cab.firstChild);
  }

  function iniciar() { ligarConfig(); navegacaoDaTela(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else iniciar();

  window.fusoTema = { atual: temaAtual, trocar: trocar };
})();
