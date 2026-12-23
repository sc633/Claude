// Tela "Treinar": executa um treino com cronômetro, séries marcáveis e descanso automático.

import { h, openSheet, toast, confirmButton } from '../dom.js';
import { rpePicker, exerciseAnimation, sourceLink } from '../components.js';
import { WORKOUTS_BY_ID } from '../../data/workouts.js';
import { EXERCISES_BY_ID, formatTarget } from '../../data/exercises.js';
import { toKey, formatDuration } from '../../core/dates.js';

const TICK_MS = 250;
const MAX_VALUE = 999;

export function startWorkout(ctx, workoutId) {
  const workout = WORKOUTS_BY_ID[workoutId];
  if (!workout) return;
  ctx.store.setDraft({
    workoutId,
    startedAt: Date.now(),
    items: workout.items.map((it) => ({
      exerciseId: it.exerciseId,
      rest: it.rest,
      sets: Array.from({ length: it.sets }, () => ({ value: it.target, done: false })),
    })),
  });
  ctx.go('treinar');
}

function beep(audio) {
  try {
    const osc = audio.createOscillator();
    const gain = audio.createGain();
    osc.frequency.value = 880;
    gain.gain.setValueAtTime(0.2, audio.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.4);
    osc.connect(gain).connect(audio.destination);
    osc.start();
    osc.stop(audio.currentTime + 0.4);
    navigator.vibrate?.([120, 60, 120]);
  } catch { /* som é opcional */ }
}

