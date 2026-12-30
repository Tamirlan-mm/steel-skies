"""The crew's voices, German and Russian. Nobody real speaks: five men for either tank are invented by VoxCPM2
(openbmb, Apache-2.0) from a description, and then each of them says every line in the mood it is said in: a shout,
fear, out of breath, relief. Several takes are made of each; a speech recogniser (Whisper) throws out those that say
something else, and of the rest those are kept that are loudest and highest where he shouts. Then all of it goes
through the intercom: 300 to 4300 Hz and a throat microphone that clips.
usage, on a machine with a graphics card:
  python voices.py <work folder> men            the ten men
  python voices.py <work folder> say [seconds]  all lines; goes on where it stopped, ends after so many seconds
  python voices.py <work folder> pick [seconds] listens to them and chooses
  python voices.py <work folder> more [seconds] more takes of the lines that came out badly; then pick again
  python voices.py <work folder> out <folder>   say_<de|ru>_<key>[_2|_3].bin (mp3) and report.json"""
import json, os, sys, time
import numpy as np
import soundfile as sf

WORK, WHAT = sys.argv[1:3]
RATE = 48000
SHOUT = 'shouting at the top of his voice in the middle of a tank battle, urgent, fierce'
ALARM = 'startled, alarmed, shouting fast'
PANIC = 'panicking, screaming, voice breaking with fear'
BARK = 'barking an order, loud, hard, clipped'
TENSE = 'tense, fast, raised voice over the noise of an engine'
PUFF = 'out of breath from heavy work, strained, loud'
JOY = 'shouting with fierce triumph and joy'
ANGRY = 'angry, frustrated, shouting'
GRIEF = 'shocked, horrified, voice trembling, shouting'
PAIN = 'crying out in pain, groaning, through clenched teeth'
RELIEF = 'shaky, breathing out with relief'
CALM = 'forced calm, quiet, serious'
LOUD = {SHOUT, ALARM, PANIC, BARK, JOY, ANGRY, GRIEF}

MEN = {
    'de': {'c': 'A German man of 35, tank commander, deep rough hoarse voice, hard and sure of himself',
           'g': 'A German man of 28, gunner, firm clear baritone, concentrated',
           'l': 'A young German man of 20, strong, husky bright voice, breathing hard',
           'd': 'A German man of 32, driver, low gravelly voice, dry',
           'r': 'A young German man of 19, radio operator, thin nervous tenor voice'},
    'ru': {'c': 'A Russian man of 33, tank commander, deep hoarse commanding voice, worn by smoke',
           'g': 'A Russian man of 27, gunner, firm warm baritone, concentrated',
           'l': 'A young Russian man of 20, strong village lad, loud husky voice, breathing hard',
           'd': 'A Russian man of 36, driver mechanic, low gravelly voice, dry',
           'r': 'A young Russian man of 19, bright nervous tenor voice'}}
HEAR = {'de': 'Wir stehen am Waldrand und warten. Der Motor läuft, die Kanone ist geladen, und keiner sagt ein Wort.',
        'ru': 'Стоим на опушке и ждём. Мотор работает, пушка заряжена, и никто не говорит ни слова.'}

UHR = ['Ein', 'Zwei', 'Drei', 'Vier', 'Fünf', 'Sechs', 'Sieben', 'Acht', 'Neun', 'Zehn', 'Elf', 'Zwölf']
CHAS = ['На час', 'На два часа', 'На три часа', 'На четыре часа', 'На пять часов', 'На шесть часов', 'На семь часов', 'На восемь часов', 'На девять часов', 'На десять часов', 'На одиннадцать часов', 'На двенадцать часов']
HDE = ['Einhundert', 'Zweihundert', 'Dreihundert', 'Vierhundert', 'Fünfhundert', 'Sechshundert', 'Siebenhundert', 'Achthundert', 'Neunhundert', 'Tausend']
HRU = ['Сто', 'Двести', 'Триста', 'Четыреста', 'Пятьсот', 'Шестьсот', 'Семьсот', 'Восемьсот', 'Девятьсот', 'Тысяча']

