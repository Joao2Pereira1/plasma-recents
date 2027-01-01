import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import "components" as Components
import "js/shortcutUtils.js" as ShortcutUtils

Controls.ScrollView {
    id: shortcutsPage

    Controls.ScrollBar.horizontal.policy: Controls.ScrollBar.AlwaysOff
    contentWidth: availableWidth

    property bool unsavedChanges: false
    property string statusMessage: ""
    property var shortcutValues: ShortcutUtils.resolveShortcuts({})
    property var conflictsMap: ({})

    readonly property bool hasConflicts: Object.keys(conflictsMap).length > 0

    function recomputeConflicts() {
        shortcutsPage.conflictsMap = ShortcutUtils.findShortcutConflicts(
            shortcutsPage.shortcutValues
        )
    }

    function updateShortcutValue(actionKey, newSequence) {
        const next = Object.assign({}, shortcutsPage.shortcutValues)
        next[actionKey] = String(newSequence || "")
        shortcutsPage.shortcutValues = next
        shortcutsPage.recomputeConflicts()
        shortcutsPage.unsavedChanges = true
    }

    function resetSingleShortcut(actionKey) {
        const fallback = ShortcutUtils.DEFAULT_SHORTCUTS[actionKey] || ""
        shortcutsPage.updateShortcutValue(actionKey, fallback)
    }

    function resetAllShortcuts() {
        shortcutsPage.shortcutValues = ShortcutUtils.resolveShortcuts({})
        shortcutsPage.recomputeConflicts()
        shortcutsPage.unsavedChanges = true
        shortcutsPage.statusMessage = "Shortcuts reset to defaults (click Apply to save)."
    }

    function conflictSummaryText() {
        const keys = Object.keys(shortcutsPage.conflictsMap)
        if (keys.length === 0) return ""
        const labelsByKey = ({})
        for (let i = 0; i < ShortcutUtils.SHORTCUT_DEFINITIONS.length; ++i) {
            const def = ShortcutUtils.SHORTCUT_DEFINITIONS[i]
            labelsByKey[def.key] = def.label
        }
        const names = keys.map(function(key) {
            return labelsByKey[key] || key
        })
        return "Shortcut conflict detected between: " + names.join(", ")
            + ". Resolve duplicates before saving."
    }

    function loadSettings() {
        backend.callJson(
            "--get-config",
            function(payload) {
                if (!payload.config) return
                shortcutsPage.shortcutValues = ShortcutUtils.resolveShortcuts(
                    payload.config
                )
                shortcutsPage.recomputeConflicts()
                shortcutsPage.unsavedChanges = false
                shortcutsPage.statusMessage = ""
            },
            function(errMsg) {
                shortcutsPage.statusMessage = errMsg
            },
            "Failed to load shortcuts from config.json."
        )
    }

    function saveConfig() {
        shortcutsPage.recomputeConflicts()
        if (shortcutsPage.hasConflicts) {
            shortcutsPage.statusMessage = shortcutsPage.conflictSummaryText()
            return
        }

        const cleaned = ({})
        const keys = Object.keys(ShortcutUtils.DEFAULT_SHORTCUTS)
        for (let i = 0; i < keys.length; ++i) {
            const key = keys[i]
            const val = String(shortcutsPage.shortcutValues[key] || "").trim()
            cleaned[key] = val.length > 0
                ? val
                : ShortcutUtils.DEFAULT_SHORTCUTS[key]
        }

        const payload = {
            shortcuts: cleaned,
            preview_shortcut: cleaned.preview
        }

        const args = "--set-config " + backend.shQuote(JSON.stringify(payload))
        backend.callJson(
            args,
            function(response) {
                if (response.config) {
                    shortcutsPage.shortcutValues = ShortcutUtils.resolveShortcuts(
                        response.config
                    )
                    shortcutsPage.recomputeConflicts()
                }
                shortcutsPage.unsavedChanges = false
                shortcutsPage.statusMessage = "Shortcuts saved to config.json."
            },
            function(errMsg) {
                shortcutsPage.statusMessage = errMsg
            },
            "Failed to save shortcuts to config.json."
        )
    }

    Components.BackendClient {
        id: backend
    }

    Component.onCompleted: Qt.callLater(loadSettings)

    Item {
        width: shortcutsPage.availableWidth
        implicitHeight: shortcutsForm.implicitHeight + Kirigami.Units.largeSpacing * 2

        Kirigami.FormLayout {
            id: shortcutsForm
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: Kirigami.Units.largeSpacing

            Kirigami.InlineMessage {
            Layout.fillWidth: true
            Layout.preferredWidth: 0
            type: Kirigami.MessageType.Error
            visible: shortcutsPage.hasConflicts
            text: shortcutsPage.conflictSummaryText()
        }

        Kirigami.Separator {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Customizable Popup Shortcuts"
        }

        Repeater {
            model: ShortcutUtils.SHORTCUT_DEFINITIONS

            delegate: RowLayout {
                required property var modelData
                readonly property string actionKey: modelData.key
                readonly property string currentValue:
                    shortcutsPage.shortcutValues[actionKey] !== undefined
                        ? String(shortcutsPage.shortcutValues[actionKey])
                        : String(modelData.defaultSequence)
                readonly property bool isConflicting:
                    Boolean(shortcutsPage.conflictsMap[actionKey])

                Kirigami.FormData.label: modelData.label + ":"
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                Components.ShortcutCaptureButton {
                    Layout.fillWidth: true
                    Layout.minimumWidth: Kirigami.Units.gridUnit * 8
                    Layout.maximumWidth: Kirigami.Units.gridUnit * 16
                    sequence: parent.currentValue
                    placeholderSequence: modelData.defaultSequence
                    onShortcutCaptured: function(newSequence) {
                        shortcutsPage.updateShortcutValue(
                            parent.actionKey,
                            newSequence
                        )
                    }
                    Controls.ToolTip.visible: hovered
                    Controls.ToolTip.text: modelData.description
                        + " (Click and press keys; Esc to cancel)"
                }

                Kirigami.Icon {
                    visible: parent.isConflicting
                    source: "dialog-warning"
                    implicitWidth: Kirigami.Units.iconSizes.small
                    implicitHeight: Kirigami.Units.iconSizes.small
                }

                Controls.Button {
                    text: "Reset"
                    enabled: parent.currentValue.trim() !== modelData.defaultSequence
                    onClicked: shortcutsPage.resetSingleShortcut(parent.actionKey)
                }
            }
        }

        Controls.Button {
            text: "Reset All to Defaults"
            icon.name: "edit-undo"
            onClicked: shortcutsPage.resetAllShortcuts()
        }

        Kirigami.Separator {
            Kirigami.FormData.isSection: true
            Kirigami.FormData.label: "Fixed Navigation Shortcuts"
        }

        Controls.Label {
            Layout.fillWidth: true
            Layout.preferredWidth: 0
            wrapMode: Text.Wrap
            opacity: 0.78
            text: "Up / Down: move selection\n"
                + "Enter: open item  |  Shift+Enter: open containing folder\n"
                + "Ctrl+1..5: jump to visible tab\n"
                + "Escape: close preview, clear filters, or close popup"
        }

        Controls.Label {
            visible: shortcutsPage.statusMessage.length > 0
            text: shortcutsPage.statusMessage
            wrapMode: Text.Wrap
            Layout.fillWidth: true
            Layout.preferredWidth: 0
            opacity: 0.85
        }
        }
    }
}
