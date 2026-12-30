#!/usr/bin/env python3
"""Runs the built program in sim/ihu-tile-sim.py, and qml/ in the PC's Qt 6 with a stand-in for the host.

  run.py package-folder/ output-folder/

It does not show that a car accepts the app, or that Qt 5.1 loads the QML."""
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

for k in ('QT_SCALE_FACTOR', 'QT_SCREEN_SCALE_FACTORS', 'QT_FONT_DPI'):
    os.environ.pop(k, None)                               # the desktop's own scaling
os.environ['QT_ENABLE_HIGHDPI_SCALING'] = '0'
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ.setdefault('QT_QUICK_BACKEND', 'software')
pkg, out = Path(sys.argv[1]), Path(sys.argv[2])
KIT = Path(os.environ.get('KIT') or Path(__file__).resolve().parents[1] / 'kit')
SIM = KIT / 'sim/ihu-tile-sim.py'
sys.path.insert(0, str(SIM.parent))
import ihu_logs  # noqa: E402
import ihu_loop  # noqa: E402
import ihu_trouble  # noqa: E402
LIFE = '--state 0.3,3 --signal 1,wantsFullScreen --state 2,3 --state 3,2 --state 4,3 --exit-after 6 '
SEEN = ['place 8,320 748 x 576, free from 8,499, state 3', 'asking for full screen', 'state 4', 'hidden', 'first frame', "tile text 'Stopwatch'"]
SCENES = {
    'a9': (LIFE + '--cpu a9', SEEN),
    'a15': (LIFE + '--cpu a15', SEEN),
    'no-hmi': ('--without iviextension.dll --exit-after 3', ['IVIExtension.dll: error', 'state 4', 'first frame']),
}


def scene(name):
    args, want = SCENES[name]
    root = out / name / 'root'
    (root / 'UH1').mkdir(parents=True)
    (root / 'HDD3/homebrew/logs/Stopwatch').mkdir(parents=True)
    (root / 'HDD3/Qt/0x000000B6/data').mkdir(parents=True)
    (root / 'HDD3/homebrew/logs/Stopwatch/view.log').write_bytes('the run before'.encode('utf-16-le'))
    p = subprocess.run([str(SIM), str(pkg / 'stopwatch.exe'), '--id', '0xB6', '--root', str(root), *args.split()],
                       capture_output=True, text=True, timeout=60)
    log = p.stdout + p.stderr
    (out / name / 'log.txt').write_text(log)
    bad = [ln for ln in log.splitlines() if re.search('PROBLEM|ERROR|NOT ', ln)] + [f'exit code {p.returncode}'] * bool(p.returncode)
    bad += [f'no {t!r} in the log' for t in want if t not in log]
    if not (root / 'UH1/Stopwatch.log').exists():
        bad.append('the log is not on the USB stick')
    f = root / 'UH1/Stopwatch-before.log'
    if not f.exists() or f.read_bytes() != 'the run before'.encode('utf-16-le'):
        bad.append('the log of the run before is lost')
    return bad


