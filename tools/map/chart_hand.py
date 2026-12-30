"""What has been written on the two sheets by hand, with an indelible pencil: the names in the two other languages, and in every square of the
grid its number as it goes over the radio, for the frame with the printed figures lies outside of what is seen in a fight.

    python tools/map/chart_hand.py <assets/places/malinava, for the chart_*.json> <out folder>  ->  chart_heer_hand.png, chart_rkka_hand.png and .json

Red: the first of `words` in the .json, green: the second, blue: the squares. Only the strip of land that can come before the eye.
"""
import json, math, os, sys
import numpy as np
import sheet as S, grids
from sheet import cairo, write
from malinava_far import NAMES_DE, NAMES_RU, HEIGHTS_DE, HEIGHTS_RU
src, out = sys.argv[1:3]
LAND = (-4600., -2100., 4600., 2100.)                    # x, z, x, z

# printed -> the two others; then where the hand has put it when there is no room right under the print: mm to the right and down
HEER = {       # printed in the German lettering of 1944: Russian, English
    'Malinava': ('Малиновка', 'Malinovka'), 'Maz-': ('Малые', 'Little'), '-Kokini': ('Кокины', 'Kokiny'), 'Liel-': ('Большие', 'Great'), 'Buksti': ('Букшты', 'Bukshty'), 'Silacirsi': ('Сило-Цирши', 'Silo-Tsirshi'),
    'Lapazini': ('Лапазини', 'Lapazini'), 'Siliņi': ('Силини', 'Silini'), 'Krivani': ('Криваны', 'Krivany'), 'Kokani': ('Коканы', 'Kokany'), 'Zaļa Pušča': ('Зелёная Пуща', 'Green Forest'), 'Zaļumi': ('Залюми', 'Zalumi'),
    'Pušča': ('Пуща', 'Pushcha'), 'Rozes': ('Розес', 'Rozes'), 'W. W.': ('лесник', 'forester'), 'Bombizi': ('Бомбизи', 'Bombizi'), 'Tirumi': ('Тируми', 'Tirumi'), 'Kuzmina': ('Кузьмина', 'Kuzmina'), 'Makarovka': ('Макаровка', 'Makarovka'),
    'Silkina': ('Силкина', 'Silkina'), 'Kurpniski': ('Курпники', 'Kurpniki'), 'Bondariski': ('Бондаришки', 'Bondarishki'), 'Ladi': ('Лады', 'Lady'), 'Derbaki': ('Дербаки', 'Derbaki'), 'Junciski': ('Юнциски', 'Yuntsiski'),
    'Jaunporečje': ('Новое Поречье', 'New Porechye'), 'Makarenti': ('Макаренята', 'Makarenyata'), 'Strodi': ('Стродишки', 'Strodishki'), 'Kriškani': ('Крышкино', 'Kryshkino'), 'Strojenka': ('Строенка', 'Stroyenka'), 'Vecsela': ('Вецеле', 'Vetsele'),
    'Jakumi': ('Якуми', 'Yakumi'), 'Alksni': ('Алксни', 'Alksni'), 'Paberži': ('Пабержи', 'Paberzhi'), 'Viselki': ('Выселки', 'Vyselki'), 'Rubeniški': ('Рубенишки', 'Rubenishki'), 'Vectokari': ('Вецтокари', 'Vetstokari'),
    'Novoselci': ('Новосельцы', 'Novoseltsy'), 'Zušani': ('Зусаны', 'Zusany'), 'Vasiļevo': ('Василево', 'Vasilevo'), 'Jakubina': ('Якубина', 'Yakubina'), 'Vasiļeva': ('Василева', 'Vasileva'), 'Sauri': ('Саури', 'Sauri'), 'Buļi': ('Були', 'Buli'),
    'Liksnjanka': ('р. Ликснянка', 'Liksnyanka'), 'Kleini': ('р. Клен', 'Klen brook')}
