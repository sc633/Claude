// Tela "Hoje": semana atual, treino planejado do dia e lista de treinos.

import { h } from '../dom.js';
import { levelBadge, sectionTitle } from '../components.js';
import { WORKOUTS, WORKOUTS_BY_ID } from '../../data/workouts.js';
import {
  toKey, addDays, startOfWeek, weekdayIndex, formatLongDate, WEEKDAYS_SHORT,
} from '../../core/dates.js';
import { currentStreak, weekSummary } from '../../core/stats.js';
import { startWorkout } from './player.js';

function weekStrip(state, today) {
  const start = startOfWeek(today);
  const trained = new Set(state.sessions.map((s) => s.date));
  const todayKey = toKey(today);
  return h('ol', { class: 'week-strip', 'aria-label': 'Semana atual' },
    WEEKDAYS_SHORT.map((label, i) => {
      const date = addDays(start, i);
      const key = toKey(date);
      const planned = WORKOUTS_BY_ID[state.settings.plan[i]];
      const done = trained.has(key);
      const cls = ['wk-day', done && 'done', key === todayKey && 'today', key > todayKey && 'future']
        .filter(Boolean).join(' ');
      return h('li', { class: cls, title: planned ? planned.name : 'Descanso' },
        h('span', { class: 'wk-label' }, label),
        h('span', { class: 'wk-dot', 'aria-label': `${date.getDate()}: ${done ? 'treinou' : 'sem treino'}` },
          done ? '✓' : String(date.getDate())),
        h('span', { class: 'wk-plan' }, planned ? planned.short : 'folga'));
    }));
}

function statRow(state, today) {
  const week = weekSummary(state.sessions, today);
  const goal = state.settings.weeklyGoal;
  const streak = currentStreak(state.sessions, today);
  const stat = (value, label) => h('div', { class: 'stat' },
    h('span', { class: 'stat-value' }, value), h('span', { class: 'stat-label' }, label));
  return h('div', { class: 'stats-row' },
    stat(`${week.days.size}/${goal}`, 'dias na meta'),
    stat(String(streak), streak === 1 ? 'dia seguido' : 'dias seguidos'),
    stat(String(week.minutes), 'min na semana'));
}

function workoutMeta(workout) {
  return h('p', { class: 'meta' },
    levelBadge(workout.level), ` ~${workout.minutes} min · ${workout.items.length} exercícios`);
}

function draftCard(ctx, draft) {
  const w = WORKOUTS_BY_ID[draft.workoutId];
  return h('section', { class: 'hero-card' },
    h('p', { class: 'eyebrow' }, 'Treino em andamento'),
    h('h2', { class: 'hero-title' }, w?.name ?? 'Treino'),
    h('button', { class: 'btn btn-primary btn-block', type: 'button', onclick: () => ctx.go('treinar') }, 'Continuar treino'));
}

function todayCard(ctx, state, today) {
  if (state.draft) return draftCard(ctx, state.draft);
  const doneToday = state.sessions.filter((s) => s.date === toKey(today));
  const planned = WORKOUTS_BY_ID[state.settings.plan[weekdayIndex(today)]];
  const done = doneToday.length > 0
    ? h('p', { class: 'done-note' }, `✓ Feito hoje: ${doneToday.map((s) => s.title).join(', ')}`)
    : null;
  if (!planned) {
    return h('section', { class: 'hero-card rest' },
      h('p', { class: 'eyebrow' }, 'Dia de descanso'),
      h('h2', { class: 'hero-title' }, 'Recupere bem'),
      h('p', { class: 'muted' }, 'Descanso também é treino. Se quiser se mexer, faça a mobilidade leve.'),
      done,
      h('button', { class: 'btn btn-ghost btn-block', type: 'button', onclick: () => startWorkout(ctx, 'mobilidade') }, 'Fazer mobilidade (12 min)'));
  }
  return h('section', { class: 'hero-card' },
    h('p', { class: 'eyebrow' }, 'Treino de hoje'),
    h('h2', { class: 'hero-title' }, planned.name),
    h('p', { class: 'muted' }, planned.focus),
    workoutMeta(planned),
    done,
    h('button', { class: 'btn btn-primary btn-block', type: 'button', onclick: () => startWorkout(ctx, planned.id) },
      doneToday.length ? 'Treinar de novo' : 'Começar treino'));
}

export function renderToday(ctx) {
  const state = ctx.store.getState();
  const today = ctx.today();
  return h('div', { class: 'view' },
    h('header', { class: 'page-head' },
      h('p', { class: 'eyebrow' }, formatLongDate(toKey(today))),
      h('h1', { class: 'page-title' }, 'Bora treinar em casa')),
    weekStrip(state, today),
    statRow(state, today),
    todayCard(ctx, state, today),
    h('button', { class: 'btn btn-ghost btn-block', type: 'button', onclick: () => ctx.go('registrar') },
      '+ Registrar outra atividade'),
    sectionTitle('Todos os treinos'),
    h('ul', { class: 'workout-list' },
      WORKOUTS.map((w) => h('li', null,
        h('button', { class: 'workout-item', type: 'button', onclick: () => startWorkout(ctx, w.id) },
          h('span', { class: 'wi-text' },
            h('span', { class: 'wi-name' }, w.name),
            h('span', { class: 'wi-focus' }, w.focus),
            workoutMeta(w)),
          h('span', { class: 'wi-go', 'aria-hidden': 'true' }, '›'))))));
}
