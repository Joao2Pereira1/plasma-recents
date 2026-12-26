import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import "../js/itemUtils.js" as ItemUtils

// Self-contained drag-and-drop & temporary folder ZIP export handle.
Rectangle {
    id: dragHandle

    property string itemPath: ""
    property string itemKind: "file"
    property bool itemExists: true
    property string itemUrl: ""
    property int currentTabIndex: 0
    property real minHeight: 0
    property var backendClient: null

    signal externalDragChanged(bool active)
    signal statusMessage(string message)
    signal errorMessage(string message)

    readonly property bool isFolder: ItemUtils.isFolderKind(dragHandle.itemKind)
    readonly property bool fileDrag:
        (dragHandle.currentTabIndex === 1 || dragHandle.currentTabIndex === 4)
        && ItemUtils.normalizedKind(dragHandle.itemKind) === "file"
        && dragHandle.itemExists
        && dragHandle.itemUrl.length > 0
    readonly property bool folderDrag:
        dragHandle.currentTabIndex !== 4 && dragHandle.isFolder
    property string dragUrl: ""
    property string dragToken: ""
    property bool dragReady: false
    property bool preparingZip: false
    property bool zipDragCancelled: false
    property bool temporaryFolderZip: folderDrag && dragToken.length > 0
    property string pinnedDragPath:
        dragHandle.currentTabIndex === 4 ? dragHandle.itemPath : ""

    function transparentColor(baseColor, alpha) {
        return Qt.rgba(baseColor.r, baseColor.g, baseColor.b, alpha)
    }

    function prepareFolderArchive() {
        if (preparingZip || dragToken.length > 0 || !dragHandle.backendClient) {
            return
        }
        preparingZip = true
        zipDragCancelled = false
        dragReady = false
        dragHandle.externalDragChanged(true)
        dragHandle.statusMessage("Preparing folder ZIP…")
        dragHandle.backendClient.callJson(
            "--create-folder-zip "
                + dragHandle.backendClient.shQuote(dragHandle.itemPath),
            function(payload) {
                preparingZip = false
                if (zipDragCancelled || !pinnedDragHandler.active) {
                    dragHandle.backendClient.runRaw(
                        "--cleanup-drag-export "
                            + dragHandle.backendClient.shQuote(payload.token),
                        null
                    )
                    dragHandle.externalDragChanged(false)
                    return
                }
                dragToken = String(payload.token || "")
                dragUrl = String(payload.url || "")
                dragReady = dragUrl.length > 0
                if (!dragReady) {
                    dragHandle.backendClient.runRaw(
                        "--cleanup-drag-export "
                            + dragHandle.backendClient.shQuote(dragToken),
                        null
                    )
                    dragToken = ""
                    dragHandle.externalDragChanged(false)
                    dragHandle.errorMessage("Could not prepare folder ZIP.")
                    return
                }
                dragHandle.statusMessage("Folder ZIP ready to drop.")
            },
            function(errMsg) {
                preparingZip = false
                dragHandle.externalDragChanged(false)
                dragHandle.statusMessage(errMsg)
                dragHandle.errorMessage(errMsg)
            },
            "Could not prepare folder ZIP."
        )
    }

    visible: fileDrag
        || (dragHandle.itemExists && folderDrag)
        || (dragHandle.currentTabIndex === 4 && dragHandle.itemExists)
    implicitWidth: dragContentRow.implicitWidth + Kirigami.Units.largeSpacing
    implicitHeight: Math.max(
        dragContentRow.implicitHeight + Kirigami.Units.smallSpacing * 2,
        dragHandle.minHeight
    )
    radius: Kirigami.Units.smallSpacing
    color: dragHandle.transparentColor(Kirigami.Theme.highlightColor, 0.12)
    border.color: dragHandle.transparentColor(Kirigami.Theme.highlightColor, 0.45)
    border.width: 1

    RowLayout {
        id: dragContentRow
        anchors.centerIn: parent
        spacing: Kirigami.Units.smallSpacing

        Controls.BusyIndicator {
            visible: dragHandle.preparingZip
            running: visible
            implicitWidth: Kirigami.Units.iconSizes.small
            implicitHeight: Kirigami.Units.iconSizes.small
        }

        Kirigami.Icon {
            visible: !dragHandle.preparingZip
            source: "handle-sort"
            implicitWidth: Kirigami.Units.iconSizes.small
            implicitHeight: Kirigami.Units.iconSizes.small
        }

        PlasmaComponents.Label {
            text: dragHandle.currentTabIndex === 4
                ? (dragHandle.fileDrag ? "Reorder / Drag" : "Reorder")
                : (dragHandle.folderDrag ? "ZIP & Drag" : "Drag")
            font.bold: true
            font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.88
            color: Kirigami.Theme.highlightColor
        }
    }

    Controls.ToolTip.visible: dragTipHover.hovered
    Controls.ToolTip.text: dragHandle.currentTabIndex === 4
        ? (dragHandle.fileDrag
            ? "Drag vertically to reorder in Pinned, or drag out to another app"
            : "Drag vertically to reorder in Pinned")
        : (dragHandle.folderDrag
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
        "text/uri-list": (folderDrag ? dragUrl : dragHandle.itemUrl) + "\r\n"
    })
    Drag.onDragStarted: dragHandle.externalDragChanged(true)
    Drag.onDragFinished: function(dropAction) {
        const archiveWasDropped = dropAction === Qt.CopyAction
            || dropAction === Qt.LinkAction
        if (dragToken.length > 0 && !archiveWasDropped && dragHandle.backendClient) {
            dragHandle.backendClient.runRaw(
                "--cleanup-drag-export "
                    + dragHandle.backendClient.shQuote(dragToken),
                null
            )
        } else if (dragToken.length > 0) {
            dragHandle.statusMessage(
                dropAction === Qt.LinkAction
                    ? "ZIP linked; available for 24 hours."
                    : "ZIP copied; available for 24 hours."
            )
        }
        dragToken = ""
        dragUrl = ""
        dragReady = false
        preparingZip = false
        dragHandle.externalDragChanged(false)
    }

    DragHandler {
        id: pinnedDragHandler
        target: null
        cursorShape: active ? Qt.ClosedHandCursor : Qt.OpenHandCursor
        onActiveChanged: {
            if (active && dragHandle.folderDrag) {
                dragHandle.prepareFolderArchive()
            } else if (!active && dragHandle.preparingZip) {
                dragHandle.zipDragCancelled = true
                dragHandle.externalDragChanged(false)
            }
        }
    }
}
