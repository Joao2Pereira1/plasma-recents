import QtQuick

// Centralized keyboard shortcuts for the popup window.
Item {
    id: shortcutController

    visible: false
    width: 0
    height: 0

    property bool active: false
    property bool previewOpen: false
    property bool dialogOpen: false
    property bool searchHasFocus: false
    property string previewShortcut: "Space"

    signal escapeActivated()
    signal refreshActivated()
    signal focusSearchActivated()
    signal selectTabActivated(int visiblePosition)
    signal copyPathActivated()
    signal copyContentOrListActivated()
    signal editNoteActivated()
    signal togglePreviewActivated()

    Shortcut {
        sequence: "Escape"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.escapeActivated()
    }

    Shortcut {
        sequence: "F5"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.refreshActivated()
    }

    Shortcut {
        sequence: "Ctrl+F"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.focusSearchActivated()
    }

    Shortcut {
        sequence: "Ctrl+1"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.selectTabActivated(0)
    }

    Shortcut {
        sequence: "Ctrl+2"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.selectTabActivated(1)
    }

    Shortcut {
        sequence: "Ctrl+3"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.selectTabActivated(2)
    }

    Shortcut {
        sequence: "Ctrl+4"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.selectTabActivated(3)
    }

    Shortcut {
        sequence: "Ctrl+5"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.selectTabActivated(4)
    }

    Shortcut {
        sequence: "Ctrl+Shift+C"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.copyPathActivated()
    }

    Shortcut {
        sequence: "Ctrl+Alt+C"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.copyContentOrListActivated()
    }

    Shortcut {
        sequence: "Ctrl+E"
        context: Qt.WindowShortcut
        enabled: shortcutController.active && !shortcutController.previewOpen
        onActivated: shortcutController.editNoteActivated()
    }

    Shortcut {
        readonly property string configuredSeq:
            String(shortcutController.previewShortcut || "Space").trim() || "Space"
        sequence: configuredSeq
        context: Qt.WindowShortcut
        enabled: shortcutController.active
            && !shortcutController.dialogOpen
            && (configuredSeq.toLowerCase() !== "space"
                || !shortcutController.searchHasFocus)
        onActivated: shortcutController.togglePreviewActivated()
    }
}
