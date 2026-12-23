"""Gera treino-app/js/data/library-extra.js a partir da lista de exercícios do SmartWorkout
(somente nomes/categorias e link para a página) e das imagens de domínio público do
Free Exercise DB (yuhonas/free-exercise-db, Unlicense), que são baixadas para treino-app/media.

Uso: python3 -I build_library.py <list2.json> <fedb exercises.json> <pasta treino-app>
"""
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

SW_LIST, FEDB_JSON, APP = sys.argv[1], sys.argv[2], Path(sys.argv[3])
SITE = 'https://smartworkout.app'
FEDB_RAW = 'https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/'

# Exercícios que já existem no app (id curado -> nome em inglês no SmartWorkout)
CURATED = {
    'flexao': 'Push-Up', 'flexao-joelhos': 'Knee Push-Up', 'flexao-inclinada': 'Incline Push-Up',
    'flexao-diamante': 'Diamond Push-Up', 'mergulho-cadeira': 'Chair Dip', 'pike': 'Pike Push-Up',
    'superman': 'Superman', 'remada-mesa': 'Table Inverted Row', 'agachamento': 'Squat',
    'agachamento-sumo': 'Sumo Squat', 'afundo': 'Lunges', 'bulgaro': 'Bulgarian Squat',
    'agachamento-salto': 'Jump Squat', 'parede': 'Wall Sit', 'panturrilha': 'Standing Calf Raise',
    'ponte': 'Glute Bridge', 'ponte-unilateral': 'Glute Bridge Single Leg', 'prancha': 'Plank',
    'prancha-lateral': 'Side Plank', 'dead-bug': 'Dead Bug', 'abdominal': 'Abdominal Crunches',
    'bicicleta': 'Bicycle Crunches', 'elevacao-pernas': 'Lying Straight Leg Raise',
    'hollow': 'Hollow Body Hold', 'polichinelo': 'Jumping Jacks', 'skipping': 'High Knees',
    'escalador': 'Mountain climber', 'burpee': 'Burpee', 'gato-vaca': 'Cat Cow',
    'quadril-9090': '90/90 Hip Switch', 'posterior': 'Standing Forward Bend',
    'peitoral-porta': 'Doorway Chest Stretch',
}

