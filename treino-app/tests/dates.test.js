import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  toKey, fromKey, addDays, startOfWeek, weekdayIndex, isValidKey, monthGrid,
} from '../js/core/dates.js';

test('toKey formata data local como YYYY-MM-DD', () => {
  assert.equal(toKey(new Date(2026, 0, 5)), '2026-01-05');
});

test('fromKey e toKey fazem ida e volta', () => {
  assert.equal(toKey(fromKey('2026-11-30')), '2026-11-30');
});

test('addDays atravessa meses sem mutar a data original', () => {
  const original = new Date(2026, 10, 30);
  const next = addDays(original, 1);
  assert.equal(toKey(next), '2026-12-01');
  assert.equal(toKey(original), '2026-11-30');
});

test('startOfWeek retorna a segunda-feira da semana', () => {
  // 2026-11-29 é domingo; a semana começa na segunda 2026-11-23
  assert.equal(toKey(startOfWeek(new Date(2026, 10, 29))), '2026-11-23');
  assert.equal(toKey(startOfWeek(new Date(2026, 10, 30))), '2026-11-30');
});

test('weekdayIndex usa 0 para segunda e 6 para domingo', () => {
  assert.equal(weekdayIndex(new Date(2026, 10, 30)), 0);
  assert.equal(weekdayIndex(new Date(2026, 10, 29)), 6);
});

test('isValidKey rejeita formatos e datas inexistentes', () => {
  assert.equal(isValidKey('2026-02-28'), true);
  assert.equal(isValidKey('2026-02-30'), false);
  assert.equal(isValidKey('30/11/2026'), false);
  assert.equal(isValidKey(42), false);
});

test('monthGrid cobre o mês inteiro em semanas completas começando na segunda', () => {
  const weeks = monthGrid(2026, 10); // novembro de 2026
  assert.ok(weeks.every((w) => w.length === 7));
  assert.equal(weeks[0][0].key, '2026-10-26');
  const inMonth = weeks.flat().filter((d) => d.inMonth);
  assert.equal(inMonth.length, 30);
  assert.equal(inMonth[0].key, '2026-11-01');
});
