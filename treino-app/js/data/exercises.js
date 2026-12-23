// Biblioteca de exercícios de calistenia — só peso do corpo e móveis de casa.
// level: 1 iniciante, 2 intermediário, 3 avançado. mode: 'reps' ou 'time' (segundos).
// Os 32 primeiros têm instruções próprias; o restante vem de library-extra.js (gerado).

import { EXTRA_EXERCISES, CURATED_LINKS } from './library-extra.js';

export const GROUPS = {
  peito: 'Peito e tríceps',
  ombros: 'Ombros',
  costas: 'Costas',
  pernas: 'Pernas',
  gluteos: 'Glúteos',
  core: 'Abdômen e core',
  cardio: 'Cardio',
  mobilidade: 'Mobilidade',
};

export const LEVELS = { 1: 'Iniciante', 2: 'Intermediário', 3: 'Avançado' };

export const EQUIPMENT = {
  nenhum: 'Sem equipamento',
  apoio: 'Cadeira, sofá ou parede',
  barra: 'Barra fixa',
  paralelas: 'Paralelas',
};

// Exercícios curados que usam um móvel como apoio
const NEEDS_SUPPORT = new Set(['flexao-inclinada', 'mergulho-cadeira', 'remada-mesa', 'bulgaro', 'parede']);

const ex = (id, name, group, level, mode, how, tips) => ({
  id, name, group, level, mode, how, tips,
  equipment: NEEDS_SUPPORT.has(id) ? 'apoio' : 'nenhum',
  warmup: false,
  frames: null,
  ...(CURATED_LINKS[id] ?? {}),
});

