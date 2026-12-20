import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

// Lightweight modal overlay for quick item previews (text, Markdown, image, dir, PDF).
Item {
    id: overlay

    property bool loading: false
    property var previewData: null
    property string errorText: ""

    signal closeRequested()
    signal openRequested(string path)

    function formatBytes(numBytes) {
        const value = Number(numBytes || 0)
        if (value <= 0) return ""
        if (value < 1024) return value + " B"
        if (value < 1024 * 1024) return (value / 1024).toFixed(1) + " KB"
        return (value / (1024 * 1024)).toFixed(1) + " MB"
    }

    readonly property string previewKind:
        previewData && previewData.kind ? String(previewData.kind) : ""
    readonly property string previewTitle:
        previewData && previewData.name ? String(previewData.name) : "Preview"
    readonly property string previewPath:
        previewData && previewData.path ? String(previewData.path) : ""

    // Dimmed backdrop; clicking outside the card closes preview.
    Rectangle {
        anchors.fill: parent
        color: Qt.rgba(0, 0, 0, 0.45)

        MouseArea {
            anchors.fill: parent
            onClicked: overlay.closeRequested()
        }
    }

    Rectangle {
        id: card
        anchors.fill: parent
        anchors.margins: Kirigami.Units.largeSpacing * 1.5
        radius: Kirigami.Units.smallSpacing * 2
        color: Kirigami.Theme.backgroundColor
        border.color: Kirigami.Theme.highlightColor
        border.width: 1

        // Swallow clicks inside the card so they don't hit the backdrop.
        MouseArea {
            anchors.fill: parent
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.smallSpacing

            // Header
            RowLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                PlasmaComponents.Label {
                    text: overlay.previewTitle
                    font.bold: true
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }

                PlasmaComponents.Label {
                    visible: !overlay.loading && overlay.previewData !== null
                    text: overlay.previewKind === "folder"
                        ? (overlay.previewData.total_entries + " items")
                        : overlay.formatBytes(overlay.previewData.size_bytes)
                    opacity: 0.7
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.85
                }

                Controls.ToolButton {
                    visible: overlay.previewPath.length > 0
                    icon.name: "document-open"
                    Accessible.name: "Open item"
                    Controls.ToolTip.visible: hovered
                    Controls.ToolTip.text: "Open item"
                    onClicked: overlay.openRequested(overlay.previewPath)
                }

                Controls.ToolButton {
                    icon.name: "dialog-close"
                    Accessible.name: "Close preview"
                    Controls.ToolTip.visible: hovered
                    Controls.ToolTip.text: "Close (Esc)"
                    onClicked: overlay.closeRequested()
                }
            }

            Kirigami.Separator {
                Layout.fillWidth: true
            }

            // Body
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                Controls.BusyIndicator {
                    anchors.centerIn: parent
                    visible: overlay.loading
                    running: visible
                }

                Kirigami.PlaceholderMessage {
                    anchors.centerIn: parent
                    width: parent.width - Kirigami.Units.largeSpacing * 2
                    visible: !overlay.loading && overlay.errorText.length > 0
                    icon.name: "dialog-error"
                    text: "Preview unavailable"
                    explanation: overlay.errorText
                }

                Kirigami.PlaceholderMessage {
                    anchors.centerIn: parent
                    width: parent.width - Kirigami.Units.largeSpacing * 2
                    visible: !overlay.loading
                        && overlay.errorText.length === 0
                        && overlay.previewKind === "unsupported"
                    icon.name: "document-preview"
                    text: "Preview not supported"
                    explanation: overlay.previewData && overlay.previewData.message
                        ? String(overlay.previewData.message)
                        : ""
                }

                Image {
                    anchors.fill: parent
                    visible: !overlay.loading
                        && overlay.errorText.length === 0
                        && (overlay.previewKind === "image"
                            || overlay.previewKind === "pdf_image")
                    source: visible && overlay.previewData && overlay.previewData.url
                        ? String(overlay.previewData.url)
                        : ""
                    fillMode: Image.PreserveAspectFit
                    asynchronous: true
                    cache: false
                }

                Controls.ScrollView {
                    anchors.fill: parent
                    clip: true
                    visible: !overlay.loading
                        && overlay.errorText.length === 0
                        && overlay.previewKind === "markdown"
                    Controls.ScrollBar.horizontal.policy: Controls.ScrollBar.AlwaysOff

                    PlasmaComponents.Label {
                        width: parent.width
                        text: overlay.previewData && overlay.previewData.content
                            ? String(overlay.previewData.content)
                            : ""
                        textFormat: Text.MarkdownText
                        wrapMode: Text.Wrap
                    }
                }

                Controls.ScrollView {
                    anchors.fill: parent
                    clip: true
                    visible: !overlay.loading
                        && overlay.errorText.length === 0
                        && overlay.previewKind === "text"

                    Controls.TextArea {
                        readOnly: true
                        selectByMouse: true
                        wrapMode: Text.Wrap
                        font.family: "monospace"
                        font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.9
                        background: null
                        text: overlay.previewData && overlay.previewData.content
                            ? String(overlay.previewData.content)
                            : ""
                    }
                }

                Controls.ScrollView {
                    anchors.fill: parent
                    clip: true
                    visible: !overlay.loading
                        && overlay.errorText.length === 0
                        && overlay.previewKind === "folder"
                    Controls.ScrollBar.horizontal.policy: Controls.ScrollBar.AlwaysOff

                    ListView {
                        model: overlay.previewData && Array.isArray(overlay.previewData.entries)
                            ? overlay.previewData.entries
                            : []
                        spacing: 4

                        delegate: RowLayout {
                            required property var modelData
                            width: ListView.view ? ListView.view.width : 200
                            spacing: Kirigami.Units.smallSpacing

                            Kirigami.Icon {
                                source: modelData.is_dir ? "folder" : "text-x-generic"
                                implicitWidth: Kirigami.Units.iconSizes.small
                                implicitHeight: Kirigami.Units.iconSizes.small
                            }

                            PlasmaComponents.Label {
                                text: String(modelData.name || "")
                                elide: Text.ElideRight
                                Layout.fillWidth: true
                            }
                        }
                    }
                }
            }

            PlasmaComponents.Label {
                visible: !overlay.loading
                    && overlay.previewData !== null
                    && Boolean(overlay.previewData.truncated)
                text: overlay.previewKind === "folder"
                    ? "Showing first 50 entries."
                    : "Preview truncated at 32 KB."
                opacity: 0.7
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.85
                Layout.fillWidth: true
            }
        }
    }
}
