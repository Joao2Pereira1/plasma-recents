import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import QtQuick.Dialogs as Dialogs
import org.kde.kirigami as Kirigami
import "../js/dateUtils.js" as DateUtils

// Modal dialogs for item aliases, universal notes/deadlines, and file pickers.
Item {
    id: dialogs

    visible: false
    width: 0
    height: 0

    property Item popupHost: null
    property string targetItemPath: ""
    property string targetItemName: ""

    signal renameAliasAccepted(string path, string alias)
    signal itemNoteAccepted(string path, string note, string dueDate)
    signal addAppSelected(string executableUrl)
    signal addPinnedFileSelected(string fileUrl)
    signal addPinnedFolderSelected(string folderUrl)
    signal selectionDialogStateChanged(bool isOpen)

    function openRenameAlias(itemPath, itemName, currentAlias) {
        if (!itemPath) return
        dialogs.targetItemPath = String(itemPath)
        dialogs.targetItemName = String(itemName || "")
        if (dialogs.popupHost && renameAliasDialog.parent !== dialogs.popupHost) {
            renameAliasDialog.parent = dialogs.popupHost
        }
        aliasInputField.text = String(currentAlias || "")
        dialogs.selectionDialogStateChanged(true)
        renameAliasDialog.open()
        aliasInputField.forceActiveFocus()
        aliasInputField.selectAll()
    }

    function openNoteEditor(itemPath, noteText, dueDateText) {
        if (!itemPath) return
        dialogs.targetItemPath = String(itemPath)
        if (dialogs.popupHost && itemNoteDialog.parent !== dialogs.popupHost) {
            itemNoteDialog.parent = dialogs.popupHost
        }
        itemNoteField.text = String(noteText || "")
        itemDueDateField.text = String(dueDateText || "")
        dialogs.selectionDialogStateChanged(true)
        itemNoteDialog.open()
        itemNoteField.forceActiveFocus()
    }

    function openAddAppPicker() {
        appFileDialog.open()
    }

    function openAddPinnedFilePicker() {
        dialogs.selectionDialogStateChanged(true)
        pinnedFileDialog.open()
    }

    function openAddPinnedFolderPicker() {
        dialogs.selectionDialogStateChanged(true)
        pinnedFolderDialog.open()
    }

    Controls.Dialog {
        id: renameAliasDialog
        title: "Rename (Alias)"
        modal: true
        anchors.centerIn: Controls.Overlay.overlay
        width: dialogs.popupHost
            ? Math.min(dialogs.popupHost.width - 32, 340)
            : 320
        standardButtons: Controls.Dialog.Ok | Controls.Dialog.Cancel

        onAccepted: {
            dialogs.renameAliasAccepted(
                dialogs.targetItemPath,
                aliasInputField.text.trim()
            )
            dialogs.selectionDialogStateChanged(false)
        }
        onRejected: dialogs.selectionDialogStateChanged(false)
        onClosed: dialogs.selectionDialogStateChanged(false)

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
                placeholderText: dialogs.targetItemName
                onAccepted: renameAliasDialog.accept()
            }
        }
    }

    Controls.Dialog {
        id: itemNoteDialog
        title: "Edit Note / Deadline"
        modal: true
        anchors.centerIn: Controls.Overlay.overlay
        width: dialogs.popupHost
            ? Math.min(dialogs.popupHost.width - 32, 380)
            : 360
        standardButtons: Controls.Dialog.Ok | Controls.Dialog.Cancel

        readonly property var parsedDueDate:
            DateUtils.parseFlexibleDateInput(itemDueDateField.text)

        function syncOkButtonState() {
            const okBtn = itemNoteDialog.standardButton(Controls.Dialog.Ok)
            if (okBtn) {
                okBtn.enabled = itemNoteDialog.parsedDueDate.valid
            }
        }

        function tryAccept() {
            if (!itemNoteDialog.parsedDueDate.valid) return
            itemNoteDialog.accept()
        }

        onOpened: syncOkButtonState()
        onParsedDueDateChanged: syncOkButtonState()

        onAccepted: {
            if (!itemNoteDialog.parsedDueDate.valid) return
            dialogs.itemNoteAccepted(
                dialogs.targetItemPath,
                itemNoteField.text.trim(),
                itemNoteDialog.parsedDueDate.iso
            )
            dialogs.selectionDialogStateChanged(false)
        }
        onRejected: dialogs.selectionDialogStateChanged(false)
        onClosed: dialogs.selectionDialogStateChanged(false)

        ColumnLayout {
            width: parent.width
            spacing: 8

            Controls.Label {
                Layout.fillWidth: true
                text: "Short note:"
            }

            Controls.TextField {
                id: itemNoteField
                Layout.fillWidth: true
                placeholderText: "e.g. project delivery, review PR"
                onAccepted: itemNoteDialog.tryAccept()
            }

            Controls.Label {
                Layout.fillWidth: true
                text: "Due date (optional — day, DD/MM, or YYYY-MM-DD):"
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 6

                Controls.TextField {
                    id: itemDueDateField
                    Layout.fillWidth: true
                    placeholderText: "e.g. 20, 20/12, or 2026-12-20"
                    onAccepted: itemNoteDialog.tryAccept()
                }

                Controls.Button {
                    text: "Clear"
                    enabled: itemNoteField.text.length > 0
                        || itemDueDateField.text.length > 0
                    onClicked: {
                        itemNoteField.text = ""
                        itemDueDateField.text = ""
                    }
                }
            }

            Flow {
                Layout.fillWidth: true
                spacing: 6

                Controls.Button {
                    text: "Today"
                    onClicked: itemDueDateField.text = DateUtils.relativeIsoDate(0)
                }

                Controls.Button {
                    text: "Tomorrow"
                    onClicked: itemDueDateField.text = DateUtils.relativeIsoDate(1)
                }

                Controls.Button {
                    text: "+3d"
                    onClicked: itemDueDateField.text = DateUtils.relativeIsoDate(3)
                }

                Controls.Button {
                    text: "+7d"
                    onClicked: itemDueDateField.text = DateUtils.relativeIsoDate(7)
                }
            }

            Controls.Label {
                Layout.fillWidth: true
                visible: itemDueDateField.text.trim().length > 0
                text: itemNoteDialog.parsedDueDate.valid
                    ? itemNoteDialog.parsedDueDate.preview
                    : itemNoteDialog.parsedDueDate.error
                color: itemNoteDialog.parsedDueDate.valid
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

        onAccepted: dialogs.addAppSelected(String(appFileDialog.selectedFile))
    }

    Dialogs.FolderDialog {
        id: pinnedFolderDialog
        title: "Add folder to Pinned"
        onAccepted: {
            dialogs.addPinnedFolderSelected(String(selectedFolder))
            dialogs.selectionDialogStateChanged(false)
        }
        onRejected: dialogs.selectionDialogStateChanged(false)
    }

    Dialogs.FileDialog {
        id: pinnedFileDialog
        title: "Add file to Pinned"
        nameFilters: ["All files (*)"]

        onAccepted: {
            dialogs.addPinnedFileSelected(String(pinnedFileDialog.selectedFile))
            dialogs.selectionDialogStateChanged(false)
        }
        onRejected: dialogs.selectionDialogStateChanged(false)
    }
}
