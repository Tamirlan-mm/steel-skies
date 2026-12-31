"""Many tests at once on a machine with room for them, out of the packs of a finished game.

    python many.py <godot> <game .pck> <data folder> <tests folder> <out folder> <how many at once> <jobs file> [seconds each may take]

A line of the jobs file: <frames a second> <test> <its arguments>. A test that must draw has "draw 1920x1080" before that.
Frames a second 0: by the wall clock, for those that talk to each other.
Every job has a profile of its own under the out folder: the player's settings are never touched. They run below the
usual priority, so the machine stays usable. A job that draws has its window beyond the edge of the screen, and one whose
script has fallen over is ended after a while of silence: an empty window must not stand on the desk of the machine's owner.
"""
import os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

godot, pck, data, tests, out, n, jobs = [os.path.abspath(a) if i in (0, 1, 2, 3, 4, 6) else a for i, a in enumerate(sys.argv[1:8])]
limit = float(sys.argv[8]) if len(sys.argv) > 8 else 540
LOW = {'creationflags': subprocess.BELOW_NORMAL_PRIORITY_CLASS} if os.name == 'nt' else {}
end = time.time() + limit
# The game's own settings ask for the whole screen, and --windowed does not talk them out of it. What stands in this file
# beside the pack does: the window is born small and without the keyboard, and with.gd takes it off the screen at once.
OVER = os.path.join(os.path.dirname(pck), 'override.cfg')
BORN = '[display]\nwindow/size/mode=0\nwindow/size/no_focus=true\nwindow/size/initial_position_type=0\nwindow/size/initial_position=Vector2i(20000, 20000)\n'


def run(i, line):
    w = line.split(); draw = w.pop(0) == 'draw' if w[0] == 'draw' else False; size = w.pop(0) if draw else ''
    fps, test, args = w[0], w[1], [a.replace('{out}', out) for a in w[2:]]; name = re.sub(r'[^\w.-]+', '_', '_'.join([test] + w[2:]))[:70]; home = os.path.join(out, 'home', str(i)); os.makedirs(home, exist_ok=True)
    env = dict(os.environ, APPDATA=home, XDG_DATA_HOME=home, LONG='1', WITH_DATA=data, WITH_TEST=os.path.join(tests, test + '.gd')); log = os.path.join(out, name + '.txt'); t = time.time()
    cmd = [godot, '--main-pack', pck] + (['--resolution', size] if draw else ['--headless']) + os.environ.get('EXTRA', '').split() + ['--audio-driver', 'Dummy'] + (['--fixed-fps', fps] if fps != '0' else []) + ['--script', os.path.join(tests, 'with.gd'), '--'] + args
    with open(log, 'w', encoding='utf-8') as f:
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, **LOW)
        long = quiet = 0; stop = max(time.time() + 5, end)
        while (code := p.poll()) is None:
            time.sleep(.25); now = os.path.getsize(log); quiet = quiet + .25 if now == long else 0; long = now
            if time.time() > stop: code = 'too long'
            elif quiet > 20 and 'SCRIPT ERROR' in open(log, encoding='utf-8', errors='replace').read(): code = 'fell'
            if code is not None: p.kill(); p.wait(); break
    text = open(log, encoding='utf-8', errors='replace').read(); last = [l for l in text.split('\n') if l.strip() and 'ObjectDB' not in l and 'at: ' not in l and 'still in use' not in l][-1:]
    return f"{code!s:>8} {time.time() - t:4.0f} s  {name}  {'SCRIPT ERROR  ' if 'SCRIPT ERROR' in text else ''}{(last or [''])[0].strip()[:150]}"


if os.name == 'nt':
    with open(OVER, 'w') as f: f.write(BORN)
try:
    with ThreadPoolExecutor(int(n)) as pool:
        sys.stdout.reconfigure(encoding='utf-8')
        lines = [l.strip() for l in open(jobs, encoding='utf-8') if l.strip() and not l.startswith('#')]
        for r in pool.map(lambda q: run(*q), enumerate(lines)): print(r, flush=True)
finally:
    if os.name == 'nt': os.remove(OVER)          # the game that lies there is started for itself as well
