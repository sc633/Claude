// Tela "Registrar": lança manualmente qualquer atividade (treino livre, caminhada, corrida...).

import { h, toast } from '../dom.js';
import { rpePicker } from '../components.js';
import { EXERCISES, EXERCISES_BY_ID, GROUPS } from '../../data/exercises.js';
import { ACTIVITY_TYPES } from '../../core/store.js';
import { toKey, isValidKey } from '../../core/dates.js';

const DEFAULT_SETS = 3;
const DEFAULT_REPS = 10;
const DEFAULT_SECONDS = 30;

function exercisePicker(onAdd) {
  const select = h('select', { id: 'log-ex-select', class: 'input' },
    h('option', { value: '' }, 'Escolha um exercício...'),
    Object.entries(GROUPS).map(([group, label]) => h('optgroup', { label },
      EXERCISES.filter((e) => e.group === group).map((e) => h('option', { value: e.id }, e.name)))));
  select.addEventListener('change', () => {
    if (select.value) onAdd(select.value);
    select.value = '';
  });
  return h('label', { class: 'field', for: 'log-ex-select' }, h('span', null, 'Exercícios feitos (opcional)'), select);
}

function exerciseRow(entry, onChange, onRemove) {
  const ex = EXERCISES_BY_ID[entry.exerciseId];
  const num = (id, value, min, max, label, key) => h('label', { class: 'mini-field', for: id },
    h('span', null, label),
    h('input', {
      id, class: 'input', type: 'number', min, max, value, inputMode: 'numeric',
      oninput: (e) => onChange({ ...entry, [key]: Number(e.target.value) }),
    }));
  return h('li', { class: 'log-ex-row' },
    h('span', { class: 'ler-name' }, ex.name),
    num(`log-sets-${entry.uid}`, entry.sets, 1, 20, 'séries', 'sets'),
    num(`log-val-${entry.uid}`, entry.value, 1, 999, ex.mode === 'time' ? 'segundos' : 'reps', 'value'),
    h('button', { class: 'icon-btn', type: 'button', 'aria-label': `Remover ${ex.name}`, onclick: onRemove }, '✕'));
}

export function renderLog(ctx) {
  const today = toKey(ctx.today());
  const initialDate = isValidKey(ctx.params?.date) && ctx.params.date <= today ? ctx.params.date : today;
  const form = { type: 'calistenia', rpe: 5, entries: [] };
  let uid = 0;

  const exList = h('ul', { class: 'log-ex-list' });
  const renderEntries = () => exList.replaceChildren(...form.entries.map((entry, i) => exerciseRow(
    entry,
    (next) => { form.entries = form.entries.map((e, j) => (j === i ? next : e)); },
    () => { form.entries = form.entries.filter((_, j) => j !== i); renderEntries(); },
  )));
  const addEntry = (exerciseId) => {
    const ex = EXERCISES_BY_ID[exerciseId];
    uid += 1;
    form.entries = [...form.entries, {
      uid, exerciseId, sets: DEFAULT_SETS, value: ex.mode === 'time' ? DEFAULT_SECONDS : DEFAULT_REPS,
    }];
    renderEntries();
  };
  const exSection = h('div', { class: 'stack' }, exercisePicker(addEntry), exList);

  const typeChips = h('div', { class: 'chips', role: 'radiogroup', 'aria-label': 'Tipo de atividade' },
    Object.entries(ACTIVITY_TYPES).map(([value, label]) => h('button', {
      type: 'button', class: 'chip', role: 'radio', 'aria-checked': String(value === form.type),
      onclick: (e) => {
        form.type = value;
        typeChips.querySelectorAll('.chip').forEach((c) => c.setAttribute('aria-checked', String(c === e.currentTarget)));
        exSection.hidden = value !== 'calistenia';
      },
    }, label)));

  const date = h('input', { id: 'log-date', class: 'input', type: 'date', value: initialDate, max: today });
  const title = h('input', { id: 'log-title', class: 'input', type: 'text', maxLength: 60, placeholder: 'Ex.: Caminhada no bairro' });
  const duration = h('input', { id: 'log-duration', class: 'input', type: 'number', min: 1, max: 600, value: 30, inputMode: 'numeric' });
  const notes = h('textarea', { id: 'log-notes', class: 'input', rows: 3, maxLength: 500, placeholder: 'Como você se sentiu?' });
  const error = h('p', { class: 'form-error', role: 'alert' });

  const onSubmit = (e) => {
    e.preventDefault();
    if (date.value > today) { error.textContent = 'Não dá para registrar treino no futuro.'; return; }
    try {
      ctx.store.addSession({
        date: date.value,
        type: form.type,
        title: title.value,
        durationMin: Number(duration.value),
        rpe: form.rpe,
        exercises: form.type === 'calistenia'
          ? form.entries.map((en) => ({
            exerciseId: en.exerciseId,
            sets: Array.from({ length: Math.min(20, Math.max(1, en.sets || 1)) }, () => ({ value: en.value || 0, done: true })),
          }))
          : [],
        notes: notes.value,
      });
    } catch (err) {
      error.textContent = err.message;
      return;
    }
    toast('Atividade registrada');
    ctx.go('calendario');
  };

  return h('div', { class: 'view' },
    h('header', { class: 'page-head' },
      h('p', { class: 'eyebrow' }, 'Diário de treino'),
      h('h1', { class: 'page-title' }, 'Registrar atividade')),
    h('form', { class: 'form card', onsubmit: onSubmit },
      h('div', { class: 'field' }, h('span', null, 'Tipo'), typeChips),
      h('div', { class: 'field-row' },
        h('label', { class: 'field', for: 'log-date' }, h('span', null, 'Data'), date),
        h('label', { class: 'field', for: 'log-duration' }, h('span', null, 'Duração (min)'), duration)),
      h('label', { class: 'field', for: 'log-title' }, h('span', null, 'Nome (opcional)'), title),
      h('div', { class: 'field' }, h('span', null, 'Esforço percebido (RPE)'), rpePicker(form.rpe, (v) => { form.rpe = v; })),
      exSection,
      h('label', { class: 'field', for: 'log-notes' }, h('span', null, 'Anotações'), notes),
      error,
      h('button', { class: 'btn btn-primary btn-block', type: 'submit' }, 'Salvar no calendário')));
}