# key: who speaks, [[mood, German, Russian], ...]: each is another way to say it, the game takes one by chance
L = {
    'fire': ('c', [[SHOUT, 'Feuer!', 'Огонь!'], [BARK, 'Feuer!', 'Огонь!'], [ANGRY, 'Feuer! Los!', 'Огонь! Давай!']]),
    'tank': ('c', [[ALARM, 'Panzer! Panzer voraus!', 'Танк! Вижу танк!'], [SHOUT, 'Achtung, Panzer!', 'Внимание, танк!'], [TENSE, 'Da ist einer! Panzer!', 'Вон он! Танк!']]),
    'target': ('c', [[BARK, 'Ziel!', 'Цель!'], [TENSE, 'Ziel, da!', 'Цель, вон там!']]),
    'lost': ('c', [[ANGRY, 'Verdammt, ich seh ihn nicht mehr!', 'Чёрт, потерял его!'], [TENSE, 'Er ist weg! Wo ist er?', 'Пропал! Где он?']]),
    'gunner': ('c', [[BARK, 'Richtschütze!', 'Наводчик!']]),
    'masked': ('g', [[ANGRY, 'Kein Schussfeld! Wir müssen hier weg!', 'Не достаю! Меняй место!']]),
    'short': ('c', [[ANGRY, 'Zu kurz! Höher!', 'Недолёт! Выше бери!'], [TENSE, 'Zu kurz!', 'Недолёт!']]),
    'over': ('c', [[ANGRY, 'Drüber! Tiefer!', 'Перелёт! Ниже!'], [TENSE, 'Zu weit!', 'Перелёт!']]),
    'left': ('c', [[TENSE, 'Links vorbei!', 'Мимо, левее!']]),
    'right': ('c', [[TENSE, 'Rechts vorbei!', 'Мимо, правее!']]),
    'close': ('c', [[ANGRY, 'Knapp daneben! Nochmal!', 'Рядом! Ещё раз!']]),
    'hit': ('g', [[JOY, 'Treffer!', 'Есть! Попал!'], [JOY, 'Treffer! Der sitzt!', 'Попадание!']]),
    'bounced': ('g', [[ANGRY, 'Abgeprallt! Verdammt!', 'Рикошет! Чёрт!'], [GRIEF, 'Abgeprallt!', 'Не взяло! Рикошет!']]),
    'burns': ('c', [[JOY, 'Er brennt! Er brennt!', 'Горит! Горит, гад!'], [SHOUT, 'Der brennt!', 'Горит!']]),
    'dead': ('c', [[JOY, 'Der ist erledigt!', 'Готов! Подбили!'], [CALM, 'Abschuss. Gut gemacht, Männer.', 'Готов. Молодцы, ребята.']]),
    'us_bounced': ('d', [[ALARM, 'Treffer bei uns! Abgeprallt!', 'По нам! Срикошетил!'], [RELIEF, 'Mensch, das war knapp!', 'Фух, пронесло!']]),
    'us_held': ('d', [[ALARM, 'Wir sind getroffen! Sie hält!', 'Попали в нас! Держит броня!'], [GRIEF, 'Die haben uns! Panzerung hält!', 'По нам бьют! Выдержала!']]),
    'us_pierced': ('d', [[PANIC, 'Durchschlag! Durchschlag!', 'Пробили! Нас пробили!'], [GRIEF, 'Die sind durch! Wir sind getroffen!', 'Пробитие! Живые есть?']]),
    'ap': ('l', [[PUFF, 'Panzergranate! Fertig!', 'Бронебойным готово!'], [PUFF, 'Panzergranate ist drin!', 'Есть бронебойный!']]),
    'he': ('l', [[PUFF, 'Sprenggranate! Fertig!', 'Осколочным готово!'], [PUFF, 'Sprenggranate ist drin!', 'Есть осколочный!']]),
    'apcr': ('l', [[PUFF, 'Panzergranate vierzig! Fertig!', 'Подкалиберным готово!']]),
    'want_ap': ('c', [[BARK, 'Panzergranate! Los!', 'Бронебойным заряжай!'], [SHOUT, 'Panzergranate laden!', 'Бронебойный, живо!']]),
    'want_he': ('c', [[BARK, 'Sprenggranate! Los!', 'Осколочным заряжай!']]),
    'want_apcr': ('c', [[BARK, 'Panzergranate vierzig laden!', 'Подкалиберным заряжай!']]),
    'fire_us': ('r', [[PANIC, 'Feuer! Wir brennen! Feuerlöscher!', 'Горим! Братцы, горим!'], [PANIC, 'Es brennt! Schnell, löschen!', 'Пожар! Туши, туши!']]),
    'fire_out': ('r', [[RELIEF, 'Es ist aus. Das Feuer ist aus.', 'Потушили. Потушили, слава богу.']]),
    'engine': ('d', [[ANGRY, 'Der Motor ist tot!', 'Мотор заглох!'], [GRIEF, 'Motor ausgefallen! Er springt nicht an!', 'Двигатель встал! Не заводится!']]),
    'transmission': ('d', [[ANGRY, 'Das Getriebe ist hin!', 'Коробке конец! Не идёт!']]),
    'tracks': ('d', [[GRIEF, 'Die Kette ist weg!', 'Гусеницу сбило!'], [ANGRY, 'Kette gerissen! Wir stehen!', 'Гусеница порвана! Стоим!']]),
    'breech': ('l', [[ANGRY, 'Verschluss klemmt!', 'Затвор заклинило!']]),
    'barrel': ('g', [[GRIEF, 'Das Rohr ist hin!', 'Стволу конец!']]),
    'traverse': ('g', [[ANGRY, 'Der Turm klemmt!', 'Башню заклинило!']]),
    'elevation': ('g', [[ANGRY, 'Die Höhenrichtung klemmt!', 'Пушка не поднимается!']]),
    'fixed': ('d', [[RELIEF, 'Läuft wieder!', 'Всё, починили!'], [JOY, 'Fertig, es geht wieder!', 'Готово, работает!']]),
    'no_commander': ('g', [[GRIEF, 'Der Kommandant! Er ist tot!', 'Командир! Командира убило!']]),
    'no_gunner': ('l', [[GRIEF, 'Der Richtschütze ist tot!', 'Наводчика убило!']]),
    'no_loader': ('g', [[GRIEF, 'Der Ladeschütze ist tot!', 'Заряжающего убило!']]),
    'no_driver': ('r', [[GRIEF, 'Der Fahrer! Der Fahrer ist tot!', 'Мехвода убило!']]),
    'no_radio': ('d', [[GRIEF, 'Der Funker ist tot!', 'Радиста убило!']]),
    'hurt_commander': ('c', [[PAIN, 'Ah! Mich hat es erwischt!', 'А-а! Зацепило меня!']]),
    'hurt_gunner': ('g', [[PAIN, 'Ah! Mein Arm!', 'А-а! Рука!']]),
    'hurt_loader': ('l', [[PAIN, 'Ah, verdammt! Ich blute!', 'А-а, чёрт! Ранило!']]),
    'hurt_driver': ('d', [[PAIN, 'Ah! Ich bin getroffen!', 'А-а! Я ранен!']]),
    'hurt_radio': ('r', [[PAIN, 'Ah! Hilfe! Ich bin verwundet!', 'А-а! Братцы, ранен я!']]),
    'swap': ('l', [[TENSE, 'Ich übernehme!', 'Я на его место!']]),
    'back': ('g', [[PAIN, 'Es geht schon. Ich mache weiter.', 'Ничего. Живой, воюем.']]),
    'pass': ('d', [[PUFF, 'Hier, Panzergranate!', 'Держи, бронебойный!']]),
    'blocked': ('g', [[ANGRY, 'Der Turm ist blockiert!', 'Башня упёрлась!']]),
    'smoke': ('c', [[BARK, 'Nebel! Nebel raus!', 'Дымы! Ставь дымы!']]),
    'near': ('r', [[ALARM, 'Die schießen auf uns!', 'По нам бьют!'], [PANIC, 'Die schießen sich ein! Weg hier!', 'Пристрелялись! Уходи отсюда!']]),
    'begin': ('c', [[CALM, 'Augen auf, Männer. Die sind hier irgendwo.', 'Смотреть в оба, ребята. Они где-то рядом.'], [CALM, 'Ruhig bleiben. Alle bereit?', 'Спокойно. Все готовы?']]),
}
for i in range(12): L[f'h{i + 1}'] = ('c', [[TENSE, UHR[i] + ' Uhr!', CHAS[i] + '!']])
for i in range(10): L[f'd{i + 1}'] = ('c', [[TENSE, HDE[i] + '!', HRU[i] + '!']])
# what frightened men shout: the game writes these words too, so they stand in its own data (godot/data/cries.json);
# on another machine the file lies beside this one. A fourth word there is the English of it, for the screen.
for near in ('cries.json', '../../godot/data/cries.json'):
    cries = os.path.join(os.path.dirname(os.path.abspath(__file__)), near)
    if os.path.exists(cries):
        for key, (who, ways) in json.load(open(cries, encoding='utf-8')).items(): L[key] = (who, [[globals()[w[0]], w[1], w[2]] for w in ways])
        break