# Nome no SmartWorkout -> nome no Free Exercise DB (conferidos à mão)
MEDIA = {
    'World’s Greatest Stretch': "World's Greatest Stretch", 'Dynamic Chest Stretch': 'Dynamic Chest Stretch',
    'Arm Circles': 'Arm Circles', 'Arm Circle': 'Arm Circles', 'Child’s Pose': "Child's Pose",
    'Seated Spinal Twist': 'Seated Spinal Twist', 'Standing Biceps Stretch': 'Standing Biceps Stretch',
    'Overhead Triceps Stretch': 'Overhead Triceps', 'Kneeling Hip Flexor Stretch': 'Kneeling Hip Flexor',
    'Standing Lateral Stretch': 'Standing Lateral Stretch', 'Standing Hamstring Stretch': 'Standing Hamstring and Calf Stretch',
    'Knee To Chest Stretch': 'One Knee To Chest', 'Double Knee To Chest Stretch': 'Hug Knees To Chest',
    'Lying Quadriceps Stretch': 'Lying Prone Quadriceps', 'Side Lying Quadriceps Stretch': 'On Your Side Quad Stretch',
    'Standing Quadriceps Stretch': 'Quad Stretch', 'Neck Side Stretch': 'Side Neck Stretch', 'Cat Cow': 'Cat Stretch',
    'Hip Circles': 'Standing Hip Circles', 'Inchworm Push-Up': 'Inchworm', 'Bodyweight Windmill': 'Windmills',
    'Seated Forward Fold': 'Seated Floor Hamstring Stretch', 'Standing Forward Bend': 'Standing Toe Touches',
    'Push-Up': 'Pushups', 'Decline Push-Up': 'Decline Push-Up', 'Incline Push-Up': 'Incline Push-Up',
    'Wide Push-Up': 'Push-Up Wide', 'One-Arm Push-Up': 'Single-Arm Push-Up', 'Plyometric Push-Up': 'Plyo Push-up',
    'Push-Up to Side Plank': 'Push Up to Side Plank', 'Clock Push-Up': 'Clock Push-Up',
    'Close Grip Push-Up': 'Push-Ups - Close Triceps Position', 'Incline Close Grip Push-Up': 'Incline Push-Up Close-Grip',
    'Table Inverted Row': 'Inverted Row', 'Handstand Push-Up': 'Handstand Push-Ups', 'Superman': 'Superman',
    'Squat': 'Bodyweight Squat', 'Jump Squat': 'Freehand Jump Squat', 'Walking Lunges': 'Bodyweight Walking Lunge',
    'Burpee': 'Burpees', 'Jumping Jacks': 'Jumping Jacks', 'Star Jump': 'Star Jump', 'Butt Kicks': 'Butt Kicks',
    'High Knees': 'High Knees', 'Tuck Jump': 'Knee Tuck Jump', 'Broad Jump': 'Standing Long Jump',
    'Jumping Lunge': 'Split Jump', 'Lateral Hops': 'Lateral Cone Hops', 'Lateral Cone Hop': 'Lateral Cone Hops',
    'Frog Jump': 'Frog Hops', 'Lunge with Twist': 'Reverse Lunge with Torso Rotation', 'Skater Jumps': 'Lateral Bound',
    'Glute Bridge': 'Butt Lift (Bridge)', 'Glute Bridge Single Leg': 'Single Leg Glute Bridge',
    'Donkey Kick': 'Glute Kickback', 'Side Lying Hip Abduction': 'Side Leg Raises', 'Plank': 'Plank',
    'Side Plank': 'Side Bridge', 'Dead Bug': 'Dead Bug', 'Abdominal Crunches': 'Crunches', 'Sit Up': 'Sit-Up',
    'Air Bike': 'Air Bike', 'Bicycle Crunches': 'Air Bike', 'Reverse Crunches': 'Reverse Crunch',
    'Russian Twist': 'Russian Twist', 'Mountain climber': 'Mountain Climbers', 'Janda Sit Up': 'Janda Sit-Up',
    'Toe Touches': 'Toe Touchers', 'Frog Sit-Up': 'Frog Sit-Ups', 'Scissors': 'Scissor Kick',
    'Seated Flutter Kick': 'Flutter Kicks', 'Seated Knee Tuck': 'Seated Leg Tucks', 'Knee Tuck Crunch': 'Tuck Crunch',
    'Side Crunch': 'Oblique Crunches - On The Floor', 'Twisting Crunch': 'Cross-Body Crunch',
    'Lying Elbow to Knee Crunch': 'Elbow to Knee', 'Abdominal Vacuum': 'Stomach Vacuum', 'V-Up': 'Jackknife Sit-Up',
    'Flat Bench Lying Leg Raise': 'Flat Bench Lying Leg Raise', 'Alternating Punches': 'Shadow Boxing',
    'Chin-Up': 'Chin-Up', 'Pull-Up': 'Pullups', 'Wide Grip Rear Pull-Up': 'Wide-Grip Rear Pull-Up',
    'Hanging Leg Raise To Bar': 'Hanging Leg Raise', 'Hanging Knee Raises': 'Alternating Hanging Knee Raises',
    'Muscle-up': 'Muscle Up', 'Chair Dip': 'Bench Dips',
    'Seated Triceps Bench Dip': 'Bench Dips', 'Dips': 'Dips - Triceps Version',
}

# Exige equipamento, parceiro ou lugar fora de casa
EXCLUDE = re.compile(
    r'weighted|band|ring|swiss|ball|tire|sled|rope|trx|suspension|kettlebell|dumbbell|parallette|ab wheel'
    r'|foam|box jump|depth jump|medicine|\bghd\b|glute-ham|45-degree|back extension|cable|treadmill|bike$'
    r'|stationary|elliptical|recumbent|monster walk|double under|partner|^roll |glutes roll|^cycling$'
    r'|^running$|^sprint$|walking cardio|swimming|decline (crunch|sit-up|twisting)', re.I)
BAR = re.compile(r'pull[- ]?up|chin[- ]?up|hanging|muscle[- ]?up|\bbar\b|toes to bar|lever|skin the cat|dead hang|^flag$', re.I)
DIPS = re.compile(r'\bdips?\b', re.I)
SUPPORT = re.compile(r'bench|chair|box|step|elevated|sofa|couch|wall|table|sliding', re.I)

HARD = re.compile(r'planche|handstand|one-arm|single-arm|pistol|muscle|dragon flag|lever|l-sit|\bflag\b|clap|archer'
                  r'|shrimp|nordic|tuck jump|plyometric|superman push|straddle|kipping|v-sit|headstand|skin the cat'
                  r'|hollow rock|planche press|freestanding', re.I)
EASY = re.compile(r'knee |kneeling|incline|wall|stretch|pose|circles?|cat cow|march|bird dog|glute bridge|clamshell'
                  r'|calf raise|walking|jogging|dead bug|crunch|chin tuck|swings|good morning|hip hinge|quarter'
                  r'|half jumping|neck|rotation|opener|fold|twist|butterfly|frog stretch|ankle', re.I)
TIMED = re.compile(r'stretch|pose|hold|hang|l-sit|vacuum|wall sit|walking|jogging|high knees|jacks?\b|butt kicks'
                   r'|mountain|shuffle|crawl|swimmer|(arm|hip|shoulder) circles?|swings|salutation|headstand|six-inch|flag|lever'
                   r'|planche$|frog planche|lean planche|isometric|support|air bike|punches|^plank$|side plank$'
                   r'|high plank|bear plank$|kneeling plank|reverse plank|open book|downward dog|upward dog|cat cow'
                   r'|fold|bend|opener|90/90 hip switch|cars\b|pulse', re.I)
