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
    property bool itemIsGit: false
    property string itemGitBranch: ""
    property string itemNote: ""
    property string itemDueDate: ""
    property int itemIndex: 0
    property int pinnedCount: 0
    property int currentTabIndex: 0
    property bool searchActive: false
    property bool isNarrow: false
    property bool isCompactActions: false
    property bool isSelected: false
    property bool isDropTarget: false
    property bool dropAfterTarget: false
    property bool coloredBadges: false
    property var backendClient: null

    signal selected()
    signal openPrimary()
    signal openWith(var anchorItem)
    signal openTerminal()
    signal copyPath()
    signal toggleFavorite()
    signal editNote()
    signal clearNote()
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

    function categoryColor(path, kind) {
        const cat = ItemUtils.fileCategory(path, kind)
        if (cat === "folder" || cat === "workspace") {
            return ItemUtils.projectAccentColor(path)
        }
        if (cat === "pdf") return Kirigami.Theme.negativeTextColor
        if (cat === "image") return "#9b59b6"
        if (cat === "code") return Kirigami.Theme.positiveTextColor
        if (cat === "document") return Kirigami.Theme.highlightColor
        if (cat === "video" || cat === "audio") {
            return Kirigami.Theme.neutralTextColor
        }
        if (cat === "archive") return "#e67e22"
        return Kirigami.Theme.positiveTextColor
    }

    function resolveDueBadgeColor(urgency, useColors) {
        if (urgency === "overdue") return Kirigami.Theme.negativeTextColor
        if (urgency === "soon") return Kirigami.Theme.neutralTextColor
        if (useColors) return Kirigami.Theme.highlightColor
        return Kirigami.Theme.disabledTextColor
    }

    readonly property bool isProjectLike:
        ItemUtils.isFolderKind(itemDelegate.itemKind)
        || ItemUtils.normalizedKind(itemDelegate.itemKind) === "workspace"
    readonly property color neutralBadgeBase: Kirigami.Theme.textColor
    readonly property color badgeColor:
        categoryColor(itemDelegate.itemPath, itemDelegate.itemKind)
    readonly property color kindBadgeFill: itemDelegate.coloredBadges
        ? itemDelegate.transparentColor(itemDelegate.badgeColor, 0.15)
        : itemDelegate.transparentColor(itemDelegate.neutralBadgeBase, 0.08)
    readonly property color kindBadgeBorder: itemDelegate.coloredBadges
        ? itemDelegate.transparentColor(itemDelegate.badgeColor, 0.55)
        : itemDelegate.transparentColor(itemDelegate.neutralBadgeBase, 0.24)
    readonly property color kindBadgeTextColor: itemDelegate.coloredBadges
        ? itemDelegate.badgeColor
        : itemDelegate.transparentColor(itemDelegate.neutralBadgeBase, 0.72)
    readonly property color gitBadgeFill: itemDelegate.coloredBadges
        ? itemDelegate.transparentColor(Kirigami.Theme.highlightColor, 0.14)
        : itemDelegate.transparentColor(itemDelegate.neutralBadgeBase, 0.08)
    readonly property color gitBadgeBorder: itemDelegate.coloredBadges
        ? itemDelegate.transparentColor(Kirigami.Theme.highlightColor, 0.45)
        : itemDelegate.transparentColor(itemDelegate.neutralBadgeBase, 0.24)
    readonly property color gitBadgeTextColor: itemDelegate.coloredBadges
        ? Kirigami.Theme.highlightColor
        : itemDelegate.transparentColor(itemDelegate.neutralBadgeBase, 0.75)
    readonly property var dueInfo: ItemUtils.dueDateBadge(itemDelegate.itemDueDate)
    readonly property bool hasNoteOrDue:
        itemDelegate.itemNote.trim().length > 0 || itemDelegate.dueInfo.visible
    readonly property bool isUrgentDue:
        dueInfo.urgency === "overdue" || dueInfo.urgency === "soon"
    readonly property color dueBadgeColor:
        resolveDueBadgeColor(dueInfo.urgency, itemDelegate.coloredBadges)
    readonly property color noteStripAccent:
        (itemDelegate.dueInfo.visible && itemDelegate.isUrgentDue)
            ? itemDelegate.dueBadgeColor
            : (itemDelegate.coloredBadges
                ? Kirigami.Theme.highlightColor
                : itemDelegate.neutralBadgeBase)
    readonly property color noteStripFill:
        (itemDelegate.dueInfo.visible && itemDelegate.isUrgentDue)
            ? itemDelegate.transparentColor(itemDelegate.noteStripAccent, 0.14)
            : itemDelegate.transparentColor(itemDelegate.noteStripAccent, 0.07)
    readonly property color noteStripBorder:
        (itemDelegate.dueInfo.visible && itemDelegate.isUrgentDue)
            ? itemDelegate.transparentColor(itemDelegate.noteStripAccent, 0.55)
            : itemDelegate.transparentColor(itemDelegate.noteStripAccent, 0.22)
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
                source: ItemUtils.itemIconName(
                    itemDelegate.itemPath,
                    itemDelegate.itemKind,
                    itemDelegate.itemIsGit
                )
                fallback: ItemUtils.kindIconName(itemDelegate.itemKind)
                implicitWidth: Kirigami.Units.iconSizes.smallMedium
                implicitHeight: Kirigami.Units.iconSizes.smallMedium
            }

            Rectangle {
                visible: itemDelegate.isProjectLike && itemDelegate.coloredBadges
                Layout.alignment: Qt.AlignVCenter
                implicitWidth: 7
                implicitHeight: 7
                radius: 3.5
                color: itemDelegate.badgeColor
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
                visible: itemDelegate.itemIsGit && !itemDelegate.isNarrow
                Layout.alignment: Qt.AlignVCenter
                implicitWidth: gitRow.implicitWidth + Kirigami.Units.smallSpacing * 2
                implicitHeight: gitBranchLabel.implicitHeight + Kirigami.Units.smallSpacing
                radius: Kirigami.Units.smallSpacing
                color: itemDelegate.gitBadgeFill
                border.color: itemDelegate.gitBadgeBorder
                border.width: 1

                RowLayout {
                    id: gitRow
                    anchors.centerIn: parent
                    spacing: 3

                    Kirigami.Icon {
                        source: "vcs-branch"
                        implicitWidth: Kirigami.Units.iconSizes.small * 0.8
                        implicitHeight: Kirigami.Units.iconSizes.small * 0.8
                        color: itemDelegate.gitBadgeTextColor
                    }

                    PlasmaComponents.Label {
                        id: gitBranchLabel
                        text: itemDelegate.itemGitBranch.length > 0
                            ? itemDelegate.itemGitBranch
                            : "git"
                        color: itemDelegate.gitBadgeTextColor
                        font.bold: true
                        font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.78
                        elide: Text.ElideRight
                        Layout.maximumWidth: Kirigami.Units.gridUnit * 6
                    }
                }
            }

            Rectangle {
                Layout.alignment: Qt.AlignVCenter
                implicitWidth: kindText.implicitWidth + Kirigami.Units.largeSpacing
                implicitHeight: kindText.implicitHeight + Kirigami.Units.smallSpacing
                radius: Kirigami.Units.smallSpacing
                color: itemDelegate.kindBadgeFill
                border.color: itemDelegate.kindBadgeBorder
                border.width: 1

                PlasmaComponents.Label {
                    id: kindText
                    anchors.centerIn: parent
                    text: ItemUtils.categoryLabel(
                        itemDelegate.itemPath,
                        itemDelegate.itemKind
                    )
                    color: itemDelegate.kindBadgeTextColor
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

        // Clickable Note & Deadline strip (0 px when empty)
        Rectangle {
            id: noteStrip
            visible: itemDelegate.hasNoteOrDue
            Layout.fillWidth: true
            implicitHeight: noteStripRow.implicitHeight + Kirigami.Units.smallSpacing * 2
            radius: Kirigami.Units.smallSpacing
            color: noteStripHover.hovered
                ? itemDelegate.transparentColor(
                    itemDelegate.noteStripAccent,
                    itemDelegate.isUrgentDue ? 0.20 : 0.12
                )
                : itemDelegate.noteStripFill
            border.color: itemDelegate.noteStripBorder
            border.width: 1

            HoverHandler {
                id: noteStripHover
                cursorShape: Qt.PointingHandCursor
            }

            MouseArea {
                anchors.fill: parent
                acceptedButtons: Qt.LeftButton
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    itemDelegate.selected()
                    itemDelegate.editNote()
                }
            }

            RowLayout {
                id: noteStripRow
                anchors.fill: parent
                anchors.margins: Kirigami.Units.smallSpacing
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Icon {
                    source: "view-pim-notes"
                    Layout.alignment: Qt.AlignTop
                    implicitWidth: Kirigami.Units.iconSizes.small * 0.9
                    implicitHeight: Kirigami.Units.iconSizes.small * 0.9
                    color: itemDelegate.isUrgentDue
                        ? itemDelegate.dueBadgeColor
                        : Kirigami.Theme.textColor
                    opacity: itemDelegate.isUrgentDue ? 1.0 : 0.78
                }

                PlasmaComponents.Label {
                    id: itemNoteLabel
                    Layout.fillWidth: true
                    text: itemDelegate.itemNote.trim().length > 0
                        ? itemDelegate.itemNote
                        : ("Due: " + itemDelegate.dueInfo.label)
                    opacity: 0.92
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.88
                    wrapMode: Text.Wrap
                    elide: Text.ElideRight
                    maximumLineCount: 2

                    Controls.ToolTip.visible: noteStripHover.hovered
                        && (itemNoteLabel.truncated || itemDelegate.dueInfo.visible)
                    Controls.ToolTip.text: itemDelegate.itemNote.trim().length > 0
                        ? (itemDelegate.dueInfo.visible
                            ? itemDelegate.itemNote + "\n" + itemDelegate.dueInfo.tooltip
                            : itemDelegate.itemNote)
                        : itemDelegate.dueInfo.tooltip
                }

                PlasmaComponents.Label {
                    visible: itemDelegate.dueInfo.visible
                        && itemDelegate.itemNote.trim().length > 0
                    Layout.alignment: Qt.AlignVCenter
                    text: itemDelegate.dueInfo.label
                    color: itemDelegate.isUrgentDue
                        ? itemDelegate.dueBadgeColor
                        : itemDelegate.transparentColor(Kirigami.Theme.textColor, 0.78)
                    font.bold: true
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.82
                }

                Controls.ToolButton {
                    id: clearNoteButton
                    visible: noteStripHover.hovered || hovered
                    Layout.alignment: Qt.AlignVCenter
                    implicitWidth: Kirigami.Units.iconSizes.small + 6
                    implicitHeight: Kirigami.Units.iconSizes.small + 6
                    icon.name: "edit-clear"
                    icon.width: Kirigami.Units.iconSizes.small * 0.75
                    icon.height: Kirigami.Units.iconSizes.small * 0.75
                    Accessible.name: "Clear note and deadline"
                    Controls.ToolTip.visible: hovered
                    Controls.ToolTip.text: "Clear note / deadline"
                    onClicked: itemDelegate.clearNote()
                }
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
                            ? (fileDragHandle.fileDrag ? "Reorder / Drag" : "Reorder")
                            : (fileDragHandle.folderDrag ? "ZIP & Drag" : "Drag")
                        font.bold: true
                        font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.88
                        color: Kirigami.Theme.highlightColor
                    }
                }

                Controls.ToolTip.visible: dragTipHover.hovered
                Controls.ToolTip.text: itemDelegate.currentTabIndex === 4
                    ? (fileDragHandle.fileDrag
                        ? "Drag vertically to reorder in Pinned, or drag out to another app"
                        : "Drag vertically to reorder in Pinned")
                    : (fileDragHandle.folderDrag
                        ? "Drag folder to another app as a temporary ZIP archive"
                        : "Drag file to another app")

                HoverHandler {
                    id: dragTipHover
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