export function renderPlayer(ctx) {
  const { store } = ctx;
  let draft = store.getState().draft;
  const workout = WORKOUTS_BY_ID[draft?.workoutId];
  const validDraft = workout && Array.isArray(draft.items)
    && draft.items.every((it) => EXERCISES_BY_ID[it?.exerciseId] && Array.isArray(it.sets) && it.sets.length > 0);
  if (!validDraft) {
    if (draft) store.setDraft(null);
    queueMicrotask(() => ctx.go('hoje'));
    return h('div', { class: 'view' });
  }
  let timer = null; // { kind: 'rest'|'work', endsAt, item, set }
  let audio = null;
  let wakeLock = null;

  const ensureAudio = () => {
    try { audio ??= new (window.AudioContext || window.webkitAudioContext)(); } catch { audio = null; }
  };
  navigator.wakeLock?.request('screen').then((l) => { wakeLock = l; }).catch(() => {});

  const save = (next) => { draft = next; store.setDraft(next); };
  const updateSet = (itemIdx, setIdx, patch) => save({
    ...draft,
    items: draft.items.map((it, i) => (i !== itemIdx ? it : {
      ...it, sets: it.sets.map((s, j) => (j === setIdx ? { ...s, ...patch } : s)),
    })),
  });
  const adjustItem = (itemIdx, delta) => save({
    ...draft,
    items: draft.items.map((it, i) => (i !== itemIdx ? it : {
      ...it,
      sets: it.sets.map((s) => (s.done ? s : { ...s, value: Math.min(MAX_VALUE, Math.max(1, s.value + delta)) })),
    })),
  });
  const allDone = () => draft.items.every((it) => it.sets.every((s) => s.done));

  const elapsedEl = h('span', { class: 'elapsed' }, '0:00');
  const timerBar = h('div', { class: 'timer-bar', hidden: true });
  const list = h('ol', { class: 'player-list' });

  function onSetTap(itemIdx, setIdx) {
    ensureAudio();
    const item = draft.items[itemIdx];
    const set = item.sets[setIdx];
    const exercise = EXERCISES_BY_ID[item.exerciseId];
    if (set.done) { updateSet(itemIdx, setIdx, { done: false }); renderList(); return; }
    if (exercise?.mode === 'time') {
      timer = { kind: 'work', endsAt: Date.now() + set.value * 1000, itemIdx, setIdx };
      renderTimer();
      return;
    }
    completeSet(itemIdx, setIdx);
  }

  function completeSet(itemIdx, setIdx) {
    updateSet(itemIdx, setIdx, { done: true });
    renderList();
    if (allDone()) { timer = null; renderTimer(); toast('Tudo feito! Toque em Finalizar.'); return; }
    const rest = draft.items[itemIdx].rest;
    timer = rest > 0 ? { kind: 'rest', endsAt: Date.now() + rest * 1000 } : null;
    renderTimer();
  }

  function renderTimer() {
    timerBar.hidden = !timer;
    if (!timer) return;
    const left = Math.max(0, Math.ceil((timer.endsAt - Date.now()) / 1000));
    const label = timer.kind === 'rest' ? 'Descanso' : EXERCISES_BY_ID[draft.items[timer.itemIdx].exerciseId].name;
    timerBar.replaceChildren(
      h('span', { class: 'tb-label' }, label),
      h('span', { class: 'tb-time' }, formatDuration(left)),
      h('div', { class: 'tb-actions' },
        timer.kind === 'rest'
          ? h('button', { class: 'btn btn-small', type: 'button', onclick: () => { timer.endsAt += 15000; renderTimer(); } }, '+15 s')
          : null,
        h('button', { class: 'btn btn-small', type: 'button', onclick: () => finishTimer(true) },
          timer.kind === 'rest' ? 'Pular' : 'Concluir')));
    timerBar.classList.toggle('work', timer.kind === 'work');
  }

  function finishTimer(skipped) {
    const t = timer;
    timer = null;
    if (!skipped && audio) beep(audio);
    if (t?.kind === 'work') completeSet(t.itemIdx, t.setIdx);
    else renderTimer();
  }

  function renderItem(item, itemIdx) {
    const exercise = EXERCISES_BY_ID[item.exerciseId];
    const doneCount = item.sets.filter((s) => s.done).length;
    const how = h('div', { class: 'pi-how', hidden: true },
      exercise.how ? h('p', { class: 'how' }, exercise.how) : null,
      sourceLink(exercise));
    const anim = exerciseAnimation(exercise, { size: 'small' });
    return h('li', { class: `player-item${doneCount === item.sets.length ? ' complete' : ''}` },
      h('div', { class: 'pi-head' },
        h('button', { class: 'pi-name', type: 'button', 'aria-expanded': 'false', onclick: (e) => {
          how.hidden = !how.hidden;
          e.currentTarget.setAttribute('aria-expanded', String(!how.hidden));
        } }, exercise.name, h('span', { class: 'pi-info' }, ' ⓘ')),
        h('span', { class: 'pi-target' }, `${item.sets.length} × ${formatTarget(exercise, item.sets[0].value)}`)),
      anim,
      how,
      h('div', { class: 'pi-sets' },
        item.sets.map((set, setIdx) => h('button', {
          class: `set-chip${set.done ? ' done' : ''}`,
          type: 'button',
          'aria-pressed': String(set.done),
          'aria-label': `Série ${setIdx + 1}: ${formatTarget(exercise, set.value)}${set.done ? ', feita' : ''}`,
          onclick: () => onSetTap(itemIdx, setIdx),
        }, set.done ? '✓' : (exercise.mode === 'time' ? `▶ ${set.value}s` : String(set.value)))),
        h('div', { class: 'stepper' },
          h('button', { type: 'button', class: 'step', 'aria-label': 'Diminuir', onclick: () => { adjustItem(itemIdx, exercise.mode === 'time' ? -5 : -1); renderList(); } }, '−'),
          h('button', { type: 'button', class: 'step', 'aria-label': 'Aumentar', onclick: () => { adjustItem(itemIdx, exercise.mode === 'time' ? 5 : 1); renderList(); } }, '+'))));
  }

  function renderList() {
    list.replaceChildren(...draft.items.map(renderItem));
  }

  function openFinish() {
    const elapsedMin = Math.max(1, Math.round((Date.now() - draft.startedAt) / 60000));
    let rpe = 5;
    const duration = h('input', { id: 'finish-duration', type: 'number', min: 1, max: 600, value: elapsedMin, inputMode: 'numeric', class: 'input' });
    const notes = h('textarea', { id: 'finish-notes', class: 'input', rows: 2, maxLength: 500, placeholder: 'Como foi? Dor, cansaço, o que melhorar...' });
    const error = h('p', { class: 'form-error', role: 'alert' });
    const close = openSheet('Finalizar treino', h('form', { class: 'form', onsubmit: (e) => {
      e.preventDefault();
      try {
        store.addSession({
          date: toKey(ctx.today()), type: 'calistenia', title: workout.name, templateId: workout.id,
          durationMin: Number(duration.value), rpe, exercises: draft.items, notes: notes.value,
        });
      } catch (err) { error.textContent = err.message; return; }
      close();
      store.setDraft(null);
      toast('Treino salvo no calendário 💪');
      ctx.go('calendario');
    } },
    h('label', { class: 'field', for: 'finish-duration' }, h('span', null, 'Duração (minutos)'), duration),
    h('div', { class: 'field' }, h('span', null, 'Quanto esforço foi? (RPE)'), rpePicker(rpe, (v) => { rpe = v; })),
    h('label', { class: 'field', for: 'finish-notes' }, h('span', null, 'Anotações (opcional)'), notes),
    error,
    h('button', { class: 'btn btn-primary btn-block', type: 'submit' }, 'Salvar treino')));
  }

  const discard = confirmButton('Descartar', 'Toque de novo para descartar', () => {
    store.setDraft(null);
    ctx.go('hoje');
  }, 'btn btn-ghost btn-small');

  const interval = setInterval(() => {
    elapsedEl.textContent = formatDuration((Date.now() - draft.startedAt) / 1000);
    if (timer && Date.now() >= timer.endsAt) finishTimer(false);
    else if (timer) renderTimer();
  }, TICK_MS);

  renderList();
  const el = h('div', { class: 'view player' },
    h('header', { class: 'player-head' },
      h('div', null,
        h('p', { class: 'eyebrow' }, 'Treinando'),
        h('h1', { class: 'page-title' }, workout.name)),
      elapsedEl),
    h('p', { class: 'muted small' }, 'Toque na série ao terminar. Exercícios de tempo iniciam um cronômetro. Use − e + para ajustar as próximas séries.'),
    list,
    h('div', { class: 'player-actions' },
      discard,
      h('button', { class: 'btn btn-primary', type: 'button', onclick: openFinish }, 'Finalizar treino')),
    timerBar);

  return {
    el,
    destroy() {
      clearInterval(interval);
      wakeLock?.release?.().catch(() => {});
      audio?.close?.().catch(() => {});
    },
  };
}
