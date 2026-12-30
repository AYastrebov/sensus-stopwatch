# Changes

Each version says what it was tried on: a car with its IHU version, or the simulator only.

## 0.1.9-beta, 2026-12-30

No car has run this version: tried on a PC only, in a simulator and in an emulation of the head unit.

- A new look, made after the unit's own screens: black with fine lines, shaded buttons and rows. The time is blue while it runs, and **Stop** has a lit bar. What the buttons do is the same; the one for full screen has a sign instead of a name.
- A new icon: a white line drawing, as the unit's own.
- A long list of laps shows how far it is scrolled.

## 0.1.8-beta, 2026-12-30

No car has run this version: tried on a PC only, in a simulator and in an emulation of the head unit.

- Protected against a fault of the unit's own system, which can make an app skip a few instructions after a system call. It closed NES Player in the emulator; whether it happens in a car is not known. The program is a little larger for it.
- The log says which unit it is, an IHU 3.0 or one of the 3.2's kind, by the display driver in its Windows.

## 0.1.7-beta, 2026-12-27

Simulator only.

- A USB stick gets only what is new in the log every ten seconds, not the whole log again: writing it all held the thread that draws.
- The app is in a repository of its own, and its view program is the kit's (`kit/host/tile.cpp`), the same for Stopwatch, Files and NES Player. What it does is the same.

## 0.1.6-beta and before

In [sensus-slint](https://github.com/AYastrebov/sensus-slint), at the tag `stopwatch-0.1.6-beta` and the ones before it. Simulator only.