TAKES, MORE = 4, 10   # so many takes of every line; so many of those of which none was good


def jobs():
    for lang, at in (('de', 1), ('ru', 2)):
        for key, (who, ways) in L.items():
            for n, w in enumerate(ways): yield lang, key, n + 1, who, w[0], w[at]


LINES = {f'{q[0]}_{q[1]}_{q[2]}': (q[4], q[5]) for q in jobs()}


def model():
    from voxcpm import VoxCPM
    return VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False)


def trimmed(x, r, before=.03, after=.08):
    e = np.convolve(np.abs(x), np.ones(r // 100) / (r // 100), 'same')
    on = np.flatnonzero(e > e.max() * .03)
    return x[max(0, on[0] - int(r * before)):on[-1] + int(r * after)]


def pitch(x, r):
    """Middle pitch of the voiced parts, Hz, and how much of the sound lies above 1 kHz: a shout is high and sharp."""
    import librosa
    y = librosa.resample(x.astype(np.float32), orig_sr=r, target_sr=16000)
    f = librosa.yin(y, fmin=70, fmax=600, sr=16000, frame_length=1024)
    e = librosa.feature.rms(y=y, frame_length=1024, hop_length=256)[0]
    n = min(len(f), len(e)); f = f[:n][e[:n] > e.max() * .25]
    s = np.abs(np.fft.rfft(y)) ** 2; q = np.fft.rfftfreq(len(y), 1 / 16000)
    return float(np.median(f)), float(s[(q > 1000) & (q < 5000)].sum() / s[q > 80].sum())


NUMBERS = {'de': [(str(100 * i + 100), w) for i, w in enumerate(HDE)] + [('40', 'vierzig')] + [(str(i + 1), w) for i, w in enumerate(UHR)],
           'ru': [(str(100 * i + 100), w) for i, w in enumerate(HRU)] + [(str(i + 1), w.split()[1] if i else 'час') for i, w in enumerate(CHAS)]}


def words(s, lang):
    """The recogniser writes some numbers in figures."""
    for a, b in sorted(NUMBERS[lang], key=lambda q: -len(q[0])): s = s.replace(a, b)
    return s


def bare(s): return ''.join(c for c in s.lower().replace('ё', 'е') if c.isalnum())


def apart(a, b):
    a, b = bare(a), bare(b); d = list(range(len(b) + 1))
    for i, p in enumerate(a):
        was, d[0] = d[0], i + 1
        for j, q in enumerate(b): was, d[j + 1] = d[j + 1], min(d[j + 1] + 1, d[j] + 1, was + (p != q))
    return d[-1] / max(1, len(a))


def men():
    m = model(); os.makedirs(f'{WORK}/men', exist_ok=True)
    for lang in MEN:
        for who, what in MEN[lang].items():
            for t in range(3):
                x = np.asarray(m.generate(text=f'({what}){HEAR[lang]}', cfg_value=2.0, inference_timesteps=12)).squeeze()
                sf.write(f'{WORK}/men/{lang}_{who}_{t}.wav', x, m.tts_model.sample_rate)
                print(lang, who, t, '%.1f s, %.0f Hz' % (len(x) / m.tts_model.sample_rate, pitch(x, m.tts_model.sample_rate)[0]), flush=True)


def say(only=None, takes=TAKES):
    end = time.time() + float(sys.argv[3]) if len(sys.argv) > 3 else 1e12
    m = model(); r = m.tts_model.sample_rate; os.makedirs(f'{WORK}/say', exist_ok=True)
    kept = json.load(open(f'{WORK}/men.json')); left = done = 0
    for lang, key, n, who, mood, text in jobs():
        if only is not None and f'{lang}_{key}_{n}' not in only: continue
        for t in range(takes):
            p = f'{WORK}/say/{lang}_{key}_{n}_{t}.wav'
            if os.path.exists(p): continue
            if time.time() > end: left += 1; continue
            x = np.asarray(m.generate(text=f'({mood}){text}', reference_wav_path=f'{WORK}/men/{lang}_{who}_{kept[lang + who]}.wav', cfg_value=2.0, inference_timesteps=10)).squeeze()
            sf.write(p, x, r); done += 1
    print('made', done, 'left', left)


def pick():
    import librosa, torch
    from transformers import pipeline
    end = time.time() + float(sys.argv[3]) if len(sys.argv) > 3 else 1e12
    ear = pipeline('automatic-speech-recognition', 'openai/whisper-large-v3-turbo', device=0, dtype=torch.float16)
    f = f'{WORK}/heard.json'; had = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}; left = 0
    for lang, key, n, who, mood, text in jobs():
        for t in range(MORE):
            name = f'{lang}_{key}_{n}_{t}'
            if name in had or not os.path.exists(f'{WORK}/say/{name}.wav'): continue
            if time.time() > end: left += 1; continue
            x, r = sf.read(f'{WORK}/say/{name}.wav'); x = trimmed(x, r)
            y = librosa.resample(np.pad(x, r // 3).astype(np.float32), orig_sr=r, target_sr=16000)
            got = ear({'raw': y, 'sampling_rate': 16000}, generate_kwargs={'language': {'de': 'german', 'ru': 'russian'}[lang]})['text']
            hz, sharp = pitch(x, r)
            had[name] = {'got': got, 'off': round(apart(text, got), 2), 's': round(len(x) / r, 2), 'hz': round(hz), 'sharp': round(sharp, 3)}
    json.dump(had, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    best = {}; level = {}
    for name, h in had.items():
        lang, rest = name.split('_', 1); h['off'] = round(apart(LINES[name.rsplit('_', 1)[0]][1], words(h['got'], lang)), 2)
    for lang, key, n, who, mood, text in jobs():   # how high the man speaks when he does not shout
        level.setdefault((lang, who, mood in LOUD), []).extend(h['hz'] for t in range(MORE) if (h := had.get(f'{lang}_{key}_{n}_{t}')))
    level = {k: float(np.median(v)) for k, v in level.items()}
    for lang, key, n, who, mood, text in jobs():
        q = [(t, had[f'{lang}_{key}_{n}_{t}']) for t in range(MORE) if f'{lang}_{key}_{n}_{t}' in had]
        if not q: continue
        least = min(h['off'] for _, h in q)
        ok = [(t, h) for t, h in q if h['off'] <= max(.12, least + .05) and .3 < h['s'] < 1.0 + .16 * len(text)] or [min(q, key=lambda a: a[1]['off'])]
        # a shout is high and sharp, but above 380 Hz a man shrieks; whoever does not shout keeps to his own level
        def worth(h):
            hz = h['hz']
            if mood in LOUD: return min(hz, 340) / 200 - max(0, hz - 380) / 60 + 2 * h['sharp'] - 4 * h['off']
            return -2 * abs(np.log2(hz / level[lang, who, False])) - 4 * h['off'] + .5 * h['sharp']
        t, h = max(ok, key=lambda a: worth(a[1]))
        wild = h['hz'] > 420 if mood in LOUD else abs(np.log2(h['hz'] / level[lang, who, False])) > .6
        best[f'{lang}_{key}_{n}'] = dict(h, take=t, text=text, bad=bool(h['off'] > .15 or wild))
    json.dump(best, open(f'{WORK}/best.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    far = [(k, b['text'], b['got'], b['off'], b['hz']) for k, b in best.items() if b['bad']]
    sys.stdout.reconfigure(encoding='utf-8')
    print(len(best), 'chosen,', left, 'left,', len(far), 'not good:'); [print(' ', *q, sep=' | ') for q in far]


def more(): say({k for k, b in json.load(open(f'{WORK}/best.json', encoding='utf-8')).items() if b['bad']}, MORE)


def out():
    """Throat microphone, amplifier and headphones; the shout drives them until they clip."""
    to = sys.argv[3]; os.makedirs(to, exist_ok=True); best = json.load(open(f'{WORK}/best.json', encoding='utf-8')); total = 0
    import librosa
    for name, b in best.items():
        lang, rest = name.split('_', 1); key, n = rest.rsplit('_', 1)
        x, r = sf.read(f'{WORK}/say/{name}_{b["take"]}.wav'); y = trimmed(x, r)
        F = np.fft.rfft(y, len(y) + 4096); f = np.fft.rfftfreq(len(y) + 4096, 1 / r)
        F *= 1 / np.sqrt(1 + (260 / np.maximum(f, 1)) ** 6) / np.sqrt(1 + (f / 4300) ** 6) * (1 + .7 * np.exp(-((f - 1900) / 700) ** 2))
        y = np.fft.irfft(F)[:len(y)]; y /= np.sqrt((y[np.abs(y) > np.abs(y).max() * .1] ** 2).mean())
        hard = 1.05 if L[key][1][int(n) - 1][0] in LOUD else .7
        y = np.tanh(y * hard) * .95 / np.tanh(hard * 2.2)
        y += np.random.default_rng(len(y)).normal(0, .005, len(y)); k = r // 110; y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k)
        y = librosa.resample((y * .8).astype(np.float32), orig_sr=r, target_sr=22050)
        p = f'{to}/say_{lang}_{key}{"" if n == "1" else "_" + n}.bin'
        sf.write(p, np.clip(y, -1, 1), 22050, format='MP3', subtype='MPEG_LAYER_III'); total += os.path.getsize(p)
    print(len(best), 'files,', total // 1024, 'KB')


{'men': men, 'say': say, 'more': more, 'pick': pick, 'out': out}[WHAT]()