def kept():
    """what the program gives back to main.qml after it was ended"""
    bad = []

    def run(where, args, uptime=600):
        root = out / 'kept' / where
        root.mkdir(parents=True, exist_ok=True)
        p = subprocess.run([str(SIM), str(pkg / 'stopwatch.exe'), '--id', '0xB6', '--root', str(root), '--uptime', str(uptime), *args.split()], capture_output=True, text=True, timeout=60)
        log = p.stdout + p.stderr
        with (out / 'kept' / f'{where}.txt').open('a') as f: f.write('---- a start\n' + log)
        bad.extend(f'{where}: {ln}' for ln in log.splitlines() if re.search('PROBLEM|ERROR', ln))
        return [(k, int(v)) for k, v in re.findall(r'main.qml gets (\w+) (\d+)', log)]

    def expect(what, got, want):
        if got != want: bad.append(f'{what}: {got}, not {want}')

    def between(what, got, low, high, back):
        d = dict(got)
        if d.get('back') != back or not low <= d.get('backElapsed', -1) <= high: bad.append(f'{what}: {got}, not back {back} with {low} to {high} ms')

    LAPS = '--signal 1,lapped,1,700,700 --signal 1.1,kept,1,700,now --signal 1.2,lapped,2,100,800 --signal 1.3,kept,0,900,now '
    BACK = [('backLap', 700), ('backTotal', 700), ('backNumber', 1), ('backLap', 100), ('backTotal', 800), ('backNumber', 2), ('backElapsed', 900), ('back', 1)]

    def stopped():
        expect('a first start', run('stopped', LAPS + '--exit-after 2'), [])
        expect('stopped, ended by force', run('stopped', '--exit-after 1'), BACK)
        expect('stopped, after a restart of the unit', run('stopped', '--exit-after 1', 90), BACK)
        for f in (out / 'kept/stopped').rglob('watch.?'): f.write_bytes(f.read_bytes()[:-9] + b'\xff' * 9)
        expect('damaged files', run('stopped', '--exit-after 1'), [])

    def reset():
        run('reset', LAPS + '--signal 1.5,kept,0,0,now --exit-after 2')
        expect('after a reset', run('reset', '--exit-after 1'), [])

    def running():
        run('running', '--signal 1,kept,1,5000,now --exit-after 2')
        between('running, ended by force', run('running', '--exit-after 1', 620), 24000, 28000, 2)

    def closed():
        run('closed', '--signal 1,kept,1,5000,now --close-at 3')
        between('running, closed, then a restart of the unit', run('closed', '--exit-after 1', 90), 6900, 7300, 1)

    def hidden():
        run('hidden', '--state 0.3,3 --signal 1,kept,1,5000,now --state 3,2 --exit-after 4')
        between('running, hidden, then a restart of the unit', run('hidden', '--exit-after 1', 90), 6800, 7600, 1)

    def power():
        run('power', '--signal 0.5,kept,1,0,now --exit-after 33')
        between('running, no power, then a restart of the unit', run('power', '--exit-after 1', 90), 25000, 31500, 1)

    with ThreadPoolExecutor(6) as pool:
        for f in [pool.submit(g) for g in (stopped, reset, running, closed, hidden, power)]: f.result()
    return bad


def words():
    """The unit's Qt 5.1 does not load a page that has one of JavaScript's old reserved words as a name; the PC's Qt does"""
    old = 'abstract boolean byte char class double enum export extends final float goto implements int interface long native package private protected public short static super synchronized throws transient volatile'
    bad = []
    for f in sorted((pkg / 'qml').glob('*.qml')):
        text = re.sub(r'"(?:[^"\\\n]|\\.)*"|//[^\n]*|/\*.*?\*/', lambda m: '\n' * m[0].count('\n'), f.read_text(), flags=re.S)
        text = re.sub(r'\bproperty\s+(double|int)\b|\bsignal\s+\w+\([^)]*\)|(?<=\.)\w+', '', text)      # types, and what comes after a dot
        bad += [f'{f.name}:{text[:m.start()].count(chr(10)) + 1}: {m[0]}' for m in re.finditer(rf'\b({"|".join(old.split())})\b', text)]
    return bad


