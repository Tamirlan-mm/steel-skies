"""The crew's voices: German, and Russian for whoever wants to understand them by ear. Spoken
by Piper with voices trained on recordings their speakers gave to the public domain (CC0:
Thorsten Mueller's emotional set; Dmitri and Denis of RHVoice/Piper), then sent through the
intercom: 300 to 3400 Hz and a carbon microphone that clips.
usage: python tools/godot/voices.py <folder with the .onnx voices> <out folder> [wav folder]"""
import os, subprocess, sys
import numpy as np
from piper import PiperVoice, SynthesisConfig
M, OUT = sys.argv[1:3]; WAV = sys.argv[3] if len(sys.argv) > 3 else None
UHR = ['ein', 'zwei', 'drei', 'vier', 'fünf', 'sechs', 'sieben', 'acht', 'neun', 'zehn', 'elf', 'zwölf']
CHAS = ['на час', 'на два часа', 'на три часа', 'на четыре часа', 'на пять часов', 'на шесть часов', 'на семь часов', 'на восемь часов', 'на девять часов', 'на десять часов', 'на одиннадцать часов', 'на двенадцать часов']
HDE = ['einhundert', 'zweihundert', 'dreihundert', 'vierhundert', 'fünfhundert', 'sechshundert', 'siebenhundert', 'achthundert', 'neunhundert', 'eintausend']
HRU = ['сто', 'двести', 'триста', 'четыреста', 'пятьсот', 'шестьсот', 'семьсот', 'восемьсот', 'девятьсот', 'тысяча']
# key: who speaks, German, Russian
L = {
 'fire': ('c', 'Feuer!', 'Огонь!'), 'tank': ('c', 'Achtung, Panzer!', 'Внимание, танк!'), 'target': ('c', 'Ziel!', 'Цель!'), 'lost': ('c', 'Ziel verloren!', 'Потерял его из виду!'),
 'gunner': ('c', 'Richtschütze!', 'Наводчик!'), 'masked': ('g', 'Kein Schussfeld! Stellung wechseln!', 'Не достаю! Смени место!'),
 'short': ('c', 'Zu kurz!', 'Недолёт!'), 'over': ('c', 'Zu weit!', 'Перелёт!'), 'left': ('c', 'Links vorbei!', 'Мимо, левее!'), 'right': ('c', 'Rechts vorbei!', 'Мимо, правее!'), 'close': ('c', 'Knapp daneben!', 'Совсем рядом!'),
 'hit': ('c', 'Treffer!', 'Попадание!'), 'bounced': ('c', 'Abgeprallt!', 'Рикошет!'), 'burns': ('c', 'Er brennt!', 'Горит!'), 'dead': ('c', 'Panzer vernichtet!', 'Готов! Танк подбит!'),
 'us_bounced': ('d', 'Wir sind getroffen! Abgeprallt!', 'По нам! Срикошетил!'), 'us_held': ('d', 'Wir sind getroffen! Die Panzerung hält!', 'По нам! Броня выдержала!'), 'us_pierced': ('d', 'Durchschlag! Durchschlag!', 'Пробили! Нас пробили!'),
 'ap': ('l', 'Panzergranate geladen!', 'Бронебойный готов!'), 'he': ('l', 'Sprenggranate geladen!', 'Осколочный готов!'), 'apcr': ('l', 'Panzergranate vierzig geladen!', 'Подкалиберный готов!'),
 'want_ap': ('c', 'Panzergranate laden!', 'Бронебойный!'), 'want_he': ('c', 'Sprenggranate laden!', 'Осколочный!'), 'want_apcr': ('c', 'Panzergranate vierzig laden!', 'Подкалиберный!'),
 'fire_us': ('r', 'Feuer im Panzer! Feuerlöscher!', 'Горим! Огнетушитель!'), 'fire_out': ('r', 'Feuer gelöscht!', 'Пожар потушен!'),
 'engine': ('d', 'Der Motor ist ausgefallen!', 'Двигатель заглох!'), 'transmission': ('d', 'Getriebeschaden!', 'Трансмиссия разбита!'), 'tracks': ('d', 'Kette gerissen!', 'Гусеница порвана!'), 'breech': ('l', 'Verschluss klemmt!', 'Затвор заклинило!'),
 'barrel': ('g', 'Das Rohr ist beschädigt!', 'Ствол повреждён!'), 'traverse': ('g', 'Turmantrieb ausgefallen!', 'Башня не крутится!'), 'elevation': ('g', 'Höhenrichtwerk ausgefallen!', 'Орудие не поднимается!'), 'fixed': ('d', 'Repariert!', 'Починили!'),
 'no_commander': ('g', 'Der Kommandant ist tot!', 'Командир убит!'), 'no_gunner': ('l', 'Der Richtschütze ist tot!', 'Наводчик убит!'), 'no_loader': ('g', 'Der Ladeschütze ist tot!', 'Заряжающий убит!'), 'no_driver': ('r', 'Der Fahrer ist tot!', 'Мехвод убит!'), 'no_radio': ('d', 'Der Funker ist tot!', 'Радист убит!'),
 'swap': ('l', 'Ich übernehme!', 'Я на его место!'), 'back': ('g', 'Wieder einsatzbereit!', 'Снова в строю!'), 'bail': ('c', 'Ausbooten! Alle raus!', 'Всем покинуть машину!'),
 'blocked': ('g', 'Turm blockiert!', 'Башня упёрлась!'), 'smoke': ('c', 'Nebelkerzen los!', 'Дымы!'), 'begin': ('c', 'Achtung! Feindlicher Panzer in der Nähe!', 'Внимание! Рядом вражеский танк!'),
}
for i in range(12): L[f'h{i + 1}'] = ('c', UHR[i] + ' Uhr!', CHAS[i] + '!')
for i in range(10): L[f'd{i + 1}'] = ('c', HDE[i] + ' Meter!', HRU[i] + ' метров!')
# voice, speaker (the emotional set: 1 angry, 4 neutral), pitch of the man, pace
MEN = {'de': {'c': ('de', 1, .94, .92), 'g': ('de', 1, 1.05, .92), 'l': ('de', 1, 1.12, .90), 'd': ('de', 4, .98, .86), 'r': ('de', 4, 1.10, .86)},
       'ru': {'c': ('dmitri', None, .97, .88), 'g': ('denis', None, 1.0, .88), 'l': ('denis', None, 1.10, .86), 'd': ('dmitri', None, 1.08, .86), 'r': ('denis', None, .93, .86)}}
