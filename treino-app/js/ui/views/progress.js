// Tela "Progresso": números gerais, gráfico semanal, grupos trabalhados, plano e backup.

import { h, svg, toast, copyText } from '../dom.js';
import { sectionTitle, emptyState } from '../components.js';
import { EXERCISES_BY_ID, GROUPS } from '../../data/exercises.js';
import { WORKOUTS } from '../../data/workouts.js';
import { fromKey, toKey, addDays, WEEKDAYS_LONG } from '../../core/dates.js';
import {
  currentStreak, bestStreak, totals, weeklyHistory, muscleGroupShare,
} from '../../core/stats.js';

const WEEKS_SHOWN = 8;
const CHART = { w: 340, h: 170, top: 14, bottom: 26, left: 24, right: 8 };

function tiles(state, today) {
  const t = totals(state.sessions);
  const tile = (value, label) => h('div', { class: 'stat' }, h('span', { class: 'stat-value' }, value), h('span', { class: 'stat-label' }, label));
  return h('div', { class: 'stats-grid' },
    tile(String(currentStreak(state.sessions, today)), 'sequência atual (dias)'),
    tile(String(bestStreak(state.sessions)), 'melhor sequência'),
    tile(String(t.days), 'dias treinados'),
    tile((t.minutes / 60).toFixed(1).replace('.', ','), 'horas no total'));
}

function weeklyChart(state, today) {
  const hist = weeklyHistory(state.sessions, today, WEEKS_SHOWN).map((w) => ({
    ...w, days: new Set(state.sessions.filter((s) => s.date >= w.weekStart && s.date < nextWeek(w.weekStart)).map((s) => s.date)).size,
  }));
  const goal = state.settings.weeklyGoal;
  const maxY = Math.max(goal, ...hist.map((w) => w.days), 1);
  const plotH = CHART.h - CHART.top - CHART.bottom;
  const plotW = CHART.w - CHART.left - CHART.right;
  const slot = plotW / hist.length;
  const barW = Math.min(26, slot - 10);
  const y = (v) => CHART.top + plotH - (v / maxY) * plotH;
  const tooltip = h('p', { class: 'chart-tip', 'aria-live': 'polite' }, 'Toque numa barra para ver a semana.');
  const ticks = [0, goal, maxY].filter((v, i, a) => a.indexOf(v) === i);

  const chart = svg('svg', { viewBox: `0 0 ${CHART.w} ${CHART.h}`, class: 'chart', role: 'img', 'aria-label': 'Dias treinados por semana nas últimas 8 semanas' },
    ticks.map((v) => [
      svg('line', { x1: CHART.left, x2: CHART.w - CHART.right, y1: y(v), y2: y(v), class: v === goal ? 'goal-line' : 'grid-line' }),
      svg('text', { x: CHART.left - 6, y: y(v) + 4, class: 'axis-text', 'text-anchor': 'end' }, String(v)),
    ]),
    hist.map((w, i) => {
      const x = CHART.left + i * slot + (slot - barW) / 2;
      const d = fromKey(w.weekStart);
      const label = `${d.getDate()}/${d.getMonth() + 1}`;
      const height = Math.max(0, CHART.top + plotH - y(w.days));
      const text = `Semana de ${label}: ${w.days} dia(s), ${w.count} sessão(ões), ${w.minutes} min, carga ${w.load}`;
      return svg('g', { class: 'bar-group', tabindex: 0, onclick: () => { tooltip.textContent = text; }, onfocus: () => { tooltip.textContent = text; }, onmouseenter: () => { tooltip.textContent = text; } },
        svg('title', null, text),
        svg('rect', { x: CHART.left + i * slot, y: CHART.top, width: slot, height: plotH, class: 'hit' }),
        w.days > 0 ? svg('path', { d: roundedTop(x, y(w.days), barW, height, 4), class: `bar${i === hist.length - 1 ? ' current' : ''}` }) : null,
        svg('text', { x: x + barW / 2, y: CHART.h - 8, class: 'axis-text', 'text-anchor': 'middle' }, label));
    }));

  return h('section', { class: 'card' },
    h('h3', { class: 'card-title' }, 'Dias treinados por semana'),
    h('p', { class: 'muted small' }, `Linha tracejada = sua meta (${goal} dias).`),
    h('div', { class: 'chart-wrap' }, chart),
    tooltip);
}

const nextWeek = (key) => toKey(addDays(fromKey(key), 7));

