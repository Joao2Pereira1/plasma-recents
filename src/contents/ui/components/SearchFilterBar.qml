import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

// Inline search bar with compact Type/Time filter menus and match counter.
RowLayout {
    id: searchBar

    property string searchQuery: ""
    property string activeTypeFilter: ""
    property string activeTimeFilter: ""
    property bool anyFilterActive: false
    property int filteredCount: 0
    property int totalCount: 0
    readonly property bool searchHasFocus: searchField.activeFocus

    signal searchQueryEdited(string text)
    signal typeFilterSelected(string value)
    signal timeFilterSelected(string value)
    signal escapePressed()
    signal moveSelectionRequested(int delta)
    signal openSelectedRequested(bool openFolder)

    function focusSearchField() {
        searchField.forceActiveFocus()
        searchField.selectAll()
    }

    spacing: Kirigami.Units.smallSpacing

    Kirigami.SearchField {
        id: searchField
        Layout.fillWidth: true
        placeholderText: "Search items… (Ctrl+F)"
        text: searchBar.searchQuery

        onTextChanged: {
            if (searchBar.searchQuery !== text) {
                searchBar.searchQueryEdited(text)
            }
        }

        Keys.onEscapePressed: function(event) {
            searchBar.escapePressed()
            event.accepted = true
        }
        Keys.onDownPressed: searchBar.moveSelectionRequested(1)
        Keys.onUpPressed: searchBar.moveSelectionRequested(-1)
        Keys.onReturnPressed: function(event) {
            searchBar.openSelectedRequested(
                Boolean(event.modifiers & Qt.ShiftModifier)
            )
        }
        Keys.onEnterPressed: function(event) {
            searchBar.openSelectedRequested(
                Boolean(event.modifiers & Qt.ShiftModifier)
            )
        }
    }

    Controls.ToolButton {
        id: typeFilterButton
        icon.name: "view-filter"
        checkable: true
        checked: searchBar.activeTypeFilter.length > 0
        onClicked: {
            checked = searchBar.activeTypeFilter.length > 0
            typeFilterMenu.popup(typeFilterButton, 0, typeFilterButton.height)
        }
        Accessible.name: searchBar.activeTypeFilter.length > 0
            ? "Filter by type (" + searchBar.activeTypeFilter + ")"
            : "Filter by file type"
        Controls.ToolTip.visible: hovered
        Controls.ToolTip.text: Accessible.name

        Controls.Menu {
            id: typeFilterMenu
            Repeater {
                model: [
                    { label: "All types", value: "" },
                    { label: "PDF", value: "pdf" },
                    { label: "Images", value: "image" },
                    { label: "Code", value: "code" },
                    { label: "Documents", value: "document" },
                    { label: "Videos", value: "video" },
                    { label: "Audio", value: "audio" },
                    { label: "Archives", value: "archive" }
                ]
                delegate: Controls.MenuItem {
                    required property var modelData
                    text: modelData.label
                    checkable: true
                    checked: searchBar.activeTypeFilter === modelData.value
                    onTriggered: searchBar.typeFilterSelected(modelData.value)
                }
            }
        }
    }

    Controls.ToolButton {
        id: timeFilterButton
        icon.name: "view-history"
        checkable: true
        checked: searchBar.activeTimeFilter.length > 0
        onClicked: {
            checked = searchBar.activeTimeFilter.length > 0
            timeFilterMenu.popup(timeFilterButton, 0, timeFilterButton.height)
        }
        Accessible.name: searchBar.activeTimeFilter.length > 0
            ? "Filter by time (" + searchBar.activeTimeFilter + ")"
            : "Filter by time"
        Controls.ToolTip.visible: hovered
        Controls.ToolTip.text: Accessible.name

        Controls.Menu {
            id: timeFilterMenu
            Repeater {
                model: [
                    { label: "Any time", value: "" },
                    { label: "Last 1 hour", value: "1h" },
                    { label: "Today", value: "today" },
                    { label: "Yesterday", value: "yesterday" },
                    { label: "Last 7 days", value: "7d" },
                    { label: "Last 30 days", value: "30d" }
                ]
                delegate: Controls.MenuItem {
                    required property var modelData
                    text: modelData.label
                    checkable: true
                    checked: searchBar.activeTimeFilter === modelData.value
                    onTriggered: searchBar.timeFilterSelected(modelData.value)
                }
            }
        }
    }

    PlasmaComponents.Label {
        visible: searchBar.anyFilterActive
        text: searchBar.filteredCount + " / " + searchBar.totalCount
        opacity: 0.75
        font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.85
        Layout.alignment: Qt.AlignVCenter
    }
}
