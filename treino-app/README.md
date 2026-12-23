# Treino em Casa

App pessoal de **calistenia em casa**: treinos guiados, registro do esforço do dia e um
**calendário** que mostra se você treinou e o que treinou. Inspirado em apps como Nike
Training Club, Freeletics e Hevy, mas simples, em português e sem conta/servidor.

## O que tem

- **Hoje** — semana atual (dias treinados marcados), meta semanal, sequência de dias e o
  treino planejado do dia.
- **Treinar** — treino guiado: toque em cada série ao terminar, cronômetro automático de
  descanso (+15 s / pular), contagem regressiva para exercícios de tempo (prancha etc.),
  som e vibração ao fim, tela sempre acesa. No final você informa a duração e o
  **esforço percebido (RPE 1–10)**.
- **Registrar** — lance qualquer atividade (calistenia, caminhada, corrida, alongamento),
  em qualquer dia passado, com exercícios, séries, esforço e anotações.
- **Calendário** — mês com os dias coloridos pela **carga** (minutos × esforço, método
  sRPE). Toque num dia para ver o que foi feito, excluir ou registrar.
- **Exercícios** — 358 exercícios de calistenia e para fazer em casa, com busca e filtros
  por grupo, nível, equipamento (sem nada, cadeira/sofá, barra fixa, paralelas) e
  aquecimento. 83 têm animação (fotos de início e fim do movimento se alternando) e todos
  os importados têm link para o vídeo de demonstração no SmartWorkout.
- **Progresso** — sequência atual e recorde, dias por semana (8 semanas) vs. meta,
  séries por grupo muscular, ajuste do plano semanal e backup.

Treinos prontos: Corpo inteiro (Base), Pernas e glúteos, Empurrar + core, Costas + abdômen,
Cardio HIIT 15 min e Mobilidade. Plano padrão: Seg Base · Qua Pernas · Qui Mobilidade ·
Sex Empurrar · Sáb HIIT (ajustável em Progresso → Ajustes).

## Como usar

Não precisa instalar nada além de um servidor estático:

```bash
cd treino-app
npm start            # ou: python3 -m http.server 5173
# abra http://localhost:5173
```

Para usar no celular como app (offline, ícone na tela inicial), hospede a pasta em
qualquer hospedagem estática com HTTPS (GitHub Pages, Netlify, Vercel) e no navegador
do celular use **"Adicionar à tela inicial"**.

## Dados

Tudo fica salvo no próprio aparelho (`localStorage`, chave `treino.v1`). Use
**Progresso → Backup** para copiar seus dados e restaurá-los em outro aparelho.

## Fontes da biblioteca

- **Lista de exercícios** (nomes, grupo muscular e link): biblioteca pública do
  [SmartWorkout](https://smartworkout.app/pt/biblioteca-de-exerc%C3%ADcios), categorias
  peso corporal, alongamento/mobilidade, aquecimento e barra fixa. Os vídeos deles são
  protegidos por direitos autorais, então **não são copiados**: cada exercício abre o
  vídeo na página do site.
- **Animações**: fotos do [Free Exercise DB](https://github.com/yuhonas/free-exercise-db),
  em domínio público (Unlicense), reduzidas para 480 px em `media/`.
- Para regenerar `js/data/library-extra.js`: veja `tools/build_library.py`.

## Estrutura

```
js/core/    datas, estatísticas e armazenamento (lógica pura, testada)
js/data/    exercícios e treinos
js/ui/      helpers de DOM, componentes e telas (views/)
tests/      testes com node:test
artifact.html  versão usada para publicar a página no claude.ai
```

## Testes

```bash
npm test
npm run coverage
```
