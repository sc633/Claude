import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createStore, createMemoryStorage, validateSession } from '../js/core/store.js';

const valid = {
  date: '2026-11-30', type: 'calistenia', title: 'Corpo inteiro', durationMin: 30, rpe: 6,
  exercises: [{ exerciseId: 'agachamento', sets: [{ value: 12, done: true }] }], notes: 'ok',
};

test('validateSession normaliza uma sessão válida e gera id', () => {
  const out = validateSession(valid);
  assert.ok(out.id);
  assert.equal(out.rpe, 6);
  assert.equal(out.exercises[0].sets[0].done, true);
});

test('validateSession rejeita data, esforço ou duração inválidos', () => {
  assert.throws(() => validateSession({ ...valid, date: '2026-13-01' }), /data/i);
  assert.throws(() => validateSession({ ...valid, rpe: 11 }), /esforço/i);
  assert.throws(() => validateSession({ ...valid, durationMin: 0 }), /duração/i);
  assert.throws(() => validateSession({ ...valid, type: 'xadrez' }), /tipo/i);
});

test('validateSession corta notas muito longas', () => {
  const out = validateSession({ ...valid, notes: 'a'.repeat(900) });
  assert.equal(out.notes.length, 500);
});

test('addSession persiste e não muta o estado anterior', () => {
  const store = createStore(createMemoryStorage());
  const before = store.getState();
  store.addSession(valid);
  assert.equal(before.sessions.length, 0);
  assert.equal(store.getState().sessions.length, 1);

  const reloaded = createStore(store.storage);
  assert.equal(reloaded.getState().sessions.length, 1);
});

test('deleteSession remove pelo id e avisa os inscritos', () => {
  const store = createStore(createMemoryStorage());
  const saved = store.addSession(valid);
  let calls = 0;
  store.subscribe(() => { calls += 1; });
  store.deleteSession(saved.id);
  assert.equal(store.getState().sessions.length, 0);
  assert.equal(calls, 1);
});

test('updateSettings valida a meta semanal', () => {
  const store = createStore(createMemoryStorage());
  store.updateSettings({ weeklyGoal: 4 });
  assert.equal(store.getState().settings.weeklyGoal, 4);
  assert.throws(() => store.updateSettings({ weeklyGoal: 9 }), /meta/i);
});

test('export e import fazem ida e volta; import inválido não altera nada', () => {
  const a = createStore(createMemoryStorage());
  a.addSession(valid);
  const json = a.exportJSON();

  const b = createStore(createMemoryStorage());
  b.importJSON(json);
  assert.equal(b.getState().sessions.length, 1);

  assert.throws(() => b.importJSON('{"sessions": "x"}'), /backup/i);
  assert.throws(() => b.importJSON('não é json'), /backup/i);
  assert.equal(b.getState().sessions.length, 1);
});

test('dados corrompidos no armazenamento caem no estado inicial', () => {
  const storage = createMemoryStorage();
  storage.setItem('treino.v1', '{quebrado');
  const store = createStore(storage);
  assert.equal(store.getState().sessions.length, 0);
});

test('rascunho do treino em andamento é salvo e limpo', () => {
  const store = createStore(createMemoryStorage());
  store.setDraft({ templateId: 'a', startedAt: 1 });
  assert.equal(store.getState().draft.templateId, 'a');
  store.setDraft(null);
  assert.equal(store.getState().draft, null);
});
