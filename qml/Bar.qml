// SPDX-License-Identifier: MIT
// How far a list is scrolled, as the unit shows it. It takes no touches.
import QtQuick 2.0

Rectangle {
    property Item view
    anchors.right: view.right; anchors.rightMargin: 4
    anchors.top: view.top; anchors.topMargin: 6
    width: 4; height: view.height - 12
    visible: view.visible && view.visibleArea.heightRatio < 1
    color: "#1d1d1d"
    Rectangle {
        property real span: Math.max(40, parent.height * parent.view.visibleArea.heightRatio)
        width: 4; height: span
        y: (parent.height - span) * Math.max(0, Math.min(1, parent.view.visibleArea.yPosition / Math.max(0.0001, 1 - parent.view.visibleArea.heightRatio)))
        color: "#959595"
    }
}
