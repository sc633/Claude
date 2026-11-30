// Utilitários de data. Tudo em horário local; datas são guardadas como "YYYY-MM-DD".

const KEY_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/;
const DAYS_IN_WEEK = 7;

export const WEEKDAYS_SHORT = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'];
export const WEEKDAYS_LONG = [
  'Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo',
];
export const MONTHS = [
  'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
  'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro',
];

const pad = (n) => String(n).padStart(2, '0');

export function toKey(date) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

export function fromKey(key) {
  const [y, m, d] = key.split('-').map(Number);
  return new Date(y, m - 1, d);
}

export function isValidKey(key) {
  if (typeof key !== 'string') return false;
  const match = KEY_PATTERN.exec(key);
  if (!match) return false;
  return toKey(fromKey(key)) === key;
}

export function addDays(date, amount) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate() + amount);
}

/** 0 = segunda ... 6 = domingo */
export function weekdayIndex(date) {
  return (date.getDay() + 6) % DAYS_IN_WEEK;
}

export function startOfWeek(date) {
  return addDays(date, -weekdayIndex(date));
}

/** Semanas (segunda a domingo) que cobrem o mês inteiro. month: 0-11 */
export function monthGrid(year, month) {
  const first = new Date(year, month, 1);
  const last = new Date(year, month + 1, 0);
  const weeks = [];
  let cursor = startOfWeek(first);
  while (cursor <= last) {
    const week = Array.from({ length: DAYS_IN_WEEK }, (_, i) => {
      const day = addDays(cursor, i);
      return { key: toKey(day), day: day.getDate(), inMonth: day.getMonth() === month };
    });
    weeks.push(week);
    cursor = addDays(cursor, DAYS_IN_WEEK);
  }
  return weeks;
}

export function formatLongDate(key) {
  const date = fromKey(key);
  return `${WEEKDAYS_LONG[weekdayIndex(date)]}, ${date.getDate()} de ${MONTHS[date.getMonth()].toLowerCase()}`;
}

export function formatDuration(totalSeconds) {
  const safe = Math.max(0, Math.floor(totalSeconds));
  const h = Math.floor(safe / 3600);
  const m = Math.floor((safe % 3600) / 60);
  const s = safe % 60;
  return h > 0 ? `${h}:${pad(m)}:${pad(s)}` : `${m}:${pad(s)}`;
}
