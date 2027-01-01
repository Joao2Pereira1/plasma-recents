import QtQuick
import QtQuick.Controls as Controls

// Click-to-record keyboard shortcut button (pure QtQuick, no extra modules).
Controls.Button {
    id: captureButton

    property string sequence: ""
    property string placeholderSequence: ""
    property bool recording: false

    signal shortcutCaptured(string newSequence)

    checkable: true
    checked: recording
    icon.name: recording ? "media-record" : "configure-shortcuts"
    text: recording
        ? "Press shortcut… (Esc to cancel)"
        : (sequence.length > 0 ? sequence : placeholderSequence)

    function _keyNameFromEvent(key, textValue) {
        if (key === Qt.Key_Space) return "Space"
        if (key === Qt.Key_Delete) return "Delete"
        if (key === Qt.Key_Backspace) return "Backspace"
        if (key === Qt.Key_Tab || key === Qt.Key_Backtab) return "Tab"
        if (key === Qt.Key_Return) return "Return"
        if (key === Qt.Key_Enter) return "Enter"
        if (key === Qt.Key_Insert) return "Ins"
        if (key === Qt.Key_Home) return "Home"
        if (key === Qt.Key_End) return "End"
        if (key === Qt.Key_PageUp) return "PgUp"
        if (key === Qt.Key_PageDown) return "PgDown"
        if (key === Qt.Key_Left) return "Left"
        if (key === Qt.Key_Right) return "Right"
        if (key === Qt.Key_Up) return "Up"
        if (key === Qt.Key_Down) return "Down"
        if (key >= Qt.Key_F1 && key <= Qt.Key_F12) {
            return "F" + (key - Qt.Key_F1 + 1)
        }
        if (key >= Qt.Key_A && key <= Qt.Key_Z) {
            return String.fromCharCode(key)
        }
        if (key >= Qt.Key_0 && key <= Qt.Key_9) {
            return String.fromCharCode(key)
        }
        const cleaned = String(textValue || "").trim()
        if (cleaned.length === 1) {
            return cleaned.toUpperCase()
        }
        return ""
    }

    function _isModifierOnly(key) {
        return key === Qt.Key_Control
            || key === Qt.Key_Shift
            || key === Qt.Key_Alt
            || key === Qt.Key_Meta
            || key === Qt.Key_AltGr
            || key === Qt.Key_CapsLock
            || key === Qt.Key_NumLock
            || key === Qt.Key_ScrollLock
    }

    onClicked: {
        captureButton.recording = !captureButton.recording
        if (captureButton.recording) {
            captureButton.forceActiveFocus()
        }
    }

    onActiveFocusChanged: {
        if (!activeFocus && captureButton.recording) {
            captureButton.recording = false
        }
    }

    Keys.onPressed: function(event) {
        if (!captureButton.recording) return
        event.accepted = true

        if (event.key === Qt.Key_Escape) {
            captureButton.recording = false
            return
        }
        if (_isModifierOnly(event.key)) {
            return
        }

        const keyName = _keyNameFromEvent(event.key, event.text)
        if (!keyName) return

        const parts = []
        if (event.modifiers & Qt.ControlModifier) parts.push("Ctrl")
        if (event.modifiers & Qt.AltModifier) parts.push("Alt")
        if ((event.modifiers & Qt.ShiftModifier)
                || event.key === Qt.Key_Backtab) {
            parts.push("Shift")
        }
        if (event.modifiers & Qt.MetaModifier) parts.push("Meta")
        parts.push(keyName)

        captureButton.recording = false
        captureButton.shortcutCaptured(parts.join("+"))
    }
}