const CURATED = [
  // Empurrar
  ex('flexao-inclinada', 'Flexão inclinada', 'peito', 1, 'reps',
    'Mãos apoiadas no sofá, mesa firme ou parede. Corpo reto da cabeça ao calcanhar; desça o peito até a borda e empurre.',
    ['Quanto mais alto o apoio, mais fácil.', 'Cotovelos a ~45° do corpo, não abertos em T.']),
  ex('flexao-joelhos', 'Flexão com joelhos', 'peito', 1, 'reps',
    'Joelhos no chão, quadril alinhado com tronco. Desça até o peito quase tocar o chão e suba.',
    ['Contraia abdômen e glúteos.', 'Use uma toalha dobrada sob os joelhos.']),
  ex('flexao', 'Flexão de braço', 'peito', 2, 'reps',
    'Prancha alta, mãos um pouco além da largura dos ombros. Desça em bloco até o peito perto do chão e empurre.',
    ['Se a lombar cair, volte para a flexão com joelhos.', 'Expire ao subir.']),
  ex('flexao-diamante', 'Flexão diamante', 'peito', 3, 'reps',
    'Mãos juntas formando um losango sob o peito. Desça com cotovelos rentes ao corpo. Foco em tríceps.',
    ['Comece com joelhos no chão se precisar.']),
  ex('mergulho-cadeira', 'Mergulho na cadeira', 'peito', 2, 'reps',
    'Mãos na borda de uma cadeira firme (encostada na parede), pernas à frente. Dobre os cotovelos até ~90° e suba.',
    ['Mantenha as costas perto da cadeira.', 'Joelhos dobrados deixam mais fácil.']),
  ex('pike', 'Flexão pike', 'ombros', 2, 'reps',
    'Quadril alto em V invertido. Dobre os cotovelos levando o topo da cabeça em direção ao chão, à frente das mãos.',
    ['Pés mais perto das mãos = mais ombro.']),
  // Puxar (sem barra)
  ex('superman', 'Superman', 'costas', 1, 'reps',
    'Deitado de barriga para baixo, eleve braços, peito e pernas juntos. Segure 2 s no alto e desça devagar.',
    ['Olhe para o chão para proteger o pescoço.']),
  ex('ytw', 'Y-T-W no chão', 'costas', 1, 'reps',
    'De bruços, eleve os braços formando Y, depois T, depois W. Cada sequência conta 1 repetição.',
    ['Polegares para cima.', 'Aperte as escápulas em cada letra.']),
  ex('remada-mesa', 'Remada invertida na mesa', 'costas', 2, 'reps',
    'Deite sob uma mesa MUITO firme, segure a borda e puxe o peito até ela com o corpo reto.',
    ['Teste a mesa antes! Sem mesa segura, troque por Superman.', 'Joelhos dobrados facilitam.']),
  // Pernas e glúteos
  ex('agachamento', 'Agachamento livre', 'pernas', 1, 'reps',
    'Pés na largura dos ombros. Sente para trás como numa cadeira, joelhos na direção dos pés, e suba empurrando o chão.',
    ['Calcanhar sempre no chão.', 'Desça até onde mantiver as costas retas.']),
  ex('agachamento-sumo', 'Agachamento sumô', 'pernas', 1, 'reps',
    'Pés bem afastados e pontas para fora. Desça com o tronco ereto e suba apertando os glúteos.',
    []),
  ex('afundo', 'Afundo alternado', 'pernas', 2, 'reps',
    'Dê um passo à frente e desça até os dois joelhos formarem ~90°. Volte e troque a perna. Conte cada perna.',
    ['Apoie a mão na parede para equilíbrio.']),
  ex('bulgaro', 'Agachamento búlgaro', 'pernas', 3, 'reps',
    'Peito do pé de trás apoiado no sofá. Desça a perna da frente até ~90°. Faça todas de um lado e troque.',
    ['Valor da série = repetições por perna.']),
  ex('agachamento-salto', 'Agachamento com salto', 'pernas', 3, 'reps',
    'Agache e suba explodindo num salto. Aterrisse macio, já descendo para o próximo.',
    ['Se tiver vizinho embaixo, troque por agachamento rápido sem salto.']),
  ex('parede', 'Cadeirinha na parede', 'pernas', 1, 'time',
    'Costas na parede, desça até as coxas ficarem paralelas ao chão e segure.',
    ['Respire normalmente, não prenda o ar.']),
  ex('panturrilha', 'Elevação de panturrilha', 'pernas', 1, 'reps',
    'Em pé (pode ser na borda de um degrau), suba na ponta dos pés, segure 1 s e desça devagar.',
    []),
  ex('ponte', 'Ponte de glúteo', 'gluteos', 1, 'reps',
    'Deitado, joelhos dobrados. Eleve o quadril até alinhar joelho, quadril e ombro. Aperte 2 s no alto.',
    ['Empurre pelos calcanhares.']),
  ex('ponte-unilateral', 'Ponte unilateral', 'gluteos', 2, 'reps',
    'Igual à ponte, mas com uma perna estendida no ar. Faça todas de um lado e troque.',
    []),
  // Core
  ex('prancha', 'Prancha', 'core', 1, 'time',
    'Antebraços no chão, cotovelos sob os ombros, corpo reto. Contraia abdômen e glúteos e segure.',
    ['Quadril nem alto nem caído.', 'Comece com joelhos no chão se precisar.']),
  ex('prancha-lateral', 'Prancha lateral', 'core', 2, 'time',
    'De lado, apoiado no antebraço, quadril elevado em linha reta. Tempo por lado.',
    []),
  ex('dead-bug', 'Dead bug', 'core', 1, 'reps',
    'Barriga para cima, braços e joelhos a 90°. Estenda braço e perna opostos sem tirar a lombar do chão.',
    ['Movimento lento e controlado.']),
  ex('abdominal', 'Abdominal curto', 'core', 1, 'reps',
    'Joelhos dobrados, mãos no peito. Tire só as escápulas do chão, contraindo o abdômen.',
    ['Não puxe o pescoço.']),
  ex('bicicleta', 'Abdominal bicicleta', 'core', 2, 'reps',
    'Leve cotovelo em direção ao joelho oposto, alternando como se pedalasse. Conte cada lado.',
    []),
  ex('elevacao-pernas', 'Elevação de pernas', 'core', 2, 'reps',
    'Deitado, mãos sob o quadril. Suba as pernas estendidas até 90° e desça sem encostar no chão.',
    ['Dobre os joelhos se sentir a lombar.']),
  ex('hollow', 'Hollow hold', 'core', 3, 'time',
    'Barriga para cima, lombar colada no chão, braços e pernas estendidos e elevados. Segure a "canoa".',
    []),
  // Cardio
  ex('polichinelo', 'Polichinelo', 'cardio', 1, 'time',
    'Salte abrindo pernas e braços acima da cabeça e volte. Ritmo constante.',
    ['Versão sem impacto: abra uma perna de cada vez.']),
  ex('skipping', 'Corrida parada (skipping)', 'cardio', 1, 'time',
    'Corra no lugar elevando os joelhos até a altura do quadril.',
    []),
  ex('escalador', 'Escalador (mountain climber)', 'cardio', 2, 'time',
    'Em prancha alta, traga os joelhos ao peito alternando rapidamente.',
    ['Mantenha o quadril baixo.']),
  ex('burpee', 'Burpee', 'cardio', 3, 'reps',
    'Agache, mãos no chão, jogue os pés para trás, volte e salte com braços para cima.',
    ['Versão leve: sem salto e sem flexão.']),
  // Mobilidade
  ex('gato-vaca', 'Gato-vaca', 'mobilidade', 1, 'time',
    'Em quatro apoios, alterne arredondar e arquear a coluna acompanhando a respiração.',
    []),
  ex('quadril-9090', 'Mobilidade de quadril 90/90', 'mobilidade', 1, 'time',
    'Sentado com as duas pernas dobradas a 90°, gire os joelhos de um lado para o outro.',
    []),
  ex('posterior', 'Alongamento posterior', 'mobilidade', 1, 'time',
    'Em pé ou sentado, incline o tronco à frente com coluna longa até sentir a parte de trás da coxa.',
    ['Sem balançar.']),
  ex('peitoral-porta', 'Alongamento de peitoral na porta', 'mobilidade', 1, 'time',
    'Antebraço no batente da porta, dê um passo à frente até sentir o peito alongar. Tempo por lado.',
    []),
];

const extra = (e) => ({ ...e, how: '', tips: [], frames: e.frames ?? null });

export const EXERCISES = [...CURATED, ...EXTRA_EXERCISES.map(extra)];

export const EXERCISES_BY_ID = Object.fromEntries(EXERCISES.map((e) => [e.id, e]));

export function formatTarget(exercise, value) {
  return exercise?.mode === 'time' ? `${value} s` : `${value}`;
}
