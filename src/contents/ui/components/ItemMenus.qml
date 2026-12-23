import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import QtQuick.Dialogs as Dialogs
import org.kde.kirigami as Kirigami
import "../js/itemUtils.js" as ItemUtils

// Encapsulates Open With menu, item context menu, and file/folder pickers.
Item {
    id: menus

    visible: false
    width: 0
    height: 0

    property var openWithApps: []
    property string appsConfigPath: ""
    property int currentTabIndex: 0
    property string selectedOpenWithPath: ""
    property Item popupHost: null
    property Item contextAnchorItem: null
    property real contextAnchorX: 0
    property real contextAnchorY: 0

    property string contextItemPath: ""
    property string contextItemName: ""
    property string contextItemAlias: ""
    property string contextItemNote: ""
    property string contextItemDueDate: ""
    property string contextItemKind: "file"
    property bool contextItemExists: true
    property bool contextItemFavorite: false
    property bool contextItemPinned: false

    signal openPrimaryRequested(string path, bool exists)
    signal previewRequested(string path, bool exists)
    signal openWithRequested(string path, bool exists)
    signal openAppRequested(string path, string command)
    signal openFolderRequested(string path)
    signal openTerminalRequested(string path, bool exists)
    signal editInTerminalRequested(string path, bool exists)
    signal toggleFavoriteRequested(string path)
    signal togglePinnedRequested(string path, bool shouldPin)
    signal renameAliasRequested(string path, string alias)
    signal updatePinnedMetaRequested(string path, string note, string dueDate)
    signal copyPathRequested(string path)
    signal copyNameRequested(string name)
    signal copyContentRequested(string path, bool exists)
    signal copyFolderFilesRequested(string path, bool exists)
    signal addAppSelected(string executableUrl)
    signal reloadAppsRequested(string targetPath)
    signal editAppsRequested(string configPath)
    signal addPinnedFileSelected(string fileUrl)
    signal addPinnedFolderSelected(string folderUrl)
    signal selectionDialogStateChanged(bool isOpen)

    function _popupAt(menu, anchorItem, localX, localY) {
        if (menus.popupHost && menu.parent !== menus.popupHost) {
            menu.parent = menus.popupHost
        }
        if (anchorItem && menus.popupHost) {
            const pos = anchorItem.mapToItem(menus.popupHost, localX, localY)
            menu.popup(pos.x, pos.y)
        } else if (anchorItem) {
            menu.popup(anchorItem, localX, localY)
        } else {
            menu.popup()
        }
    }

    function popupOpenWith(anchorItem) {
        if (anchorItem) {
            _popupAt(openWithMenu, anchorItem, 0, anchorItem.height)
        } else if (menus.contextAnchorItem) {
            _popupAt(
                openWithMenu,
                menus.contextAnchorItem,
                menus.contextAnchorX,
                menus.contextAnchorY
            )
        } else {
            _popupAt(openWithMenu, null, 0, 0)
        }
    }

    function popupContext(parentItem, xPos, yPos) {
        menus.contextAnchorItem = parentItem || null
        menus.contextAnchorX = Number(xPos || 0)
        menus.contextAnchorY = Number(yPos || 0)
        _popupAt(itemContextMenu, parentItem, menus.contextAnchorX, menus.contextAnchorY)
    }

    function popupAddPinned(anchorItem) {
        if (anchorItem) {
            _popupAt(addPinnedMenu, anchorItem, 0, anchorItem.height)
        } else {
            _popupAt(addPinnedMenu, null, 0, 0)
        }
    }

    function openRenameAliasDialog() {
        if (menus.popupHost && renameAliasDialog.parent !== menus.popupHost) {
            renameAliasDialog.parent = menus.popupHost
        }
        aliasInputField.text = menus.contextItemAlias
        menus.selectionDialogStateChanged(true)
        renameAliasDialog.open()
        aliasInputField.forceActiveFocus()
        aliasInputField.selectAll()
    }

    function openPinnedMetaDialog() {
        openNoteDialogForItem(
            menus.contextItemPath,
            menus.contextItemNote,
            menus.contextItemDueDate
        )
    }

    function openNoteDialogForItem(itemPath, noteText, dueDateText) {
        if (!itemPath) return
        menus.contextItemPath = String(itemPath)
        menus.contextItemNote = String(noteText || "")
        menus.contextItemDueDate = String(dueDateText || "")
        if (menus.popupHost && pinnedMetaDialog.parent !== menus.popupHost) {
            pinnedMetaDialog.parent = menus.popupHost
        }
        pinnedNoteField.text = menus.contextItemNote
        pinnedDueDateField.text = menus.contextItemDueDate
        menus.selectionDialogStateChanged(true)
        pinnedMetaDialog.open()
        pinnedNoteField.forceActiveFocus()
    }

    Controls.Dialog {
        id: renameAliasDialog
        title: "Rename (Alias)"
        modal: true
        anchors.centerIn: Controls.Overlay.overlay
        width: menus.popupHost ? Math.min(menus.popupHost.width - 32, 340) : 320
        standardButtons: Controls.Dialog.Ok | Controls.Dialog.Cancel

        onAccepted: {
            menus.renameAliasRequested(menus.contextItemPath, aliasInputField.text.trim())
            menus.selectionDialogStateChanged(false)
        }
        onRejected: menus.selectionDialogStateChanged(false)
        onClosed: menus.selectionDialogStateChanged(false)

        ColumnLayout {
            width: parent.width
            spacing: 8

            Controls.Label {
                Layout.fillWidth: true
                text: "Custom display name (leave empty to reset):"
                wrapMode: Text.WordWrap
            }

            Controls.TextField {
                id: aliasInputField
                Layout.fillWidth: true
                placeholderText: menus.contextItemName
                onAccepted: renameAliasDialog.accept()
            }
        }
    }

    Controls.Dialog {
        id: pinnedMetaDialog
        title: "Edit Note / Deadline"
        modal: true
        anchors.centerIn: Controls.Overlay.overlay
        width: menus.popupHost ? Math.min(menus.popupHost.width - 32, 380) : 360
        standardButtons: Controls.Dialog.Ok | Controls.Dialog.Cancel

        readonly property var parsedDueDate:
            ItemUtils.parseFlexibleDateInput(pinnedDueDateField.text)

        function syncOkButtonState() {
            const okBtn = pinnedMetaDialog.standardButton(Controls.Dialog.Ok)
            if (okBtn) {
                okBtn.enabled = pinnedMetaDialog.parsedDueDate.valid
            }
        }

        function tryAccept() {
            if (!pinnedMetaDialog.parsedDueDate.valid) return
            pinnedMetaDialog.accept()
        }

        onOpened: syncOkButtonState()
        onParsedDueDateChanged: syncOkButtonState()

        onAccepted: {
            if (!pinnedMetaDialog.parsedDueDate.valid) return
            menus.updatePinnedMetaRequested(
                menus.contextItemPath,
                pinnedNoteField.text.trim(),
                pinnedMetaDialog.parsedDueDate.iso
            )
            menus.selectionDialogStateChanged(false)
        }
        onRejected: menus.selectionDialogStateChanged(false)
        onClosed: menus.selectionDialogStateChanged(false)

        ColumnLayout {
            width: parent.width
            spacing: 8

            Controls.Label {
                Layout.fillWidth: true
                text: "Short note:"
            }

            Controls.TextField {
                id: pinnedNoteField
                Layout.fillWidth: true
                placeholderText: "e.g. project delivery, review PR"
                onAccepted: pinnedMetaDialog.tryAccept()
            }

            Controls.Label {
                Layout.fillWidth: true
                text: "Due date (optional — day, DD/MM, or YYYY-MM-DD):"
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 6

                Controls.TextField {
                    id: pinnedDueDateField
                    Layout.fillWidth: true
                    placeholderText: "e.g. 20, 20/12, or 2026-12-20"
                    onAccepted: pinnedMetaDialog.tryAccept()
                }

                Controls.Button {
                    text: "Clear"
                    enabled: pinnedNoteField.text.length > 0
                        || pinnedDueDateField.text.length > 0
                    onClicked: {
                        pinnedNoteField.text = ""
                        pinnedDueDateField.text = ""
                    }
                }
            }

            Flow {
                Layout.fillWidth: true
                spacing: 6

                Controls.Button {
                    text: "Today"
                    onClicked: pinnedDueDateField.text = ItemUtils.relativeIsoDate(0)
                }

                Controls.Button {
                    text: "Tomorrow"
                    onClicked: pinnedDueDateField.text = ItemUtils.relativeIsoDate(1)
                }

                Controls.Button {
                    text: "+3d"
                    onClicked: pinnedDueDateField.text = ItemUtils.relativeIsoDate(3)
                }

                Controls.Button {
                    text: "+7d"
                    onClicked: pinnedDueDateField.text = ItemUtils.relativeIsoDate(7)
                }
            }

            Controls.Label {
                Layout.fillWidth: true
                visible: pinnedDueDateField.text.trim().length > 0
                text: pinnedMetaDialog.parsedDueDate.valid
                    ? pinnedMetaDialog.parsedDueDate.preview
                    : pinnedMetaDialog.parsedDueDate.error
                color: pinnedMetaDialog.parsedDueDate.valid
                    ? Kirigami.Theme.positiveTextColor
                    : Kirigami.Theme.negativeTextColor
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.90
                wrapMode: Text.WordWrap
            }
        }
    }

    Dialogs.FileDialog {
        id: appFileDialog
        title: "Choose application"
        currentFolder: "file:///usr/share/applications"
        nameFilters: ["Applications (*.desktop)", "All files (*)"]

        onAccepted: menus.addAppSelected(String(appFileDialog.selectedFile))
    }

    Dialogs.FolderDialog {
        id: pinnedFolderDialog
        title: "Add folder to Pinned"
        onAccepted: {
            menus.addPinnedFolderSelected(String(selectedFolder))
            menus.selectionDialogStateChanged(false)
        }
        onRejected: menus.selectionDialogStateChanged(false)
    }

    Dialogs.FileDialog {
        id: pinnedFileDialog
        title: "Add file to Pinned"
        nameFilters: ["All files (*)"]

        onAccepted: {
            menus.addPinnedFileSelected(String(pinnedFileDialog.selectedFile))
            menus.selectionDialogStateChanged(false)
        }
        onRejected: menus.selectionDialogStateChanged(false)
    }

    Controls.Menu {
        id: addPinnedMenu

        Controls.MenuItem {
            text: "Add File…"
            icon.name: "document-new"
            onTriggered: {
                menus.selectionDialogStateChanged(true)
                pinnedFileDialog.open()
            }
        }

        Controls.MenuItem {
            text: "Add Folder…"
            icon.name: "folder-new"
            onTriggered: {
                menus.selectionDialogStateChanged(true)
                pinnedFolderDialog.open()
            }
        }
    }

    Controls.Menu {
        id: openWithMenu

        Repeater {
            model: menus.openWithApps

            delegate: Controls.MenuItem {
                required property var modelData
                text: modelData.name
                onTriggered: menus.openAppRequested(
                    menus.selectedOpenWithPath,
                    modelData.command
                )
            }
        }

        Controls.MenuSeparator {}

        Controls.MenuItem {
            text: "Add application…"
            icon.name: "list-add"
            onTriggered: appFileDialog.open()
        }

        Controls.MenuItem {
            text: "Reload applications"
            icon.name: "view-refresh"
            onTriggered: menus.reloadAppsRequested(menus.selectedOpenWithPath)
        }

        Controls.MenuItem {
            text: "Edit apps.json"
            icon.name: "document-edit"
            enabled: menus.appsConfigPath.length > 0
            onTriggered: menus.editAppsRequested(menus.appsConfigPath)
        }
    }

    Controls.Menu {
        id: itemContextMenu

        Controls.MenuItem {
            text: menus.currentTabIndex === 0 ? "Open in Code" : "Open"
            icon.name: menus.currentTabIndex === 0 ? "vscode" : "document-open"
            onTriggered: menus.openPrimaryRequested(
                menus.contextItemPath,
                menus.contextItemExists
            )
        }

        Controls.MenuItem {
            text: "Preview"
            icon.name: "quickview"
            onTriggered: menus.previewRequested(
                menus.contextItemPath,
                menus.contextItemExists
            )
        }

        Controls.MenuItem {
            text: "Open with…"
            icon.name: "system-run"
            onTriggered: menus.openWithRequested(
                menus.contextItemPath,
                menus.contextItemExists
            )
        }

        Controls.MenuItem {
            text: "Open Containing Folder"
            icon.name: "folder-open"
            onTriggered: menus.openFolderRequested(menus.contextItemPath)
        }

        Controls.MenuItem {
            text: "Open in Terminal"
            icon.name: "utilities-terminal"
            onTriggered: menus.openTerminalRequested(
                menus.contextItemPath,
                menus.contextItemExists
            )
        }

        Controls.MenuItem {
            visible: !ItemUtils.isFolderKind(menus.contextItemKind)
            text: "Edit in Terminal"
            icon.name: "document-edit"
            onTriggered: menus.editInTerminalRequested(
                menus.contextItemPath,
                menus.contextItemExists
            )
        }

        Controls.MenuSeparator {}

        Controls.MenuItem {
            text: menus.contextItemFavorite
                ? "Remove from Favorites"
                : "Add to Favorites"
            icon.name: menus.contextItemFavorite
                ? "non-starred-symbolic"
                : "starred-symbolic"
            onTriggered: menus.toggleFavoriteRequested(menus.contextItemPath)
        }

        Controls.MenuItem {
            visible: menus.currentTabIndex === 4
                || ItemUtils.normalizedKind(menus.contextItemKind) === "file"
                || ItemUtils.isFolderKind(menus.contextItemKind)
            text: menus.contextItemPinned
                ? "Remove from Pinned"
                : "Add to Pinned"
            icon.name: menus.contextItemPinned ? "list-remove" : "list-add"
            onTriggered: menus.togglePinnedRequested(
                menus.contextItemPath,
                !menus.contextItemPinned
            )
        }

        Controls.MenuItem {
            text: "Rename (Alias)…"
            icon.name: "edit-rename"
            onTriggered: menus.openRenameAliasDialog()
        }

        Controls.MenuItem {
            text: "Edit Note / Deadline…"
            icon.name: "view-pim-notes"
            onTriggered: menus.openPinnedMetaDialog()
        }

        Controls.MenuSeparator {}

        Controls.MenuItem {
            text: "Copy Path"
            icon.name: "edit-copy"
            onTriggered: menus.copyPathRequested(menus.contextItemPath)
        }

        Controls.MenuItem {
            text: "Copy Name"
            icon.name: "edit-copy"
            onTriggered: menus.copyNameRequested(menus.contextItemName)
        }

        Controls.MenuItem {
            visible: !ItemUtils.isFolderKind(menus.contextItemKind)
            text: "Copy Content"
            icon.name: "edit-copy"
            onTriggered: menus.copyContentRequested(
                menus.contextItemPath,
                menus.contextItemExists
            )
        }

        Controls.MenuItem {
            visible: ItemUtils.isFolderKind(menus.contextItemKind)
            text: "Copy File List"
            icon.name: "edit-copy"
            onTriggered: menus.copyFolderFilesRequested(
                menus.contextItemPath,
                menus.contextItemExists
            )
        }
    }
}
