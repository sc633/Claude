// Ponto de entrada: cria o store, roteia pelas abas (hash) e monta a navegação inferior.

import { h } from './ui/dom.js';
import { createStore, createMemoryStorage } from './core/store.js';
import { renderToday } from './ui/views/today.js';
import { renderPlayer } from './ui/views/player.js';
import { renderCalendar } from './ui/views/calendar.js';
import { renderLog } from './ui/views/log.js';
import { renderLibrary } from './ui/views/library.js';
import { renderProgress } from './ui/views/progress.js';

const ROUTES = {
  hoje: renderToday,
  treinar: renderPlayer,
  registrar: renderLog,
  calendario: renderCalendar,
  exercicios: renderLibrary,
  progresso: renderProgress,
};
const DEFAULT_ROUTE = 'hoje';

const NAV = [
  { route: 'hoje', label: 'Hoje', icon: 'M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z' },
  { route: 'calendario', label: 'Calendário', icon: 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4' },
  { route: 'registrar', label: 'Registrar', icon: 'M12 5v14M5 12h14', primary: true },
  { route: 'exercicios', label: 'Exercícios', icon: 'M2 12h3M19 12h3M5 8v8M19 8v8M8 6v12M16 6v12M8 12h8' },
  { route: 'progresso', label: 'Progresso', icon: 'M4 20V10M10 20V4M16 20v-7M22 20H2' },
];

function pickStorage() {
  try {
    const probe = '__treino_probe__';
    window.localStorage.setItem(probe, '1');
    window.localStorage.removeItem(probe);
    return window.localStorage;
  } catch {
    return createMemoryStorage();
  }
}

function navIcon(path) {
  const ns = 'http://www.w3.org/2000/svg';
  const svgEl = document.createElementNS(ns, 'svg');
  svgEl.setAttribute('viewBox', '0 0 24 24');
  svgEl.setAttribute('aria-hidden', 'true');
  const p = document.createElementNS(ns, 'path');
  p.setAttribute('d', path);
  svgEl.append(p);
  return svgEl;
}

export function startApp(root) {
  const store = createStore(pickStorage());
  const main = h('main', { class: 'main', id: 'conteudo' });
  const nav = h('nav', { class: 'tabbar', 'aria-label': 'Navegação principal' });
  root.replaceChildren(main, nav);

  let current = null;
  let params = {};

  const ctx = {
    store,
    today: () => new Date(),
    get params() { return params; },
    go(route, nextParams = {}) {
      params = nextParams;
      if (location.hash === `#${route}`) render();
      else location.hash = route;
    },
    refresh: () => render({ keepScroll: true }),
  };

  function renderNav(route) {
    nav.replaceChildren(...NAV.map((item) => h('a', {
      href: `#${item.route}`,
      class: `tab${item.primary ? ' tab-primary' : ''}`,
      'aria-current': item.route === route ? 'page' : undefined,
      onclick: () => { params = {}; },
    }, navIcon(item.icon), h('span', null, item.label))));
  }

  function render({ keepScroll = false } = {}) {
    const route = location.hash.slice(1);
    const name = Object.hasOwn(ROUTES, route) ? route : DEFAULT_ROUTE;
    const scroll = window.scrollY;
    current?.destroy?.();
    let result;
    try {
      result = ROUTES[name](ctx);
    } catch (error) {
      console.error(error);
      result = h('div', { class: 'view' }, h('p', { class: 'form-error' }, 'Algo deu errado nesta tela. Volte para Hoje e tente de novo.'));
    }
    current = result instanceof Node ? { el: result } : result;
    main.replaceChildren(current.el);
    renderNav(name);
    document.body.dataset.route = name;
    window.scrollTo(0, keepScroll ? scroll : 0);
  }

  window.addEventListener('hashchange', () => render());
  render();
}
