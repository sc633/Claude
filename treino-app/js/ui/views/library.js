// Tela "Exercícios": biblioteca com busca e filtros por grupo, nível, equipamento e animação.

import { h } from '../dom.js';
import { levelBadge, exerciseAnimation, sourceLink, emptyState } from '../components.js';
import { EXERCISES, GROUPS, LEVELS, EQUIPMENT } from '../../data/exercises.js';

const PAGE_SIZE = 40;
const AT_HOME = new Set(['nenhum', 'apoio']);
const filters = {
  query: '', group: 'todos', level: 0, equipment: 'casa', onlyAnimated: false, warmup: false, shown: PAGE_SIZE,
};

const normalize = (text) => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

function equipmentMatches(ex) {
  if (filters.equipment === 'todos') return true;
  if (filters.equipment === 'casa') return AT_HOME.has(ex.equipment);
  return ex.equipment === filters.equipment;
}

function matches(ex) {
  if (filters.group !== 'todos' && ex.group !== filters.group) return false;
  if (filters.level && ex.level !== filters.level) return false;
  if (!equipmentMatches(ex)) return false;
  if (filters.onlyAnimated && !ex.frames) return false;
  if (filters.warmup && !ex.warmup) return false;
  if (!filters.query) return true;
  const q = normalize(filters.query);
  return normalize(ex.name).includes(q) || normalize(ex.en ?? '').includes(q);
}

function exerciseCard(ex) {
  const body = h('div', { class: 'ex-body' });
  const details = h('details', {
    class: 'ex-card',
    ontoggle: () => {
      if (!details.open || body.childElementCount) return;
      body.append(...[
        exerciseAnimation(ex),
        ex.how ? h('p', { class: 'how' }, ex.how) : null,
        ex.tips.length ? h('ul', { class: 'tips' }, ex.tips.map((t) => h('li', null, t))) : null,
        sourceLink(ex),
      ].filter(Boolean));
    },
  },
  h('summary', null,
    ex.frames
      ? h('img', { class: 'ex-thumb', src: ex.frames[0], alt: '', loading: 'lazy', decoding: 'async', width: 64, height: 43 })
      : h('span', { class: 'ex-thumb placeholder', 'aria-hidden': 'true' }, '▶'),
    h('span', { class: 'ex-text' },
      h('span', { class: 'ex-name' }, ex.name),
      h('span', { class: 'meta' }, levelBadge(ex.level),
        ` ${GROUPS[ex.group]} · ${ex.mode === 'time' ? 'por tempo' : 'repetições'}`,
        ex.equipment !== 'nenhum' ? ` · ${EQUIPMENT[ex.equipment]}` : ''))),
  body);
  return h('li', null, details);
}

function chipRow(label, options, current, onPick, extraClass = '') {
  return h('div', { class: `chips ${extraClass}`, role: 'group', 'aria-label': label },
    options.map(([value, text]) => h('button', {
      type: 'button', class: 'chip', 'aria-pressed': String(current === value), onclick: () => onPick(value),
    }, text)));
}

function searchBox(update) {
  const search = h('input', {
    id: 'lib-search', class: 'input', type: 'search', placeholder: 'Buscar: flexão, prancha, squat...',
    value: filters.query, autocomplete: 'off',
  });
  let debounce;
  search.addEventListener('input', () => {
    clearTimeout(debounce);
    debounce = setTimeout(() => {
      update({ query: search.value });
      const again = document.getElementById('lib-search');
      again?.focus();
      again?.setSelectionRange(again.value.length, again.value.length);
    }, 250);
  });
  return [h('label', { class: 'sr-only', for: 'lib-search' }, 'Buscar exercício'), search];
}

export function renderLibrary(ctx) {
  const update = (patch) => { Object.assign(filters, { shown: PAGE_SIZE }, patch); ctx.refresh(); };
  const list = EXERCISES.filter(matches);
  const animatedTotal = EXERCISES.filter((e) => e.frames).length;
  const toggle = (key, text) => h('button', {
    type: 'button', class: 'chip', 'aria-pressed': String(filters[key]), onclick: () => update({ [key]: !filters[key] }),
  }, text);

  return h('div', { class: 'view' },
    h('header', { class: 'page-head' },
      h('p', { class: 'eyebrow' }, `${EXERCISES.length} exercícios · ${animatedTotal} com animação`),
      h('h1', { class: 'page-title' }, 'Exercícios')),
    searchBox(update),
    chipRow('Equipamento', [['casa', 'Em casa'], ['nenhum', 'Sem nada'], ['barra', 'Barra fixa'], ['paralelas', 'Paralelas'], ['todos', 'Todos']],
      filters.equipment, (v) => update({ equipment: v })),
    chipRow('Grupo', [['todos', 'Todos os grupos'], ...Object.entries(GROUPS)], filters.group, (v) => update({ group: v }), 'scroll-x'),
    chipRow('Nível', [[0, 'Qualquer nível'], ...Object.entries(LEVELS).map(([k, v]) => [Number(k), v])],
      filters.level, (v) => update({ level: v }), 'scroll-x'),
    h('div', { class: 'chips' }, toggle('onlyAnimated', 'Só com animação'), toggle('warmup', 'Aquecimento')),
    h('p', { class: 'muted small' }, `${list.length} encontrados. Toque para ver a animação ou o vídeo. Comece pela versão mais fácil e avance quando fizer todas as séries com boa forma.`),
    list.length
      ? h('ul', { class: 'ex-list' }, list.slice(0, filters.shown).map(exerciseCard))
      : emptyState('Nenhum exercício com esses filtros', 'Tente outra busca ou escolha "Todos".'),
    list.length > filters.shown
      ? h('button', { class: 'btn btn-ghost btn-block', type: 'button', onclick: () => { filters.shown += PAGE_SIZE; ctx.refresh(); } },
        `Mostrar mais (${list.length - filters.shown} restantes)`)
      : null,
    h('p', { class: 'muted small' },
      'Lista baseada na biblioteca pública do SmartWorkout (os vídeos ficam no site deles). Fotos das animações: Free Exercise DB, domínio público.'));
}
