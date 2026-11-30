// Tela "Calendário": mês com dias treinados coloridos pela carga e detalhe do dia.

import { h, toast, confirmButton } from '../dom.js';
import { rpeChip, emptyState } from '../components.js';
import { EXERCISES_BY_ID, formatTarget } from '../../data/exercises.js';
import { WORKOUTS_BY_ID } from '../../data/workouts.js';
import { ACTIVITY_TYPES } from '../../core/store.js';
import {
  toKey, fromKey, monthGrid, formatLongDate, weekdayIndex, MONTHS, WEEKDAYS_SHORT,
} from '../../core/dates.js';
import { groupByDay, loadLevel } from '../../core/stats.js';

const LEVEL_NAMES = ['Sem treino', 'Leve', 'Moderado', 'Forte', 'Muito forte'];

// Mantém mês e dia escolhidos entre re-renderizações.
const view = { year: null, month: null, selected: null };

function sessionCard(ctx, session) {
  const exercises = session.exercises
    .map((it) => {
      const ex = EXERCISES_BY_ID[it.exerciseId];
      const done = it.sets.filter((s) => s.done);
      if (!ex || done.length === 0) return null;
      return h('li', null,
        h('span', null, ex.name),
        h('span', { class: 'muted' }, done.map((s) => formatTarget(ex, s.value)).join(' · ')));
    })
    .filter(Boolean);
  return h('article', { class: 'session-card' },
    h('div', { class: 'sc-head' },
      h('div', null,
        h('h3', { class: 'sc-title' }, session.title),
        h('p', { class: 'meta' }, `${ACTIVITY_TYPES[session.type]} · ${session.durationMin} min · carga ${session.durationMin * session.rpe}`)),
      rpeChip(session.rpe)),
    exercises.length ? h('ul', { class: 'sc-exercises' }, exercises) : null,
    session.notes ? h('p', { class: 'sc-notes' }, session.notes) : null,
    h('div', { class: 'sc-actions' },
      confirmButton('Excluir', 'Toque de novo para excluir', () => {
        ctx.store.deleteSession(session.id);
        toast('Registro excluído');
        ctx.refresh();
      })));
}

function dayDetail(ctx, key, byDay) {
  const state = ctx.store.getState();
  const info = byDay.get(key);
  const isFuture = key > toKey(ctx.today());
  const planned = WORKOUTS_BY_ID[state.settings.plan[weekdayIndex(fromKey(key))]];
  let body;
  if (info) body = info.sessions.map((s) => sessionCard(ctx, s));
  else if (isFuture) body = emptyState(planned ? `Planejado: ${planned.name}` : 'Dia de descanso no plano', 'Dias futuros mostram o que está no seu plano semanal.');
  else body = emptyState('Nenhum treino registrado', planned ? `O plano era: ${planned.name}.` : 'Era dia de descanso no plano.');
  return h('section', { class: 'day-detail', 'aria-live': 'polite' },
    h('h2', { class: 'section-title' }, formatLongDate(key)),
    body,
    isFuture ? null : h('button', { class: 'btn btn-ghost btn-block', type: 'button', onclick: () => ctx.go('registrar', { date: key }) },
      '+ Registrar treino neste dia'));
}

function monthSummary(sessions, year, month) {
  const prefix = `${year}-${String(month + 1).padStart(2, '0')}`;
  const inMonth = sessions.filter((s) => s.date.startsWith(prefix));
  const days = new Set(inMonth.map((s) => s.date)).size;
  const minutes = inMonth.reduce((a, s) => a + s.durationMin, 0);
  const item = (v, l) => h('div', { class: 'stat' }, h('span', { class: 'stat-value' }, String(v)), h('span', { class: 'stat-label' }, l));
  return h('div', { class: 'stats-row' }, item(days, 'dias treinados'), item(inMonth.length, 'sessões'), item(minutes, 'minutos'));
}

function cellLabel(cell, info) {
  if (!info) return `${cell.day}, sem treino`;
  const titles = info.sessions.map((s) => s.title).join(', ');
  return `${cell.day}: ${titles}. ${info.minutes} min, esforço máx ${info.maxRpe}/10, ${LEVEL_NAMES[loadLevel(info.load)]}`;
}

export function renderCalendar(ctx) {
  const state = ctx.store.getState();
  const today = ctx.today();
  const todayKey = toKey(today);
  if (view.year === null) { view.year = today.getFullYear(); view.month = today.getMonth(); }
  view.selected ??= todayKey;
  const byDay = groupByDay(state.sessions);

  const shiftMonth = (delta) => {
    const d = new Date(view.year, view.month + delta, 1);
    view.year = d.getFullYear();
    view.month = d.getMonth();
    ctx.refresh();
  };

  const grid = h('div', { class: 'cal-grid', role: 'grid', 'aria-label': `${MONTHS[view.month]} de ${view.year}` },
    WEEKDAYS_SHORT.map((d) => h('span', { class: 'cal-wd', role: 'columnheader' }, d)),
    monthGrid(view.year, view.month).flat().map((cell) => {
      const info = byDay.get(cell.key);
      const level = info ? Math.max(1, loadLevel(info.load)) : 0;
      const cls = ['cal-day', `heat-${level}`, !cell.inMonth && 'out', cell.key === todayKey && 'today',
        cell.key === view.selected && 'selected', cell.key > todayKey && 'future'].filter(Boolean).join(' ');
      return h('button', {
        class: cls, type: 'button', role: 'gridcell', title: cellLabel(cell, info), 'aria-label': cellLabel(cell, info),
        'aria-selected': String(cell.key === view.selected),
        onclick: () => { view.selected = cell.key; ctx.refresh(); },
      },
      h('span', { class: 'cal-num' }, String(cell.day)),
      info ? h('span', { class: 'cal-count' }, info.count > 1 ? `${info.count}×` : '✓') : null);
    }));

  return h('div', { class: 'view' },
    h('header', { class: 'page-head' },
      h('p', { class: 'eyebrow' }, 'Seu histórico'),
      h('h1', { class: 'page-title' }, 'Calendário')),
    h('div', { class: 'cal-nav' },
      h('button', { class: 'icon-btn', type: 'button', 'aria-label': 'Mês anterior', onclick: () => shiftMonth(-1) }, '‹'),
      h('h2', { class: 'cal-month' }, `${MONTHS[view.month]} ${view.year}`),
      h('button', { class: 'icon-btn', type: 'button', 'aria-label': 'Próximo mês', onclick: () => shiftMonth(1) }, '›')),
    grid,
    h('div', { class: 'cal-legend', 'aria-label': 'Legenda da carga do dia' },
      h('span', { class: 'muted small' }, 'Carga do dia (min × esforço):'),
      LEVEL_NAMES.map((name, i) => h('span', { class: 'legend-item' }, h('span', { class: `swatch heat-${i}` }), name))),
    monthSummary(state.sessions, view.year, view.month),
    dayDetail(ctx, view.selected, byDay));
}
