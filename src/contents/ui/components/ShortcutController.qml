import QtQuick
import "../js/shortcutUtils.js" as ShortcutUtils

// Centralized configurable keyboard shortcuts for the popup window.
Item {
    id: shortcutController

    visible: false
    width: 0
    height: 0

    property bool active: false
    property bool previewOpen: false
    property bool dialogOpen: false
    property bool searchHasFocus: false
    property int currentTabIndex: 0
    property string previewShortcut: "Space"
    property var shortcuts: ({})

    readonly property var effectiveShortcuts: ShortcutUtils.resolveShortcuts({
        shortcuts: shortcutController.shortcuts,
        preview_shortcut: shortcutController.previewShortcut
    })

    function canTrigger(sequence) {
        if (!shortcutController.active || shortcutController.dialogOpen) {
            return false
        }
        if (ShortcutUtils.isTypingSensitiveShortcut(sequence)
                && shortcutController.searchHasFocus) {
            return false
        }
        return true
    }

    signal escapeActivated()
    signal refreshActivated()
    signal focusSearchActivated()
    signal selectTabActivated(int visiblePosition)
    signal nextTabActivated()
    signal prevTabActivated()
    signal copyPathActivated()
    signal copyContentOrListActivated()
    signal editNoteActivated()
    signal toggleFavoriteActivated()
    signal unpinSelectedActivated()
    signal togglePreviewActivated()

    Shortcut {
        sequence: "Escape"
        context: Qt.WindowShortcut
        enabled: shortcutController.active
        onActivated: shortcutController.escapeActivated()
    }

    Shortcut {
        sequence: shortcutController.effectiveShortcuts.refresh
        context: Qt.WindowShortcut
        enabled: shortcutController.canTrigger(sequence)
        onActivated: shortcutController.refreshActivated()
    }

    Shortcut {
        sequence: shortcutController.effectiveShortcuts.focus_search
        context: Qt.WindowShortcut
        enabled: shortcutController.canTrigger(sequence)
        onActivated: shortcutController.focusSearchActivated()
    }

    Shortcut {
        sequence: "Ctrl+1"
        context: Qt.WindowShortcut
        enabled: shortcutController.active && !shortcutController.dialogOpen
        onActivated: shortcutController.selectTabActivated(0)
    }

    Shortcut {
        sequence: "Ctrl+2"
        context: Qt.WindowShortcut
        enabled: shortcutController.active && !shortcutController.dialogOpen
        onActivated: shortcutController.selectTabActivated(1)
    }

    Shortcut {
        sequence: "Ctrl+3"
        context: Qt.WindowShortcut
        enabled: shortcutController.active && !shortcutController.dialogOpen
        onActivated: shortcutController.selectTabActivated(2)
    }

    Shortcut {
        sequence: "Ctrl+4"
        context: Qt.WindowShortcut
        enabled: shortcutController.active && !shortcutController.dialogOpen
        onActivated: shortcutController.selectTabActivated(3)
    }

    Shortcut {
        sequence: "Ctrl+5"
        context: Qt.WindowShortcut
        enabled: shortcutController.active && !shortcutController.dialogOpen
        onActivated: shortcutController.selectTabActivated(4)
    }

    Shortcut {
        sequence: shortcutController.effectiveShortcuts.next_tab
        context: Qt.WindowShortcut
        enabled: shortcutController.canTrigger(sequence)
            && !shortcutController.previewOpen
        onActivated: shortcutController.nextTabActivated()
    }

    Shortcut {
        sequence: shortcutController.effectiveShortcuts.prev_tab
        context: Qt.WindowShortcut
        enabled: shortcutController.canTrigger(sequence)
            && !shortcutController.previewOpen
        onActivated: shortcutController.prevTabActivated()
    }

    Shortcut {
        sequence: shortcutController.effectiveShortcuts.copy_path
        context: Qt.WindowShortcut
        enabled: shortcutController.canTrigger(sequence)
        onActivated: shortcutController.copyPathActivated()
    }

    Shortcut {
        sequence: shortcutController.effectiveShortcuts.copy_content
        context: Qt.WindowShortcut
        enabled: shortcutController.canTrigger(sequence)
        onActivated: shortcutController.copyContentOrListActivated()
    }

    Shortcut {
        sequence: shortcutController.effectiveShortcuts.edit_note
        context: Qt.WindowShortcut
        enabled: shortcutController.canTrigger(sequence)
            && !shortcutController.previewOpen
        onActivated: shortcutController.editNoteActivated()
    }

    Shortcut {
        sequence: shortcutController.effectiveShortcuts.toggle_favorite
        context: Qt.WindowShortcut
        enabled: shortcutController.canTrigger(sequence)
            && !shortcutController.previewOpen
        onActivated: shortcutController.toggleFavoriteActivated()
    }

    Shortcut {
        sequence: shortcutController.effectiveShortcuts.unpin_selected
        context: Qt.WindowShortcut
        enabled: shortcutController.canTrigger(sequence)
            && !shortcutController.previewOpen
            && shortcutController.currentTabIndex === 4
        onActivated: shortcutController.unpinSelectedActivated()
    }

    Shortcut {
        sequence: shortcutController.effectiveShortcuts.preview
        context: Qt.WindowShortcut
        enabled: shortcutController.canTrigger(sequence)
        onActivated: shortcutController.togglePreviewActivated()
    }
}
