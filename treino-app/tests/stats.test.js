import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  sessionLoad, groupByDay, currentStreak, bestStreak, weekSummary,
  weeklyHistory, muscleGroupShare, loadLevel, totals,
} from '../js/core/stats.js';

const s = (date, durationMin = 30, rpe = 5, exercises = []) => ({
  id: `${date}-${durationMin}-${rpe}`, date, durationMin, rpe, exercises,
});
const today = new Date(2026, 10, 30); // segunda, 30/11/2026

test('sessionLoad calcula a carga interna (minutos × esforço)', () => {
  assert.equal(sessionLoad(s('2026-11-30', 40, 6)), 240);
});

test('groupByDay soma sessões do mesmo dia', () => {
  const map = groupByDay([s('2026-11-30', 20, 4), s('2026-11-30', 10, 8)]);
  const day = map.get('2026-11-30');
  assert.equal(day.count, 2);
  assert.equal(day.minutes, 30);
  assert.equal(day.load, 160);
  assert.equal(day.maxRpe, 8);
});

test('currentStreak conta dias seguidos terminando hoje', () => {
  const sessions = [s('2026-11-30'), s('2026-11-29'), s('2026-11-28'), s('2026-11-26')];
  assert.equal(currentStreak(sessions, today), 3);
});

test('currentStreak continua valendo se o último treino foi ontem', () => {
  assert.equal(currentStreak([s('2026-11-29'), s('2026-11-28')], today), 2);
});

test('currentStreak zera quando o último treino foi anteontem ou antes', () => {
  assert.equal(currentStreak([s('2026-11-28')], today), 0);
  assert.equal(currentStreak([], today), 0);
});

test('bestStreak encontra a maior sequência do histórico', () => {
  const sessions = ['2026-11-01', '2026-11-02', '2026-11-03', '2026-11-10', '2026-11-11'].map((d) => s(d));
  assert.equal(bestStreak(sessions), 3);
  assert.equal(bestStreak([]), 0);
});

test('weekSummary considera só a semana atual (seg a dom)', () => {
  const sessions = [s('2026-11-30', 30, 5), s('2026-11-29', 60, 5), s('2026-12-06', 15, 5)];
  const week = weekSummary(sessions, today);
  assert.equal(week.count, 2);
  assert.equal(week.minutes, 45);
  assert.deepEqual([...week.days].sort(), ['2026-11-30', '2026-12-06']);
});

test('weeklyHistory devolve N semanas da mais antiga para a atual', () => {
  const hist = weeklyHistory([s('2026-11-30'), s('2026-11-24'), s('2026-11-23')], today, 3);
  assert.equal(hist.length, 3);
  assert.deepEqual(hist.map((w) => w.weekStart), ['2026-11-16', '2026-11-23', '2026-11-30']);
  assert.deepEqual(hist.map((w) => w.count), [0, 2, 1]);
});

test('muscleGroupShare conta séries feitas por grupo nos últimos dias', () => {
  const byId = { agachamento: { group: 'pernas' }, flexao: { group: 'peito' } };
  const sessions = [
    s('2026-11-30', 30, 5, [
      { exerciseId: 'agachamento', sets: [{ value: 10, done: true }, { value: 10, done: true }] },
      { exerciseId: 'flexao', sets: [{ value: 8, done: true }, { value: 8, done: false }] },
      { exerciseId: 'inexistente', sets: [{ value: 8, done: true }] },
    ]),
    s('2026-09-01', 30, 5, [{ exerciseId: 'flexao', sets: [{ value: 8, done: true }] }]),
  ];
  const share = muscleGroupShare(sessions, byId, today, 30);
  assert.deepEqual(share.map((g) => [g.group, g.sets]), [['pernas', 2], ['peito', 1]]);
  assert.equal(Math.round(share[0].pct), 67);
});

test('loadLevel mapeia carga em 5 níveis para o calendário', () => {
  assert.deepEqual([0, 80, 200, 400, 900].map(loadLevel), [0, 1, 2, 3, 4]);
});

test('totals soma sessões, minutos e dias distintos', () => {
  const t = totals([s('2026-11-30', 20), s('2026-11-30', 10), s('2026-11-01', 30)]);
  assert.deepEqual(t, { sessions: 3, minutes: 60, days: 2 });
});
