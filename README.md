# Stopwatch

A stopwatch with lap times for Volvo Sensus head units (IHU). **Beta. No car has run it yet:** it was tried on a PC only, in a simulator and in an emulation of the head unit.

**[A short tour is on its page](https://ayastrebov.github.io/sensus-stopwatch/).**

> [!CAUTION]
> Unofficial software can permanently damage a head unit. You use this at your own risk, and only while parked.

| Open tile | Full screen |
|---|---|
| ![Open tile](images/stopwatch-tile.png) | ![Full screen](images/stopwatch-full.png) |

The open tile is from the PC simulator, the full screen from the unit's own system in an emulator.

The open tile has start, stop, lap, reset and the last lap; full screen lists all laps, each with its own time and the total. Reset asks once more
before it wipes the time. The app goes on
counting while the tile is closed, and a correction of the car's clock does not change it. The unit may still end an app it needs the
memory of: opened again, the stopwatch goes on as if it had run all the time. After a restart of the unit it comes back stopped, at the last time it saved,
which is at most half a minute old. If Homebrew starts it with the car and it fails early three times in a row, it does nothing during the unit's first five minutes; an update gets a new try.

The app is `qml/`: QtQuick 2.0 for the unit's Qt 5.1. The program the unit starts is the kit's (`kit/host/tile.cpp`): it opens the window, answers the
HMI, and gives the QML its place on the screen; `host/keep.cpp` adds a clock and keeps the time on the disk. It writes a log to
`\HDD3\homebrew\logs\Stopwatch`, the folder that homebrew apps share, with the nine runs before it. Other apps can read it, and RemoteLogger sends it to its owner's server if you set that up. With a USB stick plugged in while
the app is open, the log is on the stick as `Stopwatch.log`, and that of the run before as `Stopwatch-before.log`.

## Install

With [Homebrew](https://github.com/aaayd/SPAppstore) on the unit: **Repositories**, **Add repository**, type `AYastrebov/sensus-apps`, **Add**. Then **Apps**, **Stopwatch**, **Install**, while parked. It is listed for the IHU 3.2.
Versions that are still being tried are on the repository's `beta` branch: the **Branch** button under it.
The package of each version is also on the [releases](../../releases) page, as the zip that Homebrew takes; there is no file for a USB stick. [What changed in each version](CHANGELOG.md).
Read [what to know first](https://github.com/AYastrebov/sensus-apps#readme), above all with an IHU 3.0 or 3.1.

## Building

On Linux, with clang, lld, llvm, make, Python 3 and uv. The view program, the build and the simulator are [sensus-kit](https://github.com/AYastrebov/sensus-kit), pinned in `kit/`:

```sh
git clone --recursive https://github.com/AYastrebov/sensus-stopwatch
make            # build/pkg, the package
make test       # the program in the simulator, also with a unit that fails; the QML in the PC's Qt
make dist       # the package as a zip
```

## Licence

[MIT](LICENSE), with [other people's parts](THIRD-PARTY.md).
