# Stopwatch

A tile app for Volvo Sensus head units (IHU): Windows CE 7 on ARM, Qt 5.1.0, 768x1024 portrait. PackageID `0x000000B6`: never change it.
**Read `kit/AGENTS.md` first**: the kit (`kit/`, a pinned submodule of sensus-kit) has the view program, the build, the simulator, and the rules that keep a unit working. They hold here.

## Layout

- `qml/main.qml`: the page. `import QtQuick 2.0` and ES5 only. `Button.qml` here replaces the kit's. The look follows the unit's own screens: `icons/draw.py` draws the icons and the surfaces (`qml/pics`), each as high as what it is for; only the width may be stretched, or the fine lines blur. No old reserved word (`long`, `int`, `final`, ...) as a name: the unit's Qt then does not load the page, the PC's does; the test `words` looks for them.
- `host/`: the program's side, if any: `page.def` names the page's signals and the function for each; `*.c` and `*.cpp` have those functions and the moments of `kit/host/tile.h` (`on_start`, `on_beat`, ...).
- `app.conf`: name, ID and version, for the manifest and the program.
- `tests/run.py`: the program in the simulator and the page in the PC's Qt, with `kit/sim/ihu_app.py`.
- `site/page.json`: the texts and pictures of the landing page, which `kit/tools/ihu-site.py` makes with `app.conf` and GitHub serves on each push to `main` (`.github/workflows/pages.yml`). `make site` makes it in `build/site`. Keep it true to the README: what it does, and what has run in a car.
- `host/keep.cpp`: keeps the watch on the disk, since the unit may end an app at any moment; the moments `on_start`, `on_beat`, `on_shown`, `on_end` are there. The test `kept` must stay.
- `make shots` makes the pictures of the README: copy `build/shots/*.png` to `images/`.
- `kit/`: never edit it here. Change the kit in its own repository, then move the pin: `git -C kit fetch && git -C kit checkout <commit> && git add kit`.

## Build and test

```sh
git submodule update --init      # once per clone
make test                        # 9 PASS lines; ONLY="..." for some; pictures in build/test
make test KIT=../sensus-kit      # against a kit that is being changed
make run                         # by hand in the simulator
```

A pass says nothing about a car: say "simulator only" of a version until somebody reports a run in a car, with the IHU version.

## Release

`kit/skills/sensus-kit/scripts/release.py` has the steps and checks them: version in `app.conf`, `CHANGELOG.md`, tests, a tag `v<VersionName>`, the package. Ask the maintainer before a tag is pushed or a package goes to the store.
Versions up to 0.1.6-beta were made in `sensus-slint` and have their tags there (`stopwatch-<version>`); the first one from here is the next.