CARDIO = re.compile(r'jump|jack|burpee|high knee|skater|shuffle|hop|sprint|jog|butt kicks|squat thrust|tuck', re.I)

BODY_PART = {'CHEST': 'peito', 'TRICEPS': 'peito', 'BACK': 'costas', 'BICEPS': 'costas', 'FOREARMS': 'costas',
             'SHOULDERS': 'ombros', 'LEGS': 'pernas', 'GLUTEUS': 'gluteos', 'ABS': 'core'}


def slug(text):
    text = unicodedata.normalize('NFKD', urllib.parse.unquote(text)).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')[:40]


def equipment(en):
    if BAR.search(en):
        return 'barra'
    if DIPS.search(en) and not re.search(r'bench|chair', en, re.I):
        return 'paralelas'
    if SUPPORT.search(en):
        return 'apoio'
    return 'nenhum'


def group(entry):
    cats = ' '.join(entry['cats'])
    if 'alongamento' in cats:
        return 'mobilidade'
    if CARDIO.search(entry['en']) and entry['bodyPart'] in ('LEGS', 'ABS', 'GLUTEUS'):
        return 'cardio'
    return BODY_PART.get(entry['bodyPart'], 'core')


def level(en):
    if HARD.search(en):
        return 3
    if EASY.search(en):
        return 1
    return 2


def download(url, attempts=6):
    import time
    for i in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                data = resp.read()
            time.sleep(0.4)
            return data
        except urllib.error.HTTPError as err:
            if err.code != 429 or i == attempts - 1:
                raise
            time.sleep(5 * (i + 1))
    raise RuntimeError(url)


def fetch_media(fedb_entry):
    if len(fedb_entry['images']) < 2:
        return None  # sem fotos de início e fim: fica sem animação
    folder = APP / 'media' / fedb_entry['id']
    folder.mkdir(parents=True, exist_ok=True)
    frames = []
    for i, rel in enumerate(fedb_entry['images'][:2]):
        target = folder / f'{i}.jpg'
        if not target.exists():
            target.write_bytes(download(FEDB_RAW + urllib.parse.quote(rel)))
        frames.append(f"media/{fedb_entry['id']}/{i}.jpg")
    return frames


def main():
    sw = json.load(open(SW_LIST, encoding='utf-8'))
    fedb = {x['name']: x for x in json.load(open(FEDB_JSON, encoding='utf-8'))}
    by_en = {e['en']: e for e in sw}
    for name in list(MEDIA) + list(CURATED.values()):
        if name not in by_en:
            print('aviso: não está na lista do site:', name, file=sys.stderr)
    for name in MEDIA.values():
        if name not in fedb:
            raise SystemExit(f'sem imagem no Free Exercise DB: {name}')

    curated_by_en = {en: cid for cid, en in CURATED.items()}
    extras, curated_links, seen = [], {}, set()
    for e in sorted(sw, key=lambda x: x['pt'].lower()):
        en = e['en']
        if EXCLUDE.search(en):
            continue
        source = SITE + urllib.parse.quote(e['path'])
        frames = fetch_media(fedb[MEDIA[en]]) if en in MEDIA else None
        if en in curated_by_en:
            curated_links[curated_by_en[en]] = {'source': source, 'frames': frames}
            continue
        ex_id = 'sw-' + slug(e['path'].rsplit('/', 1)[-1])
        if ex_id in seen:
            continue
        seen.add(ex_id)
        extras.append({
            'id': ex_id, 'name': e['pt'].strip(), 'en': en, 'group': group(e), 'level': level(en),
            'mode': 'time' if TIMED.search(en) else 'reps', 'equipment': equipment(en),
            'warmup': any('aquecimento' in c for c in e['cats']), 'source': source, 'frames': frames,
        })

    lines = [
        '// GERADO por build_library.py — não edite à mão.',
        '// Nomes e links: biblioteca pública do SmartWorkout (smartworkout.app), vídeos ficam no site.',
        '// Animações (fotos de início/fim): Free Exercise DB, domínio público (Unlicense).',
        '',
        'export const EXTRA_EXERCISES = [',
    ]
    lines += [f'  {json.dumps(x, ensure_ascii=False)},' for x in extras]
    lines += ['];', '', 'export const CURATED_LINKS = {']
    lines += [f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},' for k, v in sorted(curated_links.items())]
    lines += ['};', '']
    (APP / 'js' / 'data' / 'library-extra.js').write_text('\n'.join(lines), encoding='utf-8')
    with_media = sum(1 for x in extras if x['frames']) + sum(1 for v in curated_links.values() if v['frames'])
    print(f'{len(extras)} novos, {len(curated_links)} curados ligados, {with_media} com animação')


main()
