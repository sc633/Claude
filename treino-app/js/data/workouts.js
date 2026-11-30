// Treinos prontos. Cada item: exercício, séries, alvo por série (reps ou segundos) e descanso (s).

const item = (exerciseId, sets, target, rest = 60) => ({ exerciseId, sets, target, rest });

export const WORKOUTS = [
  {
    id: 'base',
    short: 'Base',
    name: 'Corpo inteiro — Base',
    focus: 'Recomeço: um pouco de tudo',
    level: 1,
    minutes: 25,
    items: [
      item('agachamento', 3, 12),
      item('flexao-inclinada', 3, 10),
      item('ponte', 3, 15),
      item('superman', 3, 12),
      item('prancha', 3, 30),
    ],
  },
  {
    id: 'pernas',
    short: 'Pernas',
    name: 'Pernas e glúteos',
    focus: 'Base forte para caminhar e correr depois',
    level: 1,
    minutes: 25,
    items: [
      item('agachamento', 4, 15),
      item('afundo', 3, 10),
      item('ponte', 3, 15),
      item('parede', 3, 40),
      item('panturrilha', 3, 20, 45),
    ],
  },
  {
    id: 'empurrar',
    short: 'Empurrar',
    name: 'Empurrar + core',
    focus: 'Peito, ombros e tríceps',
    level: 2,
    minutes: 30,
    items: [
      item('flexao-joelhos', 4, 10),
      item('pike', 3, 8),
      item('mergulho-cadeira', 3, 10),
      item('dead-bug', 3, 10, 45),
      item('prancha-lateral', 2, 20, 45),
    ],
  },
  {
    id: 'puxar',
    short: 'Costas',
    name: 'Costas + abdômen',
    focus: 'Postura e core, sem barra',
    level: 1,
    minutes: 25,
    items: [
      item('ytw', 3, 8),
      item('superman', 3, 12),
      item('ponte-unilateral', 3, 10),
      item('bicicleta', 3, 20, 45),
      item('abdominal', 3, 15, 45),
    ],
  },
  {
    id: 'hiit',
    short: 'HIIT',
    name: 'Cardio HIIT 15 min',
    focus: 'Fôlego, sem sair de casa',
    level: 2,
    minutes: 15,
    items: [
      item('polichinelo', 3, 40, 20),
      item('escalador', 3, 30, 20),
      item('agachamento', 3, 15, 20),
      item('skipping', 3, 30, 20),
      item('burpee', 3, 6, 40),
    ],
  },
  {
    id: 'mobilidade',
    short: 'Mobil.',
    name: 'Mobilidade e alongamento',
    focus: 'Dia leve: soltar quadril, costas e peito',
    level: 1,
    minutes: 12,
    items: [
      item('gato-vaca', 2, 60, 10),
      item('quadril-9090', 2, 60, 10),
      item('posterior', 2, 45, 10),
      item('peitoral-porta', 2, 30, 10),
    ],
  },
];

export const WORKOUTS_BY_ID = Object.fromEntries(WORKOUTS.map((w) => [w.id, w]));
