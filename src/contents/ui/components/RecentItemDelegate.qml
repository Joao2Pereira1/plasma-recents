import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import "../js/itemUtils.js" as ItemUtils

// Individual recent/pinned item card with drag handle and quick actions.
Controls.ItemDelegate {
    id: itemDelegate

    property string itemName: ""
    property string itemPath: ""
    property string itemKind: "file"
    property bool itemExists: true
    property bool itemFavorite: false
    property bool itemPinned: false
    property string itemUrl: ""
    property string itemTime: ""
    property int itemIndex: 0
    property int pinnedCount: 0
    property int currentTabIndex: 0
    property bool searchActive: false
    property bool isNarrow: false
    property bool isCompactActions: false
    property bool isSelected: false
    property bool isDropTarget: false
    property bool dropAfterTarget: false
    property var backendClient: null

    signal selected()
    signal openPrimary()
    signal openWith(var anchorItem)
    signal openTerminal()
    signal copyPath()
    signal toggleFavorite()
    signal shiftPinned(int offset)
    signal pinnedReorderBlocked()
    signal openContextMenu(real xPos, real yPos)
    signal externalDragChanged(bool active)
    signal statusMessage(string message)
    signal alertMessage(string message)
    signal errorMessage(string message)

    function transparentColor(baseColor, alpha) {
        return Qt.rgba(baseColor.r, baseColor.g, baseColor.b, alpha)
    }

    function kindColor(kind) {
        const value = ItemUtils.normalizedKind(kind)
        if (value === "workspace") return Kirigami.Theme.negativeTextColor
        if (ItemUtils.isFolderKind(value)) return Kirigami.Theme.neutralTextColor
        if (value === "file" || value === "ficheiro") return Kirigami.Theme.positiveTextColor
        return Kirigami.Theme.highlightColor
    }

    readonly property color favoriteAccentColor: "#f5b800"

    implicitHeight: itemLayout.implicitHeight + Kirigami.Units.smallSpacing * 2
    opacity: itemExists ? 1.0 : 0.65
    highlighted: isSelected

    background: Item {
        Rectangle {
            anchors.fill: parent
            radius: Kirigami.Units.smallSpacing
            color: itemDelegate.isDropTarget
                ? itemDelegate.transparentColor(Kirigami.Theme.highlightColor, 0.16)
                : itemDelegate.isSelected
                    ? itemDelegate.transparentColor(Kirigami.Theme.highlightColor, 0.14)
                    : itemDelegate.itemFavorite
                        ? itemDelegate.transparentColor(itemDelegate.favoriteAccentColor, 0.10)
                        : itemDelegate.hovered
                            ? itemDelegate.transparentColor(Kirigami.Theme.textColor, 0.05)
                            : "transparent"
            border.width: itemDelegate.isSelected || itemDelegate.itemFavorite ? 1 : 0
            border.color: itemDelegate.isSelected
                ? itemDelegate.transparentColor(Kirigami.Theme.highlightColor, 0.5)
                : itemDelegate.transparentColor(itemDelegate.favoriteAccentColor, 0.45)
        }

        // High-contrast left gold accent bar for favorited items
        Rectangle {
            visible: itemDelegate.itemFavorite
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.topMargin: 3
            anchors.bottomMargin: 3
            width: 3
            radius: 1.5
            color: itemDelegate.favoriteAccentColor
        }

        Rectangle {
            visible: itemDelegate.isDropTarget
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: Kirigami.Units.smallSpacing
            anchors.rightMargin: Kirigami.Units.smallSpacing
            height: 3
            y: itemDelegate.dropAfterTarget ? parent.height - height : 0
            radius: height / 2
            color: Kirigami.Theme.highlightColor
        }
    }

    onClicked: itemDelegate.selected()
    onDoubleClicked: itemDelegate.openPrimary()

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.RightButton
        onClicked: function(mouse) {
            itemDelegate.selected()
            itemDelegate.openContextMenu(mouse.x, mouse.y)
        }
    }

    contentItem: ColumnLayout {
        id: itemLayout
        spacing: Kirigami.Units.smallSpacing

        // Row 1: type icon + name + timestamp + status/kind badges
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            Kirigami.Icon {
                source: ItemUtils.kindIconName(itemDelegate.itemKind)
                implicitWidth: Kirigami.Units.iconSizes.smallMedium
                implicitHeight: Kirigami.Units.iconSizes.smallMedium
                color: itemDelegate.kindColor(itemDelegate.itemKind)
            }

            PlasmaComponents.Label {
                visible: itemDelegate.itemFavorite
                text: "★"
                color: itemDelegate.favoriteAccentColor
                font.bold: true
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.1
                Accessible.name: "Favorite"
            }

            PlasmaComponents.Label {
                text: itemDelegate.itemName
                font.bold: true
                elide: Text.ElideRight
                Layout.fillWidth: true
                Layout.minimumWidth: Kirigami.Units.gridUnit * 4
            }

            PlasmaComponents.Label {
                visible: !itemDelegate.isNarrow && itemDelegate.itemTime.length > 0
                text: itemDelegate.itemTime
                opacity: 0.6
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.85
            }

            Rectangle {
                visible: !itemDelegate.itemExists
                Layout.alignment: Qt.AlignVCenter
                implicitWidth: missingText.implicitWidth + Kirigami.Units.largeSpacing
                implicitHeight: missingText.implicitHeight + Kirigami.Units.smallSpacing
                radius: Kirigami.Units.smallSpacing
                color: itemDelegate.transparentColor(Kirigami.Theme.negativeTextColor, 0.18)
                border.color: itemDelegate.transparentColor(Kirigami.Theme.negativeTextColor, 0.65)
                border.width: 1

                PlasmaComponents.Label {
                    id: missingText
                    anchors.centerIn: parent
                    text: "NOT FOUND"
                    color: Kirigami.Theme.negativeTextColor
                    font.bold: true
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.78
                }
            }

            Rectangle {
                Layout.alignment: Qt.AlignVCenter
                implicitWidth: kindText.implicitWidth + Kirigami.Units.largeSpacing
                implicitHeight: kindText.implicitHeight + Kirigami.Units.smallSpacing
                radius: Kirigami.Units.smallSpacing
                color: itemDelegate.transparentColor(
                    itemDelegate.kindColor(itemDelegate.itemKind),
                    0.15
                )
                border.color: itemDelegate.transparentColor(
                    itemDelegate.kindColor(itemDelegate.itemKind),
                    0.55
                )
                border.width: 1

                PlasmaComponents.Label {
                    id: kindText
                    anchors.centerIn: parent
                    text: ItemUtils.kindLabel(itemDelegate.itemKind).toUpperCase()
                    color: itemDelegate.kindColor(itemDelegate.itemKind)
                    font.bold: true
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.78
                }
            }
        }

        // Row 2: full path (+ relative timestamp when narrow)
        RowLayout {
            Layout.fillWidth: true

            PlasmaComponents.Label {
                id: itemPathLabel
                Layout.fillWidth: true
                text: itemDelegate.itemPath
                opacity: 0.55
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.88
                elide: Text.ElideLeft
                maximumLineCount: 1

                Controls.ToolTip.visible: pathHoverHandler.hovered && itemPathLabel.truncated
                Controls.ToolTip.text: itemDelegate.itemPath

                HoverHandler {
                    id: pathHoverHandler
                }
            }

            PlasmaComponents.Label {
                visible: itemDelegate.isNarrow && itemDelegate.itemTime.length > 0
                text: itemDelegate.itemTime
                opacity: 0.6
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.85
            }
        }

        // Row 3: primary action + compact secondary tools + drag handle + pinned reorder
        Flow {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            Controls.Button {
                text: itemDelegate.currentTabIndex === 0 ? "Code" : "Open"
                icon.name: itemDelegate.currentTabIndex === 0 ? "vscode" : "document-open"
                Accessible.name: itemDelegate.currentTabIndex === 0 ? "Open in Code" : "Open"
                display: itemDelegate.isCompactActions
                    ? Controls.AbstractButton.IconOnly
                    : Controls.AbstractButton.TextBesideIcon
                Controls.ToolTip.visible: itemDelegate.isCompactActions && hovered
                Controls.ToolTip.text: Accessible.name
                onClicked: itemDelegate.openPrimary()
            }

            Controls.ToolButton {
                id: openWithButton
                icon.name: "system-run"
                Accessible.name: "Open with…"
                Controls.ToolTip.visible: hovered
                Controls.ToolTip.text: "Open with…"
                onClicked: itemDelegate.openWith(openWithButton)
            }

            Controls.ToolButton {
                icon.name: "utilities-terminal"
                Accessible.name: "Open in Terminal"
                Controls.ToolTip.visible: hovered
                Controls.ToolTip.text: "Open in Terminal"
                onClicked: itemDelegate.openTerminal()
            }

            Controls.ToolButton {
                icon.name: "edit-copy"
                Accessible.name: "Copy path"
                Controls.ToolTip.visible: hovered
                Controls.ToolTip.text: "Copy path"
                onClicked: itemDelegate.copyPath()
            }

            Controls.ToolButton {
                id: favoriteButton
                visible: itemDelegate.currentTabIndex !== 4
                implicitWidth: openWithButton.implicitWidth
                implicitHeight: openWithButton.implicitHeight
                Accessible.name: itemDelegate.itemFavorite
                    ? "Remove from Favorites"
                    : "Add to Favorites"
                Controls.ToolTip.visible: hovered
                Controls.ToolTip.text: Accessible.name
                background: Rectangle {
                    radius: Kirigami.Units.smallSpacing
                    color: itemDelegate.itemFavorite
                        ? itemDelegate.transparentColor(itemDelegate.favoriteAccentColor, 0.25)
                        : favoriteButton.hovered
                            ? itemDelegate.transparentColor(Kirigami.Theme.textColor, 0.10)
                            : "transparent"
                    border.width: itemDelegate.itemFavorite ? 1 : 0
                    border.color: itemDelegate.transparentColor(
                        itemDelegate.favoriteAccentColor,
                        0.8
                    )
                }
                contentItem: PlasmaComponents.Label {
                    text: itemDelegate.itemFavorite ? "★" : "☆"
                    color: itemDelegate.itemFavorite
                        ? itemDelegate.favoriteAccentColor
                        : Kirigami.Theme.textColor
                    opacity: itemDelegate.itemFavorite ? 1.0 : 0.75
                    font.bold: itemDelegate.itemFavorite
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.15
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                }
                onClicked: itemDelegate.toggleFavorite()
            }

            Rectangle {
                id: fileDragHandle
                readonly property bool isFolder: ItemUtils.isFolderKind(itemDelegate.itemKind)
                readonly property bool fileDrag:
                    (itemDelegate.currentTabIndex === 1 || itemDelegate.currentTabIndex === 4)
                    && ItemUtils.normalizedKind(itemDelegate.itemKind) === "file"
                    && itemDelegate.itemExists
                    && itemDelegate.itemUrl.length > 0
                readonly property bool folderDrag:
                    itemDelegate.currentTabIndex !== 4 && isFolder
                property string dragUrl: ""
                property string dragToken: ""
                property bool dragReady: false
                property bool preparingZip: false
                property bool zipDragCancelled: false
                property bool temporaryFolderZip: folderDrag && dragToken.length > 0
                property string pinnedDragPath:
                    itemDelegate.currentTabIndex === 4 ? itemDelegate.itemPath : ""

                function prepareFolderArchive() {
                    if (preparingZip || dragToken.length > 0 || !itemDelegate.backendClient) {
                        return
                    }
                    preparingZip = true
                    zipDragCancelled = false
                    dragReady = false
                    itemDelegate.externalDragChanged(true)
                    itemDelegate.statusMessage("Preparing folder ZIP…")
                    itemDelegate.backendClient.callJson(
                        "--create-folder-zip "
                            + itemDelegate.backendClient.shQuote(itemDelegate.itemPath),
                        function(payload) {
                            preparingZip = false
                            if (zipDragCancelled || !pinnedDragHandler.active) {
                                itemDelegate.backendClient.runRaw(
                                    "--cleanup-drag-export "
                                        + itemDelegate.backendClient.shQuote(payload.token),
                                    null
                                )
                                itemDelegate.externalDragChanged(false)
                                return
                            }
                            dragToken = String(payload.token || "")
                            dragUrl = String(payload.url || "")
                            dragReady = dragUrl.length > 0
                            if (!dragReady) {
                                itemDelegate.backendClient.runRaw(
                                    "--cleanup-drag-export "
                                        + itemDelegate.backendClient.shQuote(dragToken),
                                    null
                                )
                                dragToken = ""
                                itemDelegate.externalDragChanged(false)
                                itemDelegate.errorMessage("Could not prepare folder ZIP.")
                                return
                            }
                            itemDelegate.statusMessage("Folder ZIP ready to drop.")
                        },
                        function(errMsg) {
                            preparingZip = false
                            itemDelegate.externalDragChanged(false)
                            itemDelegate.statusMessage(errMsg)
                            itemDelegate.errorMessage(errMsg)
                        },
                        "Could not prepare folder ZIP."
                    )
                }

                visible: fileDrag
                    || (itemDelegate.itemExists && folderDrag)
                    || (itemDelegate.currentTabIndex === 4 && itemDelegate.itemExists)
                implicitWidth: dragContentRow.implicitWidth + Kirigami.Units.largeSpacing
                implicitHeight: Math.max(
                    dragContentRow.implicitHeight + Kirigami.Units.smallSpacing * 2,
                    openWithButton.implicitHeight
                )
                radius: Kirigami.Units.smallSpacing
                color: itemDelegate.transparentColor(Kirigami.Theme.highlightColor, 0.12)
                border.color: itemDelegate.transparentColor(Kirigami.Theme.highlightColor, 0.45)
                border.width: 1

                RowLayout {
                    id: dragContentRow
                    anchors.centerIn: parent
                    spacing: Kirigami.Units.smallSpacing

                    Controls.BusyIndicator {
                        visible: fileDragHandle.preparingZip
                        running: visible
                        implicitWidth: Kirigami.Units.iconSizes.small
                        implicitHeight: Kirigami.Units.iconSizes.small
                    }

                    Kirigami.Icon {
                        visible: !fileDragHandle.preparingZip
                        source: "handle-sort"
                        implicitWidth: Kirigami.Units.iconSizes.small
                        implicitHeight: Kirigami.Units.iconSizes.small
                    }

                    PlasmaComponents.Label {
                        text: itemDelegate.currentTabIndex === 4
                            ? (fileDragHandle.fileDrag ? "Move / Drag" : "Move")
                            : (fileDragHandle.folderDrag ? "ZIP & Drag" : "Drag")
                        font.bold: true
                        font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.88
                        color: Kirigami.Theme.highlightColor
                    }
                }

                Drag.dragType: Drag.Automatic
                Drag.active: pinnedDragHandler.active
                    && (folderDrag ? dragReady : true)
                Drag.keys: ["pinned-file"]
                Drag.supportedActions: folderDrag
                    ? Qt.CopyAction | Qt.LinkAction
                    : Qt.CopyAction
                Drag.mimeData: ({
                    "text/uri-list": (folderDrag ? dragUrl : itemDelegate.itemUrl) + "\r\n"
                })
                Drag.onDragStarted: itemDelegate.externalDragChanged(true)
                Drag.onDragFinished: function(dropAction) {
                    const archiveWasDropped = dropAction === Qt.CopyAction
                        || dropAction === Qt.LinkAction
                    if (dragToken.length > 0 && !archiveWasDropped && itemDelegate.backendClient) {
                        itemDelegate.backendClient.runRaw(
                            "--cleanup-drag-export "
                                + itemDelegate.backendClient.shQuote(dragToken),
                            null
                        )
                    } else if (dragToken.length > 0) {
                        itemDelegate.statusMessage(
                            dropAction === Qt.LinkAction
                                ? "ZIP linked; available for 24 hours."
                                : "ZIP copied; available for 24 hours."
                        )
                    }
                    dragToken = ""
                    dragUrl = ""
                    dragReady = false
                    preparingZip = false
                    itemDelegate.externalDragChanged(false)
                }

                DragHandler {
                    id: pinnedDragHandler
                    target: null
                    cursorShape: active ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                    onActiveChanged: {
                        if (active && fileDragHandle.folderDrag) {
                            fileDragHandle.prepareFolderArchive()
                        } else if (!active && fileDragHandle.preparingZip) {
                            fileDragHandle.zipDragCancelled = true
                            itemDelegate.externalDragChanged(false)
                        }
                    }
                }
            }

            Controls.ToolButton {
                visible: itemDelegate.currentTabIndex === 4
                icon.name: "go-up"
                enabled: itemDelegate.searchActive || itemDelegate.itemIndex > 0
                opacity: itemDelegate.searchActive ? 0.5 : 1.0
                onClicked: {
                    if (itemDelegate.searchActive) {
                        itemDelegate.pinnedReorderBlocked()
                        return
                    }
                    itemDelegate.shiftPinned(-1)
                }
                Controls.ToolTip.text: itemDelegate.searchActive
                    ? "Clear search to reorder"
                    : "Move up"
                Controls.ToolTip.visible: hovered
                Accessible.name: "Move item up"
            }

            Controls.ToolButton {
                visible: itemDelegate.currentTabIndex === 4
                icon.name: "go-down"
                enabled: itemDelegate.searchActive
                    || itemDelegate.itemIndex < itemDelegate.pinnedCount - 1
                opacity: itemDelegate.searchActive ? 0.5 : 1.0
                onClicked: {
                    if (itemDelegate.searchActive) {
                        itemDelegate.pinnedReorderBlocked()
                        return
                    }
                    itemDelegate.shiftPinned(1)
                }
                Controls.ToolTip.text: itemDelegate.searchActive
                    ? "Clear search to reorder"
                    : "Move down"
                Controls.ToolTip.visible: hovered
                Accessible.name: "Move item down"
            }
        }
    }
}
