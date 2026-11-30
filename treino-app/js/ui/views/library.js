// Tela "Exercícios": biblioteca de calistenia com filtros por grupo e nível.

import { h } from '../dom.js';
import { levelBadge } from '../components.js';
import { EXERCISES, GROUPS, LEVELS } from '../../data/exercises.js';

const filters = { group: 'todos', level: 0 };

function exerciseCard(ex) {
  return h('li', null,
    h('details', { class: 'ex-card' },
      h('summary', null,
        h('span', { class: 'ex-name' }, ex.name),
        h('span', { class: 'meta' }, levelBadge(ex.level), ` ${GROUPS[ex.group]} · ${ex.mode === 'time' ? 'por tempo' : 'repetições'}`)),
      h('p', { class: 'how' }, ex.how),
      ex.tips.length ? h('ul', { class: 'tips' }, ex.tips.map((t) => h('li', null, t))) : null));
}

export function renderLibrary(ctx) {
  const chip = (label, active, onclick) => h('button', {
    type: 'button', class: 'chip', 'aria-pressed': String(active), onclick,
  }, label);
  const list = EXERCISES.filter((e) => (filters.group === 'todos' || e.group === filters.group)
    && (!filters.level || e.level === filters.level));

  return h('div', { class: 'view' },
    h('header', { class: 'page-head' },
      h('p', { class: 'eyebrow' }, `${EXERCISES.length} exercícios sem equipamento`),
      h('h1', { class: 'page-title' }, 'Exercícios')),
    h('div', { class: 'chips scroll-x', 'aria-label': 'Filtrar por grupo' },
      chip('Todos', filters.group === 'todos', () => { filters.group = 'todos'; ctx.refresh(); }),
      Object.entries(GROUPS).map(([id, label]) => chip(label, filters.group === id, () => { filters.group = id; ctx.refresh(); }))),
    h('div', { class: 'chips', 'aria-label': 'Filtrar por nível' },
      chip('Qualquer nível', !filters.level, () => { filters.level = 0; ctx.refresh(); }),
      Object.entries(LEVELS).map(([lvl, label]) => chip(label, filters.level === Number(lvl), () => { filters.level = Number(lvl); ctx.refresh(); }))),
    h('p', { class: 'muted small' }, 'Toque em um exercício para ver como fazer. Na dúvida, comece pela versão mais fácil e progrida quando fizer todas as séries com boa forma.'),
    h('ul', { class: 'ex-list' }, list.map(exerciseCard)));
}
