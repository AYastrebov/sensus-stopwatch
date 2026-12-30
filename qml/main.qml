// SPDX-License-Identifier: MIT
// Stopwatch. The unit has Qt 5.1: QtQuick 2.0 and ES5 JavaScript only.
// The window covers the whole screen and is see-through; the kit's host/tile.cpp says which part of it is ours.
import QtQuick 2.0

Item {
    id: root
    width: 768
    height: 1024

    // set by the host
    property int placeX: 0
    property int placeY: 0
    property int placeWidth: 0
    property int placeHeight: 0
    property int banner: 0                  // the height above the place where the unit takes the touches
    property int full: 0
    property int tick: 0                    // milliseconds, wraps around: use differences only
    signal wantsFullScreen()

    // The host keeps these on the disk, because the unit may end the app at any moment (host/keep.h).
    signal kept(int running, int elapsed, int at)       // after every start, stop, lap and reset
    signal lapped(int number, int lap, int total)       // before the `kept` of that lap
    // What it had kept, given back at the start: each lap, the oldest first, and then the watch
    property int backLap: 0
    property int backTotal: 0
    property int backNumber: 0
    property int backElapsed: 0
    property int back: 0                                // 1 stopped, 2 running
    onBackNumberChanged: if (backNumber > 0) addLap(backNumber, backLap, backTotal)
    onBackChanged: if (back > 0) { elapsed = backElapsed; lastTick = tick; running = back === 2; }

    property bool running: false
    property int lastTick: 0
    property double elapsed: 0
    property double lapStart: 0
    property int lapCount: 0
    property string clockText: format(elapsed)
    property bool asking: false             // the first tap on Reset asks, the second one does it
    property int askedAt: 0

    onTickChanged: count()

    function count() {
        if (running) elapsed += (tick - lastTick) | 0;
        if (asking && ((tick - askedAt) | 0) > 3000) asking = false;
        lastTick = tick;
    }
    function startOrStop() { count(); asking = false; running = !running; keep(); }
    function keep() { kept(running ? 1 : 0, Math.min(elapsed, 2147483647), tick); }
    function addLap(number, lap, total) {
        lapCount = number;
        laps.insert(0, { number: number, lap: format(lap), total: format(total) });
        lapStart = total;
        if (laps.count > 99) laps.remove(99);
    }
    function lapOrReset() {
        if (running) {
            var lap = elapsed - lapStart;
            addLap(lapCount + 1, lap, elapsed);
            lapped(lapCount, lap, elapsed);
            keep();
        } else if (!asking) {
            if (elapsed > 0) { askedAt = tick; asking = true; }
        } else if (((tick - askedAt) | 0) > 400) {          // a tap meant for Lap, or a double tap, wipes nothing
            asking = false;
            elapsed = 0; lapStart = 0; lapCount = 0; laps.clear();
            keep();
        }
    }
    function two(n) { return (n < 10 ? "0" : "") + n; }
    function format(ms) {
        var hours = Math.floor(ms / 3600000);
        return (hours ? hours + ":" : "") + two(Math.floor(ms / 60000) % 60) + ":" + two(Math.floor(ms / 1000) % 60)
             + "." + two(Math.floor(ms / 10) % 100);
    }

    ListModel { id: laps }

    Rectangle {
        x: root.placeX; y: root.placeY - root.banner
        width: root.placeWidth; height: root.banner
        visible: root.banner > 0
        // as the unit's own tiles: fine lines under a light edge
        gradient: Gradient { GradientStop { position: 0; color: "#1b1b1b" } GradientStop { position: 0.6; color: "#0a0a0a" } }
        Image { anchors.fill: parent; source: "pics/shade.png"; fillMode: Image.Tile }
        Rectangle { width: parent.width; height: 1; color: "#3d3d3d" }
        Image { id: logo; x: 32; anchors.verticalCenter: parent.verticalCenter; source: "logo.png" }
        Column {
            anchors.left: logo.right
            anchors.leftMargin: 26
            anchors.verticalCenter: logo.verticalCenter
            Text { text: "Stopwatch"; color: "#ffffff"; font.pixelSize: 36 }
            Text {
                text: root.running ? "Running" : root.elapsed > 0 ? "Stopped" : "Ready"
                color: "#959595"
                font.pixelSize: 24
            }
        }
    }

    Rectangle {
        x: root.placeX; y: root.placeY
        width: root.placeWidth; height: root.placeHeight
        color: "#000000"
        clip: true
        Image { anchors.fill: parent; source: "pics/lines.png"; fillMode: Image.Tile; smooth: false }

        // one cell per character, so that the digits stand still
        Row {
            id: clock
            property int size: root.clockText.length > 8 ? 112 : 144
            anchors.horizontalCenter: parent.horizontalCenter
            y: root.full ? 50 : 14
            height: 170
            Repeater {
                model: root.clockText.length
                Item {
                    property string character: root.clockText.charAt(index)
                    width: clock.size * (character === ":" || character === "." ? 0.32 : 0.6)
                    height: clock.height
                    Text {
                        anchors.centerIn: parent
                        text: parent.character
                        color: root.running ? "#8ab8da" : "#ffffff"
                        font.pixelSize: clock.size
                    }
                }
            }
        }

        Row {
            id: buttons
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: clock.bottom
            anchors.topMargin: root.full ? 30 : 6
            spacing: 32
            Button {
                objectName: "startStop"
                label: root.running ? "Stop" : "Start"
                width: 300; height: 110; pixels: 40
                lit: root.running
                onTapped: root.startOrStop()
            }
            Button {
                objectName: "lapReset"
                label: root.running ? "Lap" : root.asking ? "Sure?" : "Reset"
                width: 300; height: 110; pixels: 40
                danger: root.asking
                onTapped: root.lapOrReset()
            }
        }

        // the open tile has room for the last lap only
        Item {
            visible: !root.full
            anchors.top: buttons.bottom
            anchors.bottom: parent.bottom
            anchors.left: buttons.left
            anchors.right: buttons.right
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: laps.count ? "Lap " + root.lapCount + "   " + laps.get(0).lap : ""
                color: "#c8c8c8"
                font.pixelSize: 30
            }
            Button {
                objectName: "fullScreen"
                anchors.verticalCenter: parent.verticalCenter
                anchors.right: parent.right
                width: 84
                picture: "pics/full.png"
                onTapped: root.wantsFullScreen()
            }
        }

        ListView {
            id: list
            visible: root.full
            anchors.top: buttons.bottom
            anchors.topMargin: 30
            anchors.bottom: parent.bottom
            width: parent.width
            clip: true
            model: laps
            delegate: Image {
                width: ListView.view.width
                height: 64
                smooth: false
                source: "pics/row64.png"
                Text { x: buttons.x; anchors.verticalCenter: parent.verticalCenter; text: "Lap " + number; color: "#739fbf"; font.pixelSize: 30 }
                Text { x: buttons.x + 210; anchors.verticalCenter: parent.verticalCenter; text: lap; color: "#ffffff"; font.pixelSize: 30 }
                Text { anchors.right: parent.right; anchors.rightMargin: buttons.x; anchors.verticalCenter: parent.verticalCenter; text: total; color: "#959595"; font.pixelSize: 30 }
            }
        }
        Bar { view: list }
    }
}
