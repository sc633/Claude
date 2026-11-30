// Repositório de dados do app. Persiste em um Storage (localStorage no navegador,
// memória nos testes). Toda alteração cria um novo estado (sem mutação).

import { isValidKey } from './dates.js';

const STORAGE_KEY = 'treino.v1';
const SCHEMA_VERSION = 1;
const MAX_NOTES = 500;
const MAX_TITLE = 60;
const MAX_DURATION_MIN = 600;
const MAX_SETS = 20;
const MAX_SET_VALUE = 1000;

export const ACTIVITY_TYPES = {
  calistenia: 'Calistenia',
  caminhada: 'Caminhada',
  corrida: 'Corrida',
  alongamento: 'Alongamento',
  outro: 'Outro',
};

export const DEFAULT_PLAN = ['base', null, 'pernas', 'mobilidade', 'empurrar', 'hiit', null];

const initialState = () => ({
  version: SCHEMA_VERSION,
  sessions: [],
  settings: { weeklyGoal: 3, plan: [...DEFAULT_PLAN] },
  draft: null,
});

const newId = () => `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;

const isInt = (v, min, max) => Number.isInteger(v) && v >= min && v <= max;

const cleanText = (value, max) => (typeof value === 'string' ? value.trim().slice(0, max) : '');

function validateExercises(list) {
  if (!Array.isArray(list)) throw new Error('Lista de exercícios inválida.');
  return list.map((item) => {
    if (typeof item?.exerciseId !== 'string' || !Array.isArray(item.sets)) {
      throw new Error('Exercício inválido na sessão.');
    }
    const sets = item.sets.slice(0, MAX_SETS).map((set) => {
      const value = Number(set?.value);
      if (!isInt(value, 0, MAX_SET_VALUE)) throw new Error('Série com valor inválido.');
      return { value, done: Boolean(set.done) };
    });
    return { exerciseId: item.exerciseId.slice(0, 40), sets };
  });
}

export function validateSession(raw) {
  if (!raw || typeof raw !== 'object') throw new Error('Sessão inválida.');
  if (!isValidKey(raw.date)) throw new Error('Informe uma data válida.');
  if (!Object.hasOwn(ACTIVITY_TYPES, raw.type)) throw new Error('Escolha um tipo de atividade.');
  const durationMin = Number(raw.durationMin);
  if (!isInt(durationMin, 1, MAX_DURATION_MIN)) throw new Error('A duração deve ser entre 1 e 600 minutos.');
  const rpe = Number(raw.rpe);
  if (!isInt(rpe, 1, 10)) throw new Error('O esforço deve ser um número de 1 a 10.');

  return {
    id: typeof raw.id === 'string' && raw.id ? raw.id.slice(0, 40) : newId(),
    date: raw.date,
    type: raw.type,
    title: cleanText(raw.title, MAX_TITLE) || ACTIVITY_TYPES[raw.type],
    templateId: typeof raw.templateId === 'string' ? raw.templateId.slice(0, 40) : null,
    durationMin,
    rpe,
    exercises: validateExercises(raw.exercises ?? []),
    notes: cleanText(raw.notes, MAX_NOTES),
    createdAt: Number.isFinite(raw.createdAt) ? raw.createdAt : Date.now(),
  };
}

function validateSettings(raw, current) {
  const next = { ...current, ...raw };
  if (!isInt(next.weeklyGoal, 1, 7)) throw new Error('A meta semanal deve ser de 1 a 7 treinos.');
  if (!Array.isArray(next.plan) || next.plan.length !== 7) throw new Error('Plano semanal inválido.');
  const plan = next.plan.map((id) => (typeof id === 'string' && id ? id.slice(0, 40) : null));
  return { weeklyGoal: next.weeklyGoal, plan };
}

function parseState(json) {
  const data = JSON.parse(json);
  if (!data || !Array.isArray(data.sessions)) throw new Error('formato');
  const base = initialState();
  return {
    ...base,
    sessions: data.sessions.map(validateSession),
    settings: data.settings ? validateSettings(data.settings, base.settings) : base.settings,
    draft: data.draft && typeof data.draft === 'object' ? data.draft : null,
  };
}

export function createMemoryStorage() {
  const map = new Map();
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, String(v)),
    removeItem: (k) => map.delete(k),
  };
}

function readState(storage) {
  try {
    const json = storage.getItem(STORAGE_KEY);
    return json ? parseState(json) : initialState();
  } catch (error) {
    console.warn('Dados salvos ilegíveis; começando do zero.', error);
    return initialState();
  }
}

export function createStore(storage) {
  let state = readState(storage);
  const listeners = new Set();

  const commit = (next) => {
    state = next;
    try {
      storage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (error) {
      console.warn('Não foi possível salvar no aparelho.', error);
    }
    listeners.forEach((fn) => fn(state));
  };

  const byDateDesc = (a, b) => (b.date.localeCompare(a.date) || b.createdAt - a.createdAt);

  return {
    storage,
    getState: () => state,
    subscribe(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
    addSession(raw) {
      const session = validateSession(raw);
      commit({ ...state, sessions: [...state.sessions, session].sort(byDateDesc) });
      return session;
    },
    deleteSession(id) {
      commit({ ...state, sessions: state.sessions.filter((s) => s.id !== id) });
    },
    updateSettings(partial) {
      commit({ ...state, settings: validateSettings(partial, state.settings) });
    },
    setDraft(draft) {
      commit({ ...state, draft: draft ? { ...draft } : null });
    },
    exportJSON() {
      const { version, sessions, settings } = state;
      return JSON.stringify({ version, exportedAt: new Date().toISOString(), sessions, settings }, null, 2);
    },
    importJSON(json) {
      let next;
      try {
        next = parseState(json);
      } catch (error) {
        throw new Error(`Backup inválido: ${error.message}`);
      }
      commit({ ...next, sessions: [...next.sessions].sort(byDateDesc), draft: state.draft });
    },
  };
}
