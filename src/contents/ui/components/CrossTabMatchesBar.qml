import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

// Compact bar showing clickable match counts in other tabs during search.
Rectangle {
    id: crossTabBar

    property var matches: []
    property bool emphasized: false

    signal tabSelected(int tabIndex)

    visible: Array.isArray(crossTabBar.matches) && crossTabBar.matches.length > 0
    implicitHeight: contentFlow.implicitHeight + Kirigami.Units.smallSpacing * 2
    radius: Kirigami.Units.smallSpacing
    color: Qt.rgba(
        Kirigami.Theme.highlightColor.r,
        Kirigami.Theme.highlightColor.g,
        Kirigami.Theme.highlightColor.b,
        crossTabBar.emphasized ? 0.14 : 0.08
    )
    border.width: 1
    border.color: Qt.rgba(
        Kirigami.Theme.highlightColor.r,
        Kirigami.Theme.highlightColor.g,
        Kirigami.Theme.highlightColor.b,
        crossTabBar.emphasized ? 0.45 : 0.25
    )

    Flow {
        id: contentFlow
        anchors.fill: parent
        anchors.margins: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.smallSpacing

        PlasmaComponents.Label {
            text: "Found in other tabs:"
            opacity: 0.85
            font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.86
            height: Kirigami.Units.gridUnit * 1.3
            verticalAlignment: Text.AlignVCenter
        }

        Repeater {
            model: crossTabBar.matches

            delegate: Controls.Button {
                required property var modelData
                flat: false
                text: String(modelData.label) + " (" + String(modelData.count) + ")"
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.84
                implicitHeight: Kirigami.Units.gridUnit * 1.3
                onClicked: crossTabBar.tabSelected(Number(modelData.tabIndex))
            }
        }
    }
}