function roundedTop(x, top, w, height, r) {
  const rr = Math.min(r, height, w / 2);
  const bottom = top + height;
  return `M${x},${bottom} V${top + rr} Q${x},${top} ${x + rr},${top} H${x + w - rr} Q${x + w},${top} ${x + w},${top + rr} V${bottom} Z`;
}

function groupBars(state, today) {
  const share = muscleGroupShare(state.sessions, EXERCISES_BY_ID, today, 30);
  const body = share.length === 0
    ? emptyState('Ainda sem séries registradas', 'Faça um treino guiado ou registre exercícios para ver o equilíbrio do corpo.')
    : h('ul', { class: 'hbars' }, share.map((g) => h('li', { class: 'hbar', title: `${g.sets} séries` },
      h('span', { class: 'hbar-label' }, GROUPS[g.group]),
      h('span', { class: 'hbar-track' }, h('span', { class: 'hbar-fill', style: { width: `${Math.max(4, g.pct)}%` } })),
      h('span', { class: 'hbar-value' }, `${g.sets}`))));
  return h('section', { class: 'card' },
    h('h3', { class: 'card-title' }, 'Séries por grupo (últimos 30 dias)'),
    body);
}

function settingsCard(ctx) {
  const { settings } = ctx.store.getState();
  const goal = h('select', { id: 'set-goal', class: 'input', onchange: (e) => {
    ctx.store.updateSettings({ weeklyGoal: Number(e.target.value) });
    toast('Meta atualizada');
    ctx.refresh();
  } }, [1, 2, 3, 4, 5, 6, 7].map((n) => h('option', { value: n, selected: n === settings.weeklyGoal }, `${n} dia(s) por semana`)));

  const planRows = WEEKDAYS_LONG.map((day, i) => h('label', { class: 'plan-row', for: `plan-${i}` },
    h('span', null, day),
    h('select', { id: `plan-${i}`, class: 'input', onchange: (e) => {
      const plan = settings.plan.map((p, j) => (j === i ? (e.target.value || null) : p));
      ctx.store.updateSettings({ plan });
      toast('Plano atualizado');
    } },
    h('option', { value: '', selected: !settings.plan[i] }, 'Descanso'),
    WORKOUTS.map((w) => h('option', { value: w.id, selected: settings.plan[i] === w.id }, w.name)))));

  return h('section', { class: 'card' },
    h('h3', { class: 'card-title' }, 'Meta e plano da semana'),
    h('label', { class: 'field', for: 'set-goal' }, h('span', null, 'Meta semanal'), goal),
    h('div', { class: 'plan-list' }, planRows));
}

function backupCard(ctx) {
  const area = h('textarea', { id: 'backup-area', class: 'input mono', rows: 4, placeholder: 'Cole aqui um backup para restaurar' });
  const error = h('p', { class: 'form-error', role: 'alert' });
  return h('section', { class: 'card' },
    h('h3', { class: 'card-title' }, 'Backup dos seus dados'),
    h('p', { class: 'muted small' }, 'Os dados ficam só neste aparelho/navegador. Copie o backup e guarde (ex.: mande para você mesmo) para não perder o histórico.'),
    h('div', { class: 'btn-row' },
      h('button', { class: 'btn btn-ghost', type: 'button', onclick: async () => {
        const ok = await copyText(ctx.store.exportJSON(), area);
        toast(ok ? 'Backup copiado' : 'Selecione e copie o texto abaixo');
      } }, 'Copiar backup'),
      h('button', { class: 'btn btn-ghost', type: 'button', onclick: () => {
        try {
          ctx.store.importJSON(area.value);
          toast('Backup restaurado');
          ctx.refresh();
        } catch (err) { error.textContent = err.message; }
      } }, 'Restaurar backup')),
    h('label', { class: 'sr-only', for: 'backup-area' }, 'Texto do backup'),
    area,
    error);
}

export function renderProgress(ctx) {
  const state = ctx.store.getState();
  const today = ctx.today();
  return h('div', { class: 'view' },
    h('header', { class: 'page-head' },
      h('p', { class: 'eyebrow' }, 'Sua evolução'),
      h('h1', { class: 'page-title' }, 'Progresso')),
    tiles(state, today),
    weeklyChart(state, today),
    groupBars(state, today),
    sectionTitle('Ajustes'),
    settingsCard(ctx),
    backupCard(ctx));
}