def qml():
    from PySide6.QtCore import QObject, QPoint, Qt, QUrl, qInstallMessageHandler
    from PySide6.QtGui import QColor, QGuiApplication
    from PySide6.QtQuick import QQuickView
    from PySide6.QtTest import QTest
    said, asked, bad = [], [], []
    qInstallMessageHandler(lambda kind, _, text: said.append(text))
    app = QGuiApplication([])
    view = QQuickView()
    view.setResizeMode(QQuickView.SizeRootObjectToView)
    view.resize(768, 1024)
    view.setColor(QColor('#4060a0'))                      # what is behind the window
    view.setSource(QUrl.fromLocalFile(str((pkg / 'qml/main.qml').resolve())))
    root = view.rootObject()
    if not root:
        return ['main.qml does not load', *said]
    root.wantsFullScreen.connect(lambda: asked.append(1))
    keeps, laps = [], []
    if not hasattr(root, 'kept'): return ['main.qml does not tell what is to be kept']
    root.kept.connect(lambda *a: keeps.append(a))
    root.lapped.connect(lambda *a: laps.append(a))
    now = [2 ** 31 - 3000]                                # the host's clock wraps around during the test

    def wait(ms, step=20):
        for _ in range(ms // step):
            now[0] += step
            root.setProperty('tick', (now[0] + 2 ** 31) % 2 ** 32 - 2 ** 31)
        app.processEvents()

    def place(x, y, w, h, full):
        for k, v in zip(('placeX', 'placeY', 'placeWidth', 'placeHeight', 'full', 'banner'), (x, y, w, h, full, 0 if full else 179)):
            root.setProperty(k, v)
        app.processEvents()

    def tap(name):
        b = root.findChild(QObject, name)
        c = b.mapToScene(b.boundingRect().center())
        QTest.mouseClick(view, Qt.LeftButton, Qt.NoModifier, QPoint(int(c.x()), int(c.y())))

    def expect(what, got, want):
        if got != want: bad.append(f'{what}: {got}, not {want}')

    def shot(name):
        im = view.grabWindow()
        im.save(str(out / f'{name}.png'))
        return im

    wait(100)
    place(8, 499, 748, 397, 0)
    view.show()
    wait(100)
    expect('at first', root.property('clockText'), '00:00.00')
    im = shot('tile-idle')
    expect('picture size', (im.width(), im.height()), (768, 1024))
    expect('inside the tile', im.pixelColor(12, 890).name(), '#0a0a0a')
    expect('the banner', im.pixelColor(12, 325).name(), '#111111')
    if not any(im.pixelColor(x, y).lightness() > 200 for x in range(150, 400) for y in (385, 390, 395)): bad.append('no title in the banner')
    for x, y in ((4, 600), (300, 315), (300, 900)):
        expect(f'outside the tile at {x},{y}', im.pixelColor(x, y).name(), '#4060a0')
    tap('fullScreen')
    expect('asked for full screen', len(asked), 1)
    tap('startStop'); wait(2000); tap('lapReset'); wait(3240); tap('lapReset')
    expect('running over the wrap', root.property('clockText'), '00:05.24')
    shot('tile-running')
    now[0] += 60000; wait(20)                             # hidden for a minute: the host sends no ticks
    expect('after a hidden minute', root.property('clockText'), '01:05.26')
    place(10, 56, 748, 856, 1)
    tap('lapReset')
    expect('laps', root.property('lapCount'), 3)
    tap('startStop'); wait(5000)
    expect('stopped', root.property('clockText'), '01:05.26')
    shot('full-stopped')
    tap('startStop'); wait(1000)
    expect('going on', root.property('clockText'), '01:06.26')
    now[0] += 3600000; wait(20)
    expect('over an hour', root.property('clockText'), '1:01:06.28')
    shot('full-hour')
    tap('startStop'); tap('lapReset')
    expect('Reset asks first', (root.property('asking'), root.property('lapCount')), (True, 3))
    shot('full-sure')
    wait(200); tap('lapReset')
    expect('a double tap wipes nothing', root.property('lapCount'), 3)
    wait(3200); expect('the question goes', root.property('asking'), False)
    tap('lapReset'); tap('startStop'); tap('startStop')
    expect('Start takes the question back', (root.property('asking'), root.property('lapCount')), (False, 3))
    tap('lapReset'); wait(600); tap('lapReset')
    expect('reset', (root.property('clockText'), root.property('lapCount')), ('00:00.00', 0))
    expect('laps told to the host', laps, [(1, 2000, 2000), (2, 3240, 5240), (3, 60020, 65260)])
    expect('changes told to the host', [k[:2] for k in keeps], [(1, 0), (1, 2000), (1, 5240), (1, 65260), (0, 65260), (1, 65260), (0, 3666280), (1, 3666280), (0, 3666280), (0, 0)])
    for n, lap, total in ((4, 1000, 9000), (5, 500, 9500)):
        for k, v in (('backLap', lap), ('backTotal', total), ('backNumber', n)): root.setProperty(k, v)
    root.setProperty('backElapsed', 12000)
    root.setProperty('back', 2)
    wait(1000)
    expect('given back, running', (root.property('running'), root.property('clockText'), root.property('lapCount')), (True, '00:13.00', 5))
    tap('lapReset')
    expect('the lap goes on where it was', laps[-1], (6, 3500, 13000))
    shot('full-given-back')
    return bad + said


shutil.rmtree(out, ignore_errors=True)
with ThreadPoolExecutor(4) as pool:
    more, saves = pool.submit(ihu_loop.check, pkg, out / 'loop'), pool.submit(kept)
    results = dict(zip(SCENES, pool.map(scene, SCENES)))
    results['loop'], results['kept'] = more.result(), saves.result()
results['trouble'] = ihu_trouble.check(pkg, out / 'trouble')
results['logs'] = ihu_logs.check(pkg, out / 'logs')
results['words'] = words()
results['qml'] = qml()
for name, bad in results.items():
    print('PASS' if not bad else 'FAIL', name, *bad, sep='  ')
sys.stdout.flush()
os._exit(int(any(results.values())))
