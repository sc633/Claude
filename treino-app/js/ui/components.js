// Componentes reutilizados pelas telas.

import { h } from './dom.js';
import { LEVELS } from '../data/exercises.js';

// Escala de esforço percebido (RPE / Borg CR10 adaptada)
export const RPE_LABELS = {
  1: 'Muito leve', 2: 'Leve', 3: 'Moderado', 4: 'Um pouco puxado', 5: 'Puxado',
  6: 'Puxado+', 7: 'Muito puxado', 8: 'Muito puxado+', 9: 'Quase no limite', 10: 'Limite total',
};

export function rpeBand(rpe) {
  if (rpe <= 3) return 'low';
  if (rpe <= 6) return 'mid';
  return 'high';
}

export function rpeChip(rpe) {
  return h('span', { class: `rpe-chip rpe-${rpeBand(rpe)}`, title: RPE_LABELS[rpe] },
    `Esforço ${rpe}/10`);
}

export function levelBadge(level) {
  return h('span', { class: `badge level-${level}` }, LEVELS[level]);
}

/** Seletor de esforço 1-10. onChange(valor) */
export function rpePicker(initial, onChange) {
  let value = initial;
  const caption = h('p', { class: 'rpe-caption' });
  const buttons = Array.from({ length: 10 }, (_, i) => {
    const n = i + 1;
    return h('button', {
      type: 'button',
      class: `rpe-btn rpe-${rpeBand(n)}`,
      'aria-label': `${n} — ${RPE_LABELS[n]}`,
      onclick: () => select(n),
    }, String(n));
  });
  function select(n) {
    value = n;
    buttons.forEach((b, i) => b.setAttribute('aria-pressed', String(i + 1 === n)));
    caption.textContent = `${n}/10 · ${RPE_LABELS[n]}`;
    onChange(n);
  }
  select(value);
  return h('div', { class: 'rpe-picker', role: 'group', 'aria-label': 'Esforço percebido de 1 a 10' },
    h('div', { class: 'rpe-row' }, buttons),
    h('div', { class: 'rpe-scale' }, h('span', null, 'tranquilo'), h('span', null, 'no limite')),
    caption);
}

/** Animação estilo GIF: alterna as fotos de início e fim do movimento. */
export function exerciseAnimation(exercise, { size = 'large' } = {}) {
  if (!exercise?.frames) return null;
  const [start, end] = exercise.frames;
  return h('figure', { class: `anim anim-${size}` },
    h('img', { src: start, alt: `${exercise.name}: posição inicial`, loading: 'lazy', decoding: 'async', width: 480, height: 320 }),
    h('img', { src: end, alt: '', 'aria-hidden': 'true', class: 'anim-end', loading: 'lazy', decoding: 'async', width: 480, height: 320 }));
}

/** Link para a demonstração em vídeo na página do exercício no SmartWorkout. */
export function sourceLink(exercise) {
  if (!exercise?.source) return null;
  return h('a', { class: 'source-link', href: exercise.source, target: '_blank', rel: 'noopener noreferrer' },
    'Ver vídeo de demonstração (SmartWorkout) ↗');
}

export function sectionTitle(text, action) {
  return h('div', { class: 'section-head' }, h('h2', { class: 'section-title' }, text), action ?? null);
}

export function emptyState(title, text, action) {
  return h('div', { class: 'empty' }, h('p', { class: 'empty-title' }, title), h('p', { class: 'muted' }, text), action ?? null);
}