V = {k: PiperVoice.load(f'{M}/{k}.onnx') for k in ('de', 'dmitri', 'denis')}
os.makedirs(OUT, exist_ok=True); total = 0
for lang, at in (('de', 1), ('ru', 2)):
    for key, line in L.items():
        name, spk, pitch, pace = MEN[lang][line[0]]; v = V[name]
        c = SynthesisConfig(speaker_id=spk, length_scale=pace * pitch, noise_scale=.55, noise_w_scale=.6)
        x = np.concatenate([a.audio_float_array for a in v.synthesize(line[at], c)]).astype(float); r = v.config.sample_rate
        y = np.interp(np.arange(0, len(x) - 1, pitch), np.arange(len(x)), x)
        e = np.convolve(np.abs(y), np.ones(200) / 200, 'same'); on = np.flatnonzero(e > e.max() * .04); y = y[max(0, on[0] - 300):on[-1] + 900]
        F = np.fft.rfft(y, len(y) + 4096); f = np.fft.rfftfreq(len(y) + 4096, 1 / r)
        F *= 1 / np.sqrt(1 + (320 / np.maximum(f, 1)) ** 6) / np.sqrt(1 + (f / 3300) ** 8) * (1 + .7 * np.exp(-((f - 1900) / 700) ** 2))
        y = np.fft.irfft(F)[:len(y)]; y /= np.sqrt((y[np.abs(y) > np.abs(y).max() * .1] ** 2).mean()); y = np.tanh(y * .95)
        y += np.random.default_rng(len(y)).normal(0, .006, len(y)); k = 200; y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k); y *= .8
        raw = y.astype(np.float32).tobytes(); cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(r), '-ac', '1', '-i', '-']
        p = f'{OUT}/say_{lang}_{key}.bin'; subprocess.run(cmd + ['-ar', '22050', '-b:a', '40k', '-f', 'mp3', p], input=raw, check=True); total += os.path.getsize(p)
        if WAV: subprocess.run(cmd + ['-ar', '16000', f'{WAV}/{lang}_{key}.wav'], input=raw, check=True)
print(2 * len(L), 'lines,', total // 1024, 'KB')
if WAV: import json; json.dump({k: v for k, v in L.items()}, open(f'{WAV}/lines.json', 'w'), ensure_ascii=False)
