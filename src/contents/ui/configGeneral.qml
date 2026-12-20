import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import QtQuick.Dialogs as Dialogs
import org.kde.kirigami as Kirigami
import "components" as Components

Controls.ScrollView {
    id: configPage

    Controls.ScrollBar.horizontal.policy: Controls.ScrollBar.AlwaysOff

    property bool unsavedChanges: false
    property string configFilePath: ""
    property string appsFilePath: ""
    property string statusMessage: ""
    property bool vscodeDbValid: true

    readonly property int enabledTabCount:
        (showVscodeCheck.checked ? 1 : 0)
        + (showFilesCheck.checked ? 1 : 0)
        + (showDirsCheck.checked ? 1 : 0)
        + (showMostUsedCheck.checked ? 1 : 0)
        + (showPinnedCheck.checked ? 1 : 0)

    function loadSettings() {
        backend.callJson(
            "--get-config",
            function(payload) {
                if (!payload.config) return
                const cfg = payload.config
                configFilePath = String(payload.configPath || "")
                vscodeDbValid = payload.vscodeDbValid !== false
                maxItemsSpin.value = Number(cfg.max_items) || 50
                pageSizeSpin.value = Number(cfg.page_size) || 16
                refreshIntervalSpin.value = Number(cfg.refresh_interval) || 0
                showMissingCheck.checked = Boolean(cfg.show_missing_files)
                coloredBadgesCheck.checked = Boolean(cfg.colored_badges)
                showVscodeCheck.checked = cfg.show_vscode_tab !== false
                showFilesCheck.checked = cfg.show_files_tab !== false
                showDirsCheck.checked = cfg.show_directories_tab !== false
                showMostUsedCheck.checked = cfg.show_most_used_tab !== false
                showPinnedCheck.checked = cfg.show_pinned_tab !== false
                vscodeDbField.text = String(cfg.vscode_db_path || "")
                terminalField.text = String(cfg.terminal || "")
                terminalEditorField.text = String(cfg.terminal_editor || "")
                previewShortcutField.text = String(cfg.preview_shortcut || "Space")

                const dirs = Array.isArray(cfg.excluded_directories)
                    ? cfg.excluded_directories
                    : []
                excludedArea.text = dirs.join("\n")

                const exts = Array.isArray(cfg.excluded_extensions)
                    ? cfg.excluded_extensions
                    : []
                excludedExtField.text = exts.join(", ")
                unsavedChanges = false
                statusMessage = ""
            },
            function(errMsg) {
                statusMessage = errMsg
            },
            "Failed to load config.json."
        )

        backend.callJson(
            "--apps-path",
            function(payload) {
                if (payload.appsPath) {
                    appsFilePath = String(payload.appsPath)
                }
            },
            null
        )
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
            max_items: maxItemsSpin.value,
            page_size: pageSizeSpin.value,
            refresh_interval: refreshIntervalSpin.value,
            show_missing_files: showMissingCheck.checked,
            colored_badges: coloredBadgesCheck.checked,
            show_vscode_tab: showVscodeCheck.checked,
            show_files_tab: showFilesCheck.checked,
            show_directories_tab: showDirsCheck.checked,
            show_most_used_tab: showMostUsedCheck.checked,
            show_pinned_tab: showPinnedCheck.checked,
            vscode_db_path: vscodeDbField.text.trim(),
            terminal: terminalField.text.trim(),
            terminal_editor: terminalEditorField.text.trim(),
            preview_shortcut: previewShortcutField.text.trim() || "Space",
            excluded_directories: excluded,
            excluded_extensions: excludedExts
        }

        const args = "--set-config " + backend.shQuote(JSON.stringify(payload))
        backend.callJson(
            args,
            function(response) {
                vscodeDbValid = response.vscodeDbValid !== false
                unsavedChanges = false
                statusMessage = vscodeDbValid
                    ? "Configuration saved to config.json."
                    : "Saved, but the configured VS Code database file does not exist."
            },
            function(errMsg) {
                statusMessage = errMsg
            },
            "Failed to save config.json."
        )
    }

    Components.BackendClient {
        id: backend
    }

    Dialogs.FileDialog {
        id: dbFileDialog
        title: "Select VS Code state.vscdb"
        nameFilters: ["VS Code DB (state.vscdb *.vscdb)", "All files (*)"]
        onAccepted: {
            vscodeDbField.text = backend.localPathFromUrl(dbFileDialog.selectedFile)
            configPage.unsavedChanges = true
        }
    }

    Dialogs.FolderDialog {
        id: excludedDirDialog
        title: "Exclude directory"
        onAccepted: {
            const dirPath = backend.localPathFromUrl(excludedDirDialog.selectedFolder)
            if (dirPath) {
                const existing = excludedArea.text.trim()
                excludedArea.text = existing ? existing + "\n" + dirPath : dirPath
                configPage.unsavedChanges = true
            }
        }
    }

    Component.onCompleted: Qt.callLater(loadSettings)

    Kirigami.FormLayout {
        width: configPage.availableWidth

        Controls.SpinBox {
            id: maxItemsSpin
            Kirigami.FormData.label: "Maximum items per source:"
            from: 5
            to: 500
            value: 50
            onValueModified: configPage.unsavedChanges = true
        }

        Controls.SpinBox {
            id: pageSizeSpin
            Kirigami.FormData.label: "Items per page:"
            from: 5
            to: 200
            value: 16
            onValueModified: configPage.unsavedChanges = true
        }

        Controls.SpinBox {
            id: refreshIntervalSpin
            Kirigami.FormData.label: "Auto-refresh interval (seconds, 0 = off):"
            from: 0
            to: 3600
            stepSize: 10
            value: 0
            onValueModified: configPage.unsavedChanges = true
        }

        Controls.CheckBox {
            id: showMissingCheck
            Kirigami.FormData.label: "Missing items:"
            text: "Show items that no longer exist on disk"
            onToggled: configPage.unsavedChanges = true
        }

        Controls.CheckBox {
            id: coloredBadgesCheck
            Kirigami.FormData.label: "Badges:"
            text: "Use colored category and project badges"
            onToggled: configPage.unsavedChanges = true
        }

        Kirigami.Separator {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Visible Tabs (at least one required)"
        }

        Controls.CheckBox {
            id: showVscodeCheck
            text: "Show VS Code tab"
            checked: true
            enabled: !checked || configPage.enabledTabCount > 1
            onToggled: configPage.unsavedChanges = true
        }

        Controls.CheckBox {
            id: showFilesCheck
            text: "Show Files tab"
            checked: true
            enabled: !checked || configPage.enabledTabCount > 1
            onToggled: configPage.unsavedChanges = true
        }

        Controls.CheckBox {
            id: showDirsCheck
            text: "Show Folders tab"
            checked: true
            enabled: !checked || configPage.enabledTabCount > 1
            onToggled: configPage.unsavedChanges = true
        }

        Controls.CheckBox {
            id: showMostUsedCheck
            text: "Show Most Used tab"
            checked: true
            enabled: !checked || configPage.enabledTabCount > 1
            onToggled: configPage.unsavedChanges = true
        }

        Controls.CheckBox {
            id: showPinnedCheck
            text: "Show Pinned tab"
            checked: true
            enabled: !checked || configPage.enabledTabCount > 1
            onToggled: configPage.unsavedChanges = true
        }

        Kirigami.Separator {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Paths & Applications"
        }

        ColumnLayout {
            Kirigami.FormData.label: "VS Code database override:"
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            RowLayout {
                Layout.fillWidth: true

                Controls.TextField {
                    id: vscodeDbField
                    Layout.fillWidth: true
                    placeholderText: "Empty = automatic detection"
                    onTextEdited: configPage.unsavedChanges = true
                }

                Controls.Button {
                    text: "Browse…"
                    onClicked: dbFileDialog.open()
                }

                Controls.Button {
                    text: "Clear"
                    enabled: vscodeDbField.text.length > 0
                    onClicked: {
                        vscodeDbField.text = ""
                        configPage.vscodeDbValid = true
                        configPage.unsavedChanges = true
                    }
                }
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                type: Kirigami.MessageType.Warning
                visible: vscodeDbField.text.trim().length > 0 && !configPage.vscodeDbValid
                text: "The configured state.vscdb file was not found on disk."
            }
        }

        Controls.TextField {
            id: terminalField
            Kirigami.FormData.label: "Preferred terminal:"
            Layout.fillWidth: true
            placeholderText: "Empty = automatic detection (konsole, kitty, …)"
            onTextEdited: configPage.unsavedChanges = true
        }

        Controls.TextField {
            id: terminalEditorField
            Kirigami.FormData.label: "Preferred CLI editor:"
            Layout.fillWidth: true
            placeholderText: "Empty = auto (micro, nvim, vim, nano) or binary path"
            onTextEdited: configPage.unsavedChanges = true
        }

        Controls.TextField {
            id: previewShortcutField
            Kirigami.FormData.label: "Preview shortcut:"
            Layout.fillWidth: true
            placeholderText: "Space (or Ctrl+Space, F3, …)"
            onTextEdited: configPage.unsavedChanges = true
        }

        ColumnLayout {
            Kirigami.FormData.label: "Excluded directories (one per line):"
            Layout.fillWidth: true

            Controls.TextArea {
                id: excludedArea
                Layout.fillWidth: true
                implicitHeight: Kirigami.Units.gridUnit * 5
                placeholderText: "/home/user/Downloads"
                onTextChanged: configPage.unsavedChanges = true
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
            placeholderText: ".png, .tmp, .log"
            onTextEdited: configPage.unsavedChanges = true
        }

        Flow {
            Kirigami.FormData.label: "Configuration files:"
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            Controls.Button {
                text: "Open config.json"
                icon.name: "document-edit"
                enabled: configPage.configFilePath.length > 0
                onClicked: backend.runRaw(
                    "--open " + backend.shQuote(configPage.configFilePath) + " --app default",
                    null
                )
            }

            Controls.Button {
                text: "Open apps.json"
                icon.name: "document-edit"
                enabled: configPage.appsFilePath.length > 0
                onClicked: backend.runRaw(
                    "--open " + backend.shQuote(configPage.appsFilePath) + " --app default",
                    null
                )
            }
        }

        Controls.Label {
            visible: configPage.statusMessage.length > 0
            text: configPage.statusMessage
            opacity: 0.85
        }
    }
}