RKKA = {       # printed in Russian: German, as the staffs spelt it, English
    'Малиновка': ('Malinowka', 'Malinovka'), 'Рогачевка': ('Rogatschewka', 'Rogachevka'), 'Новое Поречье': ('Neu-Poretschje', 'New Porechye'), 'Макаренята': ('Makarenjata', 'Makarenyata'), 'Стродишки': ('Strodischki', 'Strodishki'),
    'Крышкино': ('Kryschkino', 'Kryshkino'), 'Кокины–': ('Kokiny', 'Kokiny'), 'Мал.': ('Klein', 'Little'), 'Бол.': ('Groß', 'Great'), 'Букшты': ('Bukschty', 'Bukshty'), 'Сило-Цирши': ('Silo-Zirschi', 'Silo-Tsirshi'), 'Криваны': ('Kriwany', 'Krivany'),
    'Були': ('Buli', 'Buli'), 'Старина': ('Starina', 'Starina'), 'Рубенишки': ('Rubenischki', 'Rubenishki'), 'Выселки': ('Wysselki', 'Vyselki'), 'Новоселье': ('Nowosselje', 'Novoselye'), 'Зусаны': ('Susany', 'Zusany'), 'Якубина': ('Jakubina', 'Yakubina'),
    'Василева': ('Wassilewa', 'Vasileva'), 'Бондаришки': ('Bondarischki', 'Bondarishki'), 'Гудишки': ('Gudischki', 'Gudishki'), 'Застенки': ('Sastenki', 'Zastenki'), 'Бомбизи': ('Bombisi', 'Bombizi'), 'Кузьмина': ('Kusmina', 'Kuzmina'),
    'Курпники': ('Kurpniki', 'Kurpniki'), 'Юнциски': ('Junziski', 'Yuntsiski'), 'Вецеле': ('Wezele', 'Vetsele'), 'Ф. Болотки': ('Vw. Bolotki', 'Bolotki farm'), 'Ф. Василево': ('Vw. Wassilewo', 'Vasilevo farm'), 'Ф. Строение': ('Vw. Strojenije', 'Stroyeniye farm'),
    'Ф. Крейпаны': ('Vw. Kreipany', 'Kreypany farm'), 'Фл.': ('Vw.', 'farm'), 'Антонишки': ('Antonischki', 'Antonishki'), 'Шавры': ('Schawry', 'Shavry'), 'Ломы': ('Lomy', 'Lomy'), 'Каз.': ('Kaserne', 'barracks'), 'Оз. Берно': ('Berno-See', 'Lake Berno'),
    'Б.': ('Bude', 'hut'), 'Малин.': ('Malin.', 'Malin.'), 'Курп.': ('Kurp.', 'Kurp.'), 'Р. Ликснянка': ('Liksnjanka', 'Liksnyanka'), 'Р. Клен': ('Klen', 'Klen brook'), 'Р. Стропи': ('Stropi', 'Stropi')}
PLACE = {'heer': {'Bondariski': (.2, -2.15), 'Maz-': (-.3, -2.1), '-Kokini': (.5, -2.1), 'Liel-': (0, -2.1), 'Strodi': (.4, -2.1), 'Kleini': (2.6, 1.2), 'Liksnjanka': (4., .2)},
         'rkka': {'Р. Клен': (5.2, 4.), 'Р. Ликснянка': (6., 1.), ('Каз.', 0): (.8, 2.5), 'Мал.': (-4.6, -2.6), 'Бол.': (.2, 2.6), 'Кокины–': (-.4, -2.7)}}        # else under the print, on the Russian sheet over it: the households stand below
PRINTED = {'heer': [(t, x, z, k) for t, x, z, _, k in NAMES_DE] + [('Liksnjanka', -4300, 2060, 2), ('Kleini', -520, -2050, 2)],
           'rkka': [(q[0], q[1], q[2], 3 if f == 'bold' else 1) for f, l in NAMES_RU.items() if f != 'river' for q in l] + [(t, *l[0], 2) for t, l in NAMES_RU['river']]}
# every word that is printed: x, z of its foot, x where it ends; the hand writes the squares beside them
TAKEN = {'heer': [(x, z, x2) for _, x, z, x2, _ in NAMES_DE] + [(x - 60, z + 40, x + 420) for _, x, z, _ in HEIGHTS_DE],
         'rkka': [(q[1], q[2], q[3]) for f, l in NAMES_RU.items() if f != 'river' for q in l] + [(q[5] - 60, q[6], q[5] + 60) for q in NAMES_RU['bold'] if q[4]] + [(x - 60, z + 40, x + 320) for _, x, z, _ in HEIGHTS_RU]}
HOW = {'heer': dict(ppm=38., cap=(0, 1.0, 1.12, 1.3), under=1.75, square=.95, g=grids.GERMAN, km=2, words=('ru', 'en'), print='de', table=HEER),
       'rkka': dict(ppm=22., cap=(0, 1.75, 1.75, 2.05), under=2.75, over=-3., square=1.55, g=grids.SOVIET, km=1, words=('de', 'en'), print='ru', table=RKKA)}


