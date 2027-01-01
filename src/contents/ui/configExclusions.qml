import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import QtQuick.Dialogs as Dialogs
import org.kde.kirigami as Kirigami
import "components" as Components

Controls.ScrollView {
    id: exclusionsPage

    Controls.ScrollBar.horizontal.policy: Controls.ScrollBar.AlwaysOff
    contentWidth: availableWidth

    property bool unsavedChanges: false
    property string statusMessage: ""
    property var hiddenItems: []

    function loadSettings() {
        backend.callJson(
            "--get-config",
            function(payload) {
                if (!payload.config) return
                const cfg = payload.config
                const dirs = Array.isArray(cfg.excluded_directories)
                    ? cfg.excluded_directories
                    : []
                excludedArea.text = dirs.join("\n")

                const exts = Array.isArray(cfg.excluded_extensions)
                    ? cfg.excluded_extensions
                    : []
                excludedExtField.text = exts.join(", ")

                const hidden = Array.isArray(cfg.hidden_items)
                    ? cfg.hidden_items
                    : []
                exclusionsPage.hiddenItems = hidden.slice()
                exclusionsPage.unsavedChanges = false
                exclusionsPage.statusMessage = ""
            },
            function(errMsg) {
                exclusionsPage.statusMessage = errMsg
            },
            "Failed to load exclusions from config.json."
        )
    }

    function restoreHiddenItem(targetPath) {
        exclusionsPage.hiddenItems = exclusionsPage.hiddenItems.filter(
            function(item) { return item !== targetPath }
        )
        exclusionsPage.unsavedChanges = true
    }

    function restoreAllHiddenItems() {
        if (exclusionsPage.hiddenItems.length === 0) return
        exclusionsPage.hiddenItems = []
        exclusionsPage.unsavedChanges = true
    }

    function saveConfig() {
        const excluded = excludedArea.text
            .split("\n")
            .map(function(line) { return line.trim() })
            .filter(function(line) { return line.length > 0 })

        const excludedExts = excludedExtField.text
            .split(/[,\s]+/)
            .map(function(token) { return token.trim() })
            .filter(function(token) { return token.length > 0 })

        const payload = {
            excluded_directories: excluded,
            excluded_extensions: excludedExts,
            hidden_items: exclusionsPage.hiddenItems
        }

        const args = "--set-config " + backend.shQuote(JSON.stringify(payload))
        backend.callJson(
            args,
            function(response) {
                if (response.config && Array.isArray(response.config.hidden_items)) {
                    exclusionsPage.hiddenItems = response.config.hidden_items.slice()
                }
                exclusionsPage.unsavedChanges = false
                exclusionsPage.statusMessage = "Exclusions saved to config.json."
            },
            function(errMsg) {
                exclusionsPage.statusMessage = errMsg
            },
            "Failed to save exclusions to config.json."
        )
    }

    Components.BackendClient {
        id: backend
    }

    Dialogs.FolderDialog {
        id: excludedDirDialog
        title: "Exclude directory"
        onAccepted: {
            const dirPath = backend.localPathFromUrl(excludedDirDialog.selectedFolder)
            if (dirPath) {
                const existing = excludedArea.text.trim()
                excludedArea.text = existing ? existing + "\n" + dirPath : dirPath
                exclusionsPage.unsavedChanges = true
            }
        }
    }

    Component.onCompleted: Qt.callLater(loadSettings)

    Item {
        width: exclusionsPage.availableWidth
        implicitHeight: exclusionsForm.implicitHeight + Kirigami.Units.largeSpacing * 2

        Kirigami.FormLayout {
            id: exclusionsForm
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: Kirigami.Units.largeSpacing

            Kirigami.Separator {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Directories & File Types"
        }

        ColumnLayout {
            Kirigami.FormData.label: "Excluded directories (one per line):"
            Kirigami.FormData.labelAlignment: Qt.AlignTop
            Layout.fillWidth: true
            Layout.preferredWidth: Kirigami.Units.gridUnit * 22
            spacing: Kirigami.Units.smallSpacing

            Controls.TextArea {
                id: excludedArea
                Layout.fillWidth: true
                implicitHeight: Kirigami.Units.gridUnit * 6
                placeholderText: "/home/user/Downloads"
                onTextChanged: exclusionsPage.unsavedChanges = true
            }

            Controls.Button {
                text: "Add directory…"
                icon.name: "folder-new"
                onClicked: excludedDirDialog.open()
            }
        }

        Controls.TextField {
            id: excludedExtField
            Kirigami.FormData.label: "Excluded file extensions:"
            Layout.fillWidth: true
            Layout.preferredWidth: Kirigami.Units.gridUnit * 22
            placeholderText: ".png, .tmp, .log"
            onTextEdited: exclusionsPage.unsavedChanges = true
        }

        Kirigami.Separator {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Hidden Items (Recents Only)"
        }

        ColumnLayout {
            Kirigami.FormData.label: "Hidden paths:"
            Kirigami.FormData.labelAlignment: Qt.AlignTop
            Layout.fillWidth: true
            Layout.preferredWidth: Kirigami.Units.gridUnit * 22
            spacing: Kirigami.Units.smallSpacing

            Controls.Label {
                visible: exclusionsPage.hiddenItems.length === 0
                text: "No hidden items. Right-click any recent item and choose \"Hide from Recents\"."
                wrapMode: Text.Wrap
                opacity: 0.72
                Layout.fillWidth: true
                Layout.preferredWidth: 0
            }

            Controls.Label {
                text: "Note: If you hide an item while Settings is open, click Refresh or reopen Settings to update this list."
                wrapMode: Text.Wrap
                opacity: 0.68
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.9
                Layout.fillWidth: true
                Layout.preferredWidth: 0
            }

            Repeater {
                model: exclusionsPage.hiddenItems

                delegate: RowLayout {
                    required property string modelData
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing

                    Controls.Label {
                        text: modelData
                        elide: Text.ElideLeft
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                    }

                    Controls.Button {
                        text: "Restore"
                        icon.name: "view-visible"
                        onClicked: exclusionsPage.restoreHiddenItem(modelData)
                    }
                }
            }

            RowLayout {
                spacing: Kirigami.Units.smallSpacing

                Controls.Button {
                    text: "Refresh"
                    icon.name: "view-refresh"
                    onClicked: exclusionsPage.loadSettings()
                }

                Controls.Button {
                    visible: exclusionsPage.hiddenItems.length > 1
                    text: "Restore All (" + exclusionsPage.hiddenItems.length + ")"
                    icon.name: "edit-undo"
                    onClicked: exclusionsPage.restoreAllHiddenItems()
                }
            }
        }

        Controls.Label {
            visible: exclusionsPage.statusMessage.length > 0
            text: exclusionsPage.statusMessage
            wrapMode: Text.Wrap
            Layout.fillWidth: true
            Layout.preferredWidth: 0
            opacity: 0.85
        }
        }
    }
}
