import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import QtQuick.Dialogs as Dialogs
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as Plasma5Support

Controls.ScrollView {
    id: configPage

    Controls.ScrollBar.horizontal.policy: Controls.ScrollBar.AlwaysOff

    property bool unsavedChanges: false
    property string configFilePath: ""
    property string appsFilePath: ""
    property string statusMessage: ""

    readonly property string helperPath: decodeURIComponent(
        Qt.resolvedUrl("../scripts/main.py").toString().replace(/^file:\/\//, "")
    )

    function shQuote(value) {
        return "'" + String(value).replace(/'/g, "'\\''") + "'"
    }

    function localPathFromUrl(url) {
        var value = String(url)
        if (value.startsWith("file://")) {
            value = value.replace("file://", "")
        }
        return decodeURIComponent(value)
    }

    function runHelper(args, callback) {
        configExec.exec("python3 " + shQuote(helperPath) + " " + args, callback)
    }

    function loadSettings() {
        runHelper("--get-config", function(cmd, exitCode, exitStatus, stdout, stderr) {
            if (exitCode !== 0) {
                statusMessage = "Failed to load config.json."
                return
            }
            try {
                const payload = JSON.parse(String(stdout || "").trim())
                if (!payload || !payload.ok || !payload.config) return

                const cfg = payload.config
                configFilePath = String(payload.configPath || "")
                maxItemsSpin.value = Number(cfg.max_items) || 50
                pageSizeSpin.value = Number(cfg.page_size) || 16
                refreshIntervalSpin.value = Number(cfg.refresh_interval) || 0
                showMissingCheck.checked = Boolean(cfg.show_missing_files)
                showVscodeCheck.checked = cfg.show_vscode_tab !== false
                showFilesCheck.checked = cfg.show_files_tab !== false
                showDirsCheck.checked = cfg.show_directories_tab !== false
                showMostUsedCheck.checked = cfg.show_most_used_tab !== false
                showPinnedCheck.checked = cfg.show_pinned_tab !== false
                vscodeDbField.text = String(cfg.vscode_db_path || "")
                terminalField.text = String(cfg.terminal || "")

                const dirs = Array.isArray(cfg.excluded_directories)
                    ? cfg.excluded_directories
                    : []
                excludedArea.text = dirs.join("\n")
                unsavedChanges = false
                statusMessage = ""
            } catch (e) {
                statusMessage = "Could not parse config.json response."
            }
        })

        runHelper("--apps-path", function(cmd, exitCode, exitStatus, stdout, stderr) {
            if (exitCode !== 0) return
            try {
                const payload = JSON.parse(String(stdout || "").trim())
                if (payload && payload.ok && payload.appsPath) {
                    appsFilePath = String(payload.appsPath)
                }
            } catch (e) {
                // Ignore non-fatal lookup error
            }
        })
    }

    function saveConfig() {
        const excluded = excludedArea.text
            .split("\n")
            .map(line => line.trim())
            .filter(line => line.length > 0)

        const payload = {
            max_items: maxItemsSpin.value,
            page_size: pageSizeSpin.value,
            refresh_interval: refreshIntervalSpin.value,
            show_missing_files: showMissingCheck.checked,
            show_vscode_tab: showVscodeCheck.checked,
            show_files_tab: showFilesCheck.checked,
            show_directories_tab: showDirsCheck.checked,
            show_most_used_tab: showMostUsedCheck.checked,
            show_pinned_tab: showPinnedCheck.checked,
            vscode_db_path: vscodeDbField.text.trim(),
            terminal: terminalField.text.trim(),
            excluded_directories: excluded
        }

        const args = "--set-config " + shQuote(JSON.stringify(payload))
        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            if (exitCode !== 0) {
                statusMessage = "Failed to save config.json."
                return
            }
            unsavedChanges = false
            statusMessage = "Configuration saved to config.json."
        })
    }

    Plasma5Support.DataSource {
        id: configExec
        engine: "executable"
        connectedSources: []
        property var callbacks: ({})

        function exec(cmd, callback) {
            let candidate = cmd
            while (connectedSources.indexOf(candidate) !== -1 || callbacks[candidate]) {
                candidate += " "
            }
            if (callback) callbacks[candidate] = callback
            connectSource(candidate)
        }

        onNewData: function(sourceName, data) {
            const cb = callbacks[sourceName]
            if (cb) {
                cb(
                    sourceName,
                    data["exit code"],
                    data["exit status"],
                    data["stdout"] || "",
                    data["stderr"] || ""
                )
                delete callbacks[sourceName]
            }
            disconnectSource(sourceName)
        }
    }

    Dialogs.FileDialog {
        id: dbFileDialog
        title: "Select VS Code state.vscdb"
        nameFilters: ["VS Code DB (state.vscdb *.vscdb)", "All files (*)"]
        onAccepted: {
            vscodeDbField.text = configPage.localPathFromUrl(dbFileDialog.selectedFile)
            configPage.unsavedChanges = true
        }
    }

    Dialogs.FolderDialog {
        id: excludedDirDialog
        title: "Exclude directory"
        onAccepted: {
            const dirPath = configPage.localPathFromUrl(excludedDirDialog.selectedFolder)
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

        Kirigami.Separator {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Visible Tabs"
        }

        Controls.CheckBox {
            id: showVscodeCheck
            text: "Show VS Code tab"
            checked: true
            onToggled: configPage.unsavedChanges = true
        }

        Controls.CheckBox {
            id: showFilesCheck
            text: "Show Files tab"
            checked: true
            onToggled: configPage.unsavedChanges = true
        }

        Controls.CheckBox {
            id: showDirsCheck
            text: "Show Folders tab"
            checked: true
            onToggled: configPage.unsavedChanges = true
        }

        Controls.CheckBox {
            id: showMostUsedCheck
            text: "Show Most Used tab"
            checked: true
            onToggled: configPage.unsavedChanges = true
        }

        Controls.CheckBox {
            id: showPinnedCheck
            text: "Show Pinned tab"
            checked: true
            onToggled: configPage.unsavedChanges = true
        }

        Kirigami.Separator {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Paths & Applications"
        }

        RowLayout {
            Kirigami.FormData.label: "VS Code database override:"
            Layout.fillWidth: true

            Controls.TextField {
                id: vscodeDbField
                Layout.fillWidth: true
                placeholderText: "Empty = automatic detection"
                onTextEdited: configPage.unsavedChanges = true
            }

            Controls.Button {
                text: "Browse..."
                onClicked: dbFileDialog.open()
            }

            Controls.Button {
                text: "Clear"
                enabled: vscodeDbField.text.length > 0
                onClicked: {
                    vscodeDbField.text = ""
                    configPage.unsavedChanges = true
                }
            }
        }

        Controls.TextField {
            id: terminalField
            Kirigami.FormData.label: "Preferred terminal:"
            Layout.fillWidth: true
            placeholderText: "Empty = automatic detection (konsole, kitty, ...)"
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
                text: "Add directory..."
                icon.name: "folder-new"
                onClicked: excludedDirDialog.open()
            }
        }

        Flow {
            Kirigami.FormData.label: "Configuration files:"
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            Controls.Button {
                text: "Open config.json"
                enabled: configPage.configFilePath.length > 0
                onClicked: configPage.runHelper(
                    "--open " + configPage.shQuote(configPage.configFilePath) + " --app default",
                    null
                )
            }

            Controls.Button {
                text: "Open apps.json"
                enabled: configPage.appsFilePath.length > 0
                onClicked: configPage.runHelper(
                    "--open " + configPage.shQuote(configPage.appsFilePath) + " --app default",
                    null
                )
            }

            Controls.Button {
                text: "Save"
                icon.name: "document-save"
                enabled: configPage.unsavedChanges
                onClicked: configPage.saveConfig()
            }
        }

        Controls.Label {
            visible: configPage.statusMessage.length > 0
            text: configPage.statusMessage
            opacity: 0.8
        }
    }
}
