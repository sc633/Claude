import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import {
  EXERCISES, EXERCISES_BY_ID, GROUPS, LEVELS, EQUIPMENT,
} from '../js/data/exercises.js';
import { WORKOUTS, WORKOUTS_BY_ID } from '../js/data/workouts.js';
import { DEFAULT_PLAN } from '../js/core/store.js';

test('ids de exercícios são únicos e com grupo, nível e modo válidos', () => {
  assert.equal(new Set(EXERCISES.map((e) => e.id)).size, EXERCISES.length);
  for (const e of EXERCISES) {
    assert.ok(GROUPS[e.group], `${e.id}: grupo`);
    assert.ok(LEVELS[e.level], `${e.id}: nível`);
    assert.ok(['reps', 'time'].includes(e.mode), `${e.id}: modo`);
  }
});

test('todo exercício tem equipamento conhecido e link https do SmartWorkout quando importado', () => {
  for (const e of EXERCISES) {
    assert.ok(EQUIPMENT[e.equipment], `${e.id}: equipamento`);
    if (e.id.startsWith('sw-')) assert.match(e.source, /^https:\/\/smartworkout\.app\/pt\//, e.id);
  }
  assert.ok(EXERCISES.length > 300, 'biblioteca importada');
});

test('toda animação aponta para dois quadros que existem em media/', () => {
  const withFrames = EXERCISES.filter((e) => e.frames);
  assert.ok(withFrames.length >= 80);
  for (const e of withFrames) {
    assert.equal(e.frames.length, 2, e.id);
    for (const f of e.frames) assert.ok(existsSync(new URL(`../${f}`, import.meta.url)), `${e.id}: ${f}`);
  }
});

test('todo treino usa exercícios existentes com séries e alvo positivos', () => {
  for (const w of WORKOUTS) {
    for (const it of w.items) {
      assert.ok(EXERCISES_BY_ID[it.exerciseId], `${w.id} usa ${it.exerciseId}`);
      assert.ok(it.sets > 0 && it.target > 0 && it.rest >= 0);
    }
  }
});

test('plano semanal padrão só aponta para treinos existentes', () => {
  assert.equal(DEFAULT_PLAN.length, 7);
  for (const id of DEFAULT_PLAN) assert.ok(id === null || WORKOUTS_BY_ID[id], id);
});
