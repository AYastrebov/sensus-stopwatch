#!/usr/bin/env python3
"""The pictures of the README, from main.qml in the PC's Qt with made-up contents.

  shots.py package-folder/ output-folder/"""
import os
import sys
import time
from pathlib import Path
for k in ('QT_SCALE_FACTOR', 'QT_SCREEN_SCALE_FACTORS', 'QT_FONT_DPI'): os.environ.pop(k, None)
os.environ.update(QT_ENABLE_HIGHDPI_SCALING='0', QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software')
from PySide6.QtCore import QPoint, QRect, QUrl
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtQuick import QQuickView

pkg, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
app, view = QGuiApplication([]), QQuickView()
view.setResizeMode(QQuickView.SizeRootObjectToView)
view.resize(768, 1024)
view.setSource(QUrl.fromLocalFile(str(pkg / 'qml/main.qml')))
page = view.rootObject()


def put(**v):
    for k, x in v.items(): page.setProperty(k, x)


def shot(name, full, over=None):
    x, y, w, h, banner = (10, 56, 748, 856, 0) if full else (8, 499, 748, 397, 179)
    put(placeX=x, placeY=y, placeWidth=w, placeHeight=h, full=full, banner=banner)
    end = time.time() + 0.3
    while time.time() < end: app.processEvents(); time.sleep(0.01)
    im = view.grabWindow().copy(QRect(x, y - banner, w, h + banner))
    if over: p = QPainter(im); p.drawImage(QPoint(0, 0), over); p.end()
    im.save(str(out / f'{name}.png'))


view.show()
for n, lap, total in ((1, 62340, 62340), (2, 58910, 121250), (3, 60020, 181270), (4, 59480, 240750)): put(backLap=lap, backTotal=total, backNumber=n)
put(backElapsed=265260, back=2)
shot('stopwatch-tile', 0); shot('stopwatch-full', 1)
sys.stdout.flush()
os._exit(0)