def sheet(army):
    h = HOW[army]; d = json.load(open(f'{src}/chart_{army}.json')); mm = d['mm']; M = np.array(d['uv']) * np.array(mm)[:, None]; at = lambda x, z: tuple(M @ (x, z, 1.))
    c = np.array([at(x, z) for x in LAND[::2] for z in LAND[1::2]]); x0, y0, x1, y1 = (float(v) for v in (*np.floor(c.min(0)), *np.ceil(c.max(0)))); p = h['ppm']; W, H = int((x1 - x0) * p), int((y1 - y0) * p)
    inks = [cairo.ImageSurface(cairo.FORMAT_A8, W, H) for _ in range(3)]; cx = [cairo.Context(s) for s in inks]
    for q in cx: q.scale(p, p); q.translate(-x0, -y0)
    names = []; taken = [(at(x, z)[0], at(x, z)[1] - h['cap'][3] * 1.3, at(x2, z)[0], at(x, z)[1]) for x, z, x2 in TAKEN[army]]; R = np.random.default_rng(3); seen = {}
    for t, x, z, k in PRINTED[army]:
        X, Y = at(x, z); n = seen[t] = seen.get(t, -1) + 1; dx, dy = PLACE[army].get((t, n), PLACE[army].get(t, (.2, h['under'] if k < 3 or army == 'heer' else h['over']))); X += dx; Y += dy; both = h['table'][t]
        for q, w in zip(cx, both): wide = write(q, 'hand', w, X, Y, h['cap'][k], bold=.085 * h['cap'][k], space=.03 * h['cap'][k], turn=-.035 + R.normal(0, .008)); taken.append((X, Y - h['cap'][k], X + wide, Y + .3 * h['cap'][k]))
        names.append({'at': [X, Y], h['print']: t, **dict(zip(h['words'], both))})
    # the squares: in the lower left corner of each; where they are two kilometres wide in the upper right one as well
    e0, n0 = grids.grid(h['g'], 0, 0); s = h['km']; cap = h['square']
    for e in range(int(e0 // 1000) - 6, int(e0 // 1000) + 6):
        for n in range(int(n0 // 1000) - 4, int(n0 // 1000) + 5):
            if e % s or n % s: continue
            t = '%02d/%02d' % (e % 100, n % 100) if army == 'heer' else '%02d%02d' % (n % 100, e % 100)
            for corner in (0, 1)[:s]:
                X, Y = at(*(float(v) for v in grids.ungrid(h['g'], (e + corner * s) * 1000., (n + corner * s) * 1000.))); X += cap * (-.35 if corner else .35); Y += cap * (1.35 if corner else -.4)
                for i in range(30):                      # along the line to the first free place, else in a second row, a third
                    x_, y_ = X + cap * .7 * (i % 10) * (-1 if corner else 1), Y + cap * 1.6 * (i // 10) * (1 if corner else -1); a, b = (x_ - 2.9 * cap, x_) if corner else (x_, x_ + 2.9 * cap)
                    if not any(a < q[2] and b > q[0] and y_ - cap < q[3] and y_ > q[1] for q in taken): X, Y = x_, y_; break
                write(cx[2], 'note', t, X, Y, cap, bold=.075 * cap, anchor=corner)
    a = []
    for i, q in enumerate(inks):
        q.flush(); v = np.ndarray((H, q.get_stride()), 'u1', q.get_data())[:, :W].astype('f4') / 255; g = S.noise(v.shape, .045 * p, 40 + i) * .10 + S.noise(v.shape, .5 * p, 50 + i) * .05; a.append(np.clip(v * (.90 + g), 0, 1))      # the grain of the paper takes the lead unevenly
    from PIL import Image
    f = f'{out}/chart_{army}_hand'; Image.fromarray((np.dstack(a) * 255 + .5).astype('u1')).save(f + '.tmp.png', optimize=True); os.replace(f + '.tmp.png', f + '.png')
    json.dump(dict(rect=[x0, y0, x1, y1], print=h['print'], words=list(h['words']), names=names), open(f + '.tmp.json', 'w'), ensure_ascii=False, indent=1); os.replace(f + '.tmp.json', f + '.json'); print(army, W, H, os.path.getsize(f + '.png'))


for army in HOW: sheet(army)
