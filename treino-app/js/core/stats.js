// Estatísticas puras sobre o histórico de sessões.
// Carga interna = duração (min) × esforço percebido (RPE 1-10), método sRPE de Foster.

import { toKey, fromKey, addDays, startOfWeek } from './dates.js';

const LOAD_THRESHOLDS = [1, 150, 300, 500]; // limites de nível 1..4 em unidades de carga

export function sessionLoad(session) {
  return (session.durationMin || 0) * (session.rpe || 0);
}

export function groupByDay(sessions) {
  const map = new Map();
  for (const session of sessions) {
    const prev = map.get(session.date) ?? { count: 0, minutes: 0, load: 0, maxRpe: 0, sessions: [] };
    map.set(session.date, {
      count: prev.count + 1,
      minutes: prev.minutes + (session.durationMin || 0),
      load: prev.load + sessionLoad(session),
      maxRpe: Math.max(prev.maxRpe, session.rpe || 0),
      sessions: [...prev.sessions, session],
    });
  }
  return map;
}

const trainedDays = (sessions) => new Set(sessions.map((s) => s.date));

export function currentStreak(sessions, today) {
  const days = trainedDays(sessions);
  let cursor = days.has(toKey(today)) ? today : addDays(today, -1);
  let streak = 0;
  while (days.has(toKey(cursor))) {
    streak += 1;
    cursor = addDays(cursor, -1);
  }
  return streak;
}

export function bestStreak(sessions) {
  const sorted = [...trainedDays(sessions)].sort();
  let best = 0;
  let run = 0;
  let prevKey = null;
  for (const key of sorted) {
    const followsPrev = prevKey !== null && toKey(addDays(fromKey(prevKey), 1)) === key;
    run = followsPrev ? run + 1 : 1;
    best = Math.max(best, run);
    prevKey = key;
  }
  return best;
}

function summarizeRange(sessions, startDate, days) {
  const from = toKey(startDate);
  const to = toKey(addDays(startDate, days - 1));
  const inRange = sessions.filter((s) => s.date >= from && s.date <= to);
  return {
    count: inRange.length,
    minutes: inRange.reduce((sum, s) => sum + (s.durationMin || 0), 0),
    load: inRange.reduce((sum, s) => sum + sessionLoad(s), 0),
    days: trainedDays(inRange),
  };
}

export function weekSummary(sessions, today) {
  return summarizeRange(sessions, startOfWeek(today), 7);
}

export function weeklyHistory(sessions, today, weeks = 8) {
  const current = startOfWeek(today);
  return Array.from({ length: weeks }, (_, i) => {
    const start = addDays(current, -7 * (weeks - 1 - i));
    const { count, minutes, load } = summarizeRange(sessions, start, 7);
    return { weekStart: toKey(start), count, minutes, load };
  });
}

export function muscleGroupShare(sessions, exercisesById, today, days = 30) {
  const from = toKey(addDays(today, -(days - 1)));
  const counts = new Map();
  for (const session of sessions) {
    if (session.date < from || session.date > toKey(today)) continue;
    for (const item of session.exercises ?? []) {
      const exercise = exercisesById[item.exerciseId];
      if (!exercise) continue;
      const done = item.sets.filter((set) => set.done).length;
      if (done > 0) counts.set(exercise.group, (counts.get(exercise.group) ?? 0) + done);
    }
  }
  const total = [...counts.values()].reduce((a, b) => a + b, 0);
  return [...counts.entries()]
    .map(([group, sets]) => ({ group, sets, pct: total ? (sets / total) * 100 : 0 }))
    .sort((a, b) => b.sets - a.sets);
}

export function loadLevel(load) {
  let level = 0;
  LOAD_THRESHOLDS.forEach((limit, i) => {
    if (load >= limit) level = i + 1;
  });
  return level;
}

export function totals(sessions) {
  return {
    sessions: sessions.length,
    minutes: sessions.reduce((sum, s) => sum + (s.durationMin || 0), 0),
    days: trainedDays(sessions).size,
  };
}
