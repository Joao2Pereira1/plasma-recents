import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasmoid
import "components" as Components
import "js/dateUtils.js" as DateUtils
import "js/itemStateUtils.js" as ItemStateUtils
import "js/itemUtils.js" as ItemUtils
import "js/searchUtils.js" as SearchUtils
import "js/shortcutUtils.js" as ShortcutUtils

// Plasma Recents
// ----------------------------------------------------------------------------
// KDE Plasma 6 widget that surfaces recent VS Code items, system files,
// folders, frecency-ranked items, and an independent curated Pinned list.
PlasmoidItem {
    id: root

    Plasmoid.icon: Qt.resolvedUrl("../icons/icon.svg")
    Plasmoid.title: "Plasma Recents"
    preferredRepresentation: compactRepresentation
    hideOnWindowDeactivate: !root.pinned
        && !root.launchingApp
        && !root.selectionDialogOpen
        && !root.externalDragActive

    // UI state
    // ------------------------------------------------------------------
    property string statusText: "Ready"
    property bool statusHighlighted: false
    property string alertText: ""
    property int alertSeverity: Kirigami.MessageType.Warning
    readonly property string pinnedReorderBlockedMessage:
        "Clear the search field before reordering Pinned items."
    property bool isLoading: false

    property string userConfigPath: ""
    property int currentTabIndex: 0
    property int selectedIndex: 0
    property string searchQuery: ""
    property string activeTypeFilter: ""
    property string activeTimeFilter: ""
    readonly property bool anyFilterActive:
        root.searchQuery.length > 0
        || root.activeTypeFilter.length > 0
        || root.activeTimeFilter.length > 0
    property double lastRefreshTimestampMs: 0
    property double lastCollapsedTimestampMs: 0
    readonly property int reopenDebounceMs: 5000
    property double refreshClockMs: Date.now()
    property var crossTabMatches: []

    property bool pinned: false
    property bool launchingApp: false
    property bool selectionDialogOpen: false
    property bool externalDragActive: false
    property bool previewOpen: false
    property bool previewLoading: false
    property var previewPayload: null
    property string previewError: ""

    property var widgetConfig: ({
        max_items: 50,
        page_size: 16,
        show_missing_files: false,
        vscode_db_path: "",
        excluded_directories: [],
        excluded_extensions: [],
        hidden_items: [],
        show_vscode_tab: true,
        show_files_tab: true,
        show_directories_tab: true,
        show_most_used_tab: true,
        show_pinned_tab: true,
        terminal: "",
        terminal_editor: "",
        preview_shortcut: "Space",
        shortcuts: ({}),
        colored_badges: false,
        refresh_interval: 0
    })
    property int visibleLimit: 16
    property int totalFilteredCount: 0
    property int pinnedMutationVersion: 0

    readonly property int visibleTabCount: Math.max(
        1,
        (widgetConfig.show_vscode_tab !== false ? 1 : 0)
        + (widgetConfig.show_files_tab !== false ? 1 : 0)
        + (widgetConfig.show_directories_tab !== false ? 1 : 0)
        + (widgetConfig.show_most_used_tab !== false ? 1 : 0)
        + (widgetConfig.show_pinned_tab !== false ? 1 : 0)
    )

    // Data sources & models
    // ------------------------------------------------------------------
    property var vscodeItems: []
    property var filesItems: []
    property var foldersItems: []
    property var mostUsedItems: []
    property var pinnedItems: []

    ListModel { id: vscodeModel }
    ListModel { id: filesModel }
    ListModel { id: foldersModel }
    ListModel { id: mostUsedModel }
    ListModel { id: pinnedModel }

    readonly property var currentModel: currentTabIndex === 0 ? vscodeModel
                                       : currentTabIndex === 1 ? filesModel
                                       : currentTabIndex === 2 ? foldersModel
                                       : currentTabIndex === 3 ? mostUsedModel
                                       : pinnedModel

    readonly property var currentItems: currentTabIndex === 0 ? vscodeItems
                                       : currentTabIndex === 1 ? filesItems
                                       : currentTabIndex === 2 ? foldersItems
                                       : currentTabIndex === 3 ? mostUsedItems
                                       : pinnedItems

    // Helpers
    // ------------------------------------------------------------------
    function setStatus(message, highlight) {
        root.statusText = String(message || "")
        root.statusHighlighted = Boolean(highlight)
        if (root.statusHighlighted) {
            statusResetTimer.restart()
        } else {
            statusResetTimer.stop()
        }
    }

    function showAlert(message, severity) {
        root.alertSeverity = severity !== undefined
            ? severity
            : Kirigami.MessageType.Warning
        root.alertText = String(message || "")
    }

    function showError(message) {
        showAlert(message, Kirigami.MessageType.Error)
    }

    function notifyPinnedReorderBlocked() {
        setStatus(root.pinnedReorderBlockedMessage, true)
        showAlert(root.pinnedReorderBlockedMessage)
    }

    function clearReorderBlockedAlertIfActive() {
        if (root.alertText === root.pinnedReorderBlockedMessage) {
            root.alertText = ""
        }
    }

    function holdPopupDuringLaunch() {
        root.launchingApp = true
        launchKeepOpenTimer.restart()
    }

    function closeAfterLaunch() {
        launchKeepOpenTimer.stop()
        root.launchingApp = false
        if (!root.pinned) root.expanded = false
    }

    function resetPagination() {
        const pageSize = Number(root.widgetConfig.page_size)
        root.visibleLimit = pageSize > 0 ? pageSize : 16
    }

    function tabVisibilityArray() {
        return [
            root.widgetConfig.show_vscode_tab !== false,
            root.widgetConfig.show_files_tab !== false,
            root.widgetConfig.show_directories_tab !== false,
            root.widgetConfig.show_most_used_tab !== false,
            root.widgetConfig.show_pinned_tab !== false
        ]
    }

    function ensureVisibleTabSelected() {
        const tabs = tabVisibilityArray()
        if (tabs[root.currentTabIndex]) return
        for (let i = 0; i < tabs.length; ++i) {
            if (tabs[i]) {
                root.currentTabIndex = i
                return
            }
        }
    }

    function selectVisibleTabAt(visiblePosition) {
        const tabs = tabVisibilityArray()
        let seen = 0
        for (let i = 0; i < tabs.length; ++i) {
            if (!tabs[i]) continue
            if (seen === visiblePosition) {
                root.currentTabIndex = i
                return
            }
            seen += 1
        }
    }

    function cycleVisibleTab(delta) {
        const tabs = tabVisibilityArray()
        const visibleIndices = []
        for (let i = 0; i < tabs.length; ++i) {
            if (tabs[i]) visibleIndices.push(i)
        }
        if (visibleIndices.length <= 1) return
        const pos = visibleIndices.indexOf(root.currentTabIndex)
        const base = pos >= 0 ? pos : 0
        const nextPos = (base + delta + visibleIndices.length)
            % visibleIndices.length
        root.currentTabIndex = visibleIndices[nextPos]
    }

    function handleEscapeAction() {
        if (root.previewOpen) {
            root.closePreview()
            return
        }
        if (root.anyFilterActive) {
            root.searchQuery = ""
            root.activeTypeFilter = ""
            root.activeTimeFilter = ""
            root.clearReorderBlockedAlertIfActive()
            root.resetPagination()
            root.applyFilter()
            return
        }
        root.pinned = false
        root.launchingApp = false
        root.expanded = false
    }

    function moveSelection(delta) {
        const count = currentModel.count
        if (count <= 0) {
            root.selectedIndex = -1
            return
        }
        const base = root.selectedIndex < 0 ? 0 : root.selectedIndex
        root.selectedIndex = Math.max(0, Math.min(count - 1, base + delta))
    }

    function openSelectedItem(openFolderInstead) {
        if (root.selectedIndex < 0 || root.selectedIndex >= currentModel.count) {
            return
        }
        const entry = currentModel.get(root.selectedIndex)
        if (!entry) return
        if (openFolderInstead) {
            actions.openContainingFolder(entry.display_path)
        } else {
            actions.openItemPrimary(entry.display_path, entry.display_exists)
        }
    }

    function copySelectedItemPath() {
        if (root.selectedIndex < 0 || root.selectedIndex >= currentModel.count) {
            return
        }
        const entry = currentModel.get(root.selectedIndex)
        if (!entry) return
        actions.copyPath(entry.display_path, "Path copied to clipboard.")
    }

    function closePreview() {
        root.previewOpen = false
        root.previewLoading = false
        root.previewError = ""
    }

    function openPreview(targetPath, itemExists) {
        if (itemExists === false) {
            setStatus("Item no longer exists.", true)
            showAlert("Item no longer exists:\n" + targetPath)
            return
        }
        root.previewOpen = true
        root.previewLoading = true
        root.previewError = ""
        root.previewPayload = { name: targetPath.split("/").pop() || targetPath, path: targetPath }

        backend.callJson(
            "--preview " + backend.shQuote(targetPath),
            function(payload) {
                if (!root.previewOpen) return
                root.previewLoading = false
                root.previewPayload = payload
            },
            function(errMsg) {
                if (!root.previewOpen) return
                root.previewLoading = false
                root.previewError = errMsg
            },
            "Could not load preview."
        )
    }

    function togglePreviewForSelected() {
        if (root.previewOpen) {
            closePreview()
            return
        }
        if (root.selectedIndex < 0 || root.selectedIndex >= currentModel.count) {
            return
        }
        const entry = currentModel.get(root.selectedIndex)
        if (!entry) return
        openPreview(entry.display_path, entry.display_exists)
    }

    function openNoteEditorForSelected() {
        if (root.selectedIndex < 0 || root.selectedIndex >= currentModel.count) {
            return
        }
        const entry = currentModel.get(root.selectedIndex)
        if (!entry) return
        menus.openNoteDialogForItem(
            entry.display_path,
            entry.display_note,
            entry.display_due_date
        )
    }

    function copySelectedItemContentOrList() {
        if (root.selectedIndex < 0 || root.selectedIndex >= currentModel.count) {
            return
        }
        const entry = currentModel.get(root.selectedIndex)
        if (!entry) return
        if (ItemUtils.isFolderKind(entry.display_kind)) {
            actions.copyFolderFiles(entry.display_path, entry.display_exists)
        } else {
            actions.copyFileContent(entry.display_path, entry.display_exists)
        }
    }

    function toggleFavoriteForSelected() {
        if (root.selectedIndex < 0 || root.selectedIndex >= currentModel.count) {
            return
        }
        const entry = currentModel.get(root.selectedIndex)
        if (!entry) return
        actions.toggleFavorite(entry.display_path)
    }

    function unpinSelectedItem() {
        if (root.currentTabIndex !== 4) return
        if (root.selectedIndex < 0 || root.selectedIndex >= currentModel.count) {
            return
        }
        const entry = currentModel.get(root.selectedIndex)
        if (!entry) return
        actions.setPinned(entry.display_path, false)
    }

    function applyFilter() {
        const filtered = SearchUtils.searchItems(
            root.searchQuery,
            currentItems,
            root.activeTypeFilter,
            root.activeTimeFilter
        )
        root.totalFilteredCount = filtered.length
        const maxCount = Math.min(filtered.length, root.visibleLimit)

        const pinnedLookup = ({})
        for (let p = 0; p < root.pinnedItems.length; ++p) {
            pinnedLookup[root.pinnedItems[p].path] = true
        }

        currentModel.clear()
        for (let i = 0; i < maxCount; ++i) {
            const item = filtered[i]
            currentModel.append({
                display_name: item.name,
                display_original_name: item.original_name || item.name,
                display_alias: item.alias || "",
                display_path: item.path,
                display_kind: item.kind,
                display_exists: item.exists !== false,
                display_favorite: Boolean(item.favorite),
                display_pinned: Boolean(pinnedLookup[item.path]),
                display_url: item.url,
                display_time: DateUtils.formatRelativeTime(item.timestamp),
                display_is_git: Boolean(item.is_git),
                display_git_branch: String(item.git_branch || ""),
                display_note: String(item.note || ""),
                display_due_date: String(item.due_date || "")
            })
        }
        root.selectedIndex = currentModel.count > 0
            ? Math.min(Math.max(0, root.selectedIndex), currentModel.count - 1)
            : -1

        if (root.anyFilterActive) {
            root.crossTabMatches = SearchUtils.findMatchesInOtherTabs(
                root.searchQuery,
                [
                    {
                        tabIndex: 0,
                        label: "VS Code",
                        visible: root.widgetConfig.show_vscode_tab !== false,
                        items: root.vscodeItems
                    },
                    {
                        tabIndex: 1,
                        label: "Files",
                        visible: root.widgetConfig.show_files_tab !== false,
                        items: root.filesItems
                    },
                    {
                        tabIndex: 2,
                        label: "Folders",
                        visible: root.widgetConfig.show_directories_tab !== false,
                        items: root.foldersItems
                    },
                    {
                        tabIndex: 3,
                        label: "Most Used",
                        visible: root.widgetConfig.show_most_used_tab !== false,
                        items: root.mostUsedItems
                    },
                    {
                        tabIndex: 4,
                        label: "Pinned",
                        visible: root.widgetConfig.show_pinned_tab !== false,
                        items: root.pinnedItems
                    }
                ],
                root.currentTabIndex,
                root.activeTypeFilter,
                root.activeTimeFilter
            )
        } else {
            root.crossTabMatches = []
        }
    }

    // Backend operations
    // ------------------------------------------------------------------
    function refresh(forceRescan) {
        root.isLoading = true
        setStatus("Loading recent items…", false)
        const args = forceRescan === true ? "--force-refresh" : ""

        backend.callJson(
            args,
            function(payload) {
                root.isLoading = false
                if (payload.config) root.widgetConfig = payload.config
                if (payload.configPath) root.userConfigPath = String(payload.configPath)

                root.vscodeItems = ItemStateUtils.normalizeItemList(payload.vscode, "file")
                root.filesItems = ItemStateUtils.normalizeItemList(payload.recent_files, "file")
                root.foldersItems = ItemStateUtils.normalizeItemList(payload.recent_dirs, "folder")
                root.mostUsedItems = ItemStateUtils.normalizeItemList(payload.most_used, "file")
                root.pinnedItems = ItemStateUtils.normalizeItemList(payload.pinned, "file")
                root.pinnedMutationVersion += 1
                root.lastRefreshTimestampMs = Date.now()
                root.refreshClockMs = root.lastRefreshTimestampMs

                ensureVisibleTabSelected()
                resetPagination()
                applyFilter()

                if (payload.errors && payload.errors.length > 0) {
                    showAlert(payload.errors.join("\n"))
                    setStatus("Updated with warnings.", true)
                } else {
                    root.alertText = ""
                    setStatus("Ready", false)
                }
            },
            function(errMsg) {
                root.isLoading = false
                setStatus(errMsg, true)
                showAlert(errMsg)
            },
            "Could not refresh recent items."
        )
    }

    // Shared backend bridge, actions controller, menus, and timers
    // ------------------------------------------------------------------
    Components.BackendClient {
        id: backend
    }

    Components.ItemActionsController {
        id: actions
        backendClient: backend
        itemMenus: menus
        host: root

        onStatusMessage: function(message, highlight) {
            root.setStatus(message, highlight)
        }
        onAlertMessage: function(message) {
            root.showAlert(message)
        }
        onErrorMessage: function(message) {
            root.showError(message)
        }
        onClearAlertRequested: root.alertText = ""
        onLaunchStarted: root.holdPopupDuringLaunch()
        onLaunchFinished: root.closeAfterLaunch()
        onReorderBlockedRequested: root.notifyPinnedReorderBlocked()
    }

    Components.ItemMenus {
        id: menus
        currentTabIndex: root.currentTabIndex

        onOpenPrimaryRequested: function(path, exists) {
            actions.openItemPrimary(path, exists)
        }
        onPreviewRequested: function(path, exists) {
            root.openPreview(path, exists)
        }
        onOpenWithRequested: function(path, exists) {
            actions.showOpenWithMenu(path, null, exists)
        }
        onOpenAppRequested: function(path, command) {
            actions.openPath(path, command)
        }
        onOpenFolderRequested: function(path) {
            actions.openContainingFolder(path)
        }
        onOpenTerminalRequested: function(path, exists) {
            actions.openInTerminal(path, exists)
        }
        onEditInTerminalRequested: function(path, exists) {
            actions.editInTerminal(path, exists)
        }
        onToggleFavoriteRequested: function(path) {
            actions.toggleFavorite(path)
        }
        onTogglePinnedRequested: function(path, shouldPin) {
            actions.setPinned(path, shouldPin)
        }
        onRenameAliasRequested: function(path, alias) {
            actions.setItemAlias(path, alias)
        }
        onUpdateItemNoteRequested: function(path, note, dueDate) {
            actions.updateItemNote(path, note, dueDate)
        }
        onHideItemRequested: function(path) {
            actions.hideItem(path)
        }
        onCopyPathRequested: function(path) {
            actions.copyPath(path, "Path copied to clipboard.")
        }
        onCopyNameRequested: function(name) {
            actions.copyPath(name, "Name copied to clipboard.")
        }
        onCopyContentRequested: function(path, exists) {
            actions.copyFileContent(path, exists)
        }
        onCopyFolderFilesRequested: function(path, exists) {
            actions.copyFolderFiles(path, exists)
        }
        onAddAppSelected: function(executableUrl) {
            actions.addOpenWithApp(backend.localPathFromUrl(executableUrl))
        }
        onReloadAppsRequested: function(targetPath) {
            actions.loadOpenWithApps(targetPath, null)
        }
        onEditAppsRequested: function(configPath) {
            actions.openPath(configPath, "default")
        }
        onAddPinnedFileSelected: function(fileUrl) {
            actions.setPinned(backend.localPathFromUrl(fileUrl), true)
        }
        onAddPinnedFolderSelected: function(folderUrl) {
            actions.setPinned(backend.localPathFromUrl(folderUrl), true)
        }
        onSelectionDialogStateChanged: function(isOpen) {
            root.selectionDialogOpen = isOpen
        }
    }

    Timer {
        id: launchKeepOpenTimer
        interval: 800
        repeat: false
        onTriggered: root.launchingApp = false
    }

    Timer {
        id: statusResetTimer
        interval: 3500
        repeat: false
        onTriggered: root.statusHighlighted = false
    }

    Timer {
        id: autoRefreshTimer
        interval: Math.max(5000, Number(root.widgetConfig.refresh_interval) * 1000)
        repeat: true
        running: Number(root.widgetConfig.refresh_interval) > 0
        onTriggered: root.refresh(false)
    }

    Timer {
        interval: 60000
        repeat: true
        running: root.lastRefreshTimestampMs > 0
        onTriggered: root.refreshClockMs = Date.now()
    }

    onExpandedChanged: {
        if (root.expanded) {
            const elapsed = Date.now() - root.lastCollapsedTimestampMs
            const canReuseMemory = root.lastRefreshTimestampMs > 0
                && root.lastCollapsedTimestampMs > 0
                && elapsed >= 0
                && elapsed < root.reopenDebounceMs
            if (canReuseMemory) {
                root.refreshClockMs = Date.now()
            } else {
                root.refresh(false)
            }
        } else {
            root.lastCollapsedTimestampMs = Date.now()
            root.externalDragActive = false
            root.closePreview()
        }
    }

    Component.onCompleted: {
        Qt.callLater(function() { root.refresh(false) })
    }

    // Compact representation (panel icon)
    // ------------------------------------------------------------------
    compactRepresentation: Item {
        id: compact

        Layout.minimumWidth: Kirigami.Units.iconSizes.medium
        Layout.minimumHeight: Kirigami.Units.iconSizes.medium
        Layout.preferredWidth: Kirigami.Units.iconSizes.medium
        Layout.preferredHeight: Kirigami.Units.iconSizes.medium

        Components.PlasmoidIcon {
            anchors.fill: parent
            customIcon: root.Plasmoid.icon
            activeIcon: compactMouse.containsMouse
        }

        MouseArea {
            id: compactMouse
            anchors.fill: parent
            hoverEnabled: true
            onClicked: root.expanded = !root.expanded
        }
    }

    // Full representation (popup / desktop widget)
    // ------------------------------------------------------------------
    fullRepresentation: FocusScope {
        id: fullRoot
        focus: true

        Layout.minimumWidth: Kirigami.Units.gridUnit * 16
        Layout.minimumHeight: Kirigami.Units.gridUnit * 16
        Layout.preferredWidth: Kirigami.Units.gridUnit * 32
        Layout.preferredHeight: Kirigami.Units.gridUnit * 34

        readonly property bool isNarrow: width < Kirigami.Units.gridUnit * 25
        readonly property bool isCompactActions: width < Kirigami.Units.gridUnit * 22

        function focusSearchField() {
            searchFilterBar.focusSearchField()
        }

        onVisibleChanged: {
            if (visible) {
                Qt.callLater(function() { searchFilterBar.focusSearchField() })
            }
        }

        Component.onCompleted: {
            menus.popupHost = fullRoot
            if (visible) {
                Qt.callLater(function() { searchFilterBar.focusSearchField() })
            }
        }

        Connections {
            target: root
            function onExpandedChanged() {
                if (root.expanded) {
                    Qt.callLater(function() { searchFilterBar.focusSearchField() })
                }
            }
        }

        function emptyTitle() {
            if (root.anyFilterActive) return "No matching items"
            if (root.currentTabIndex === 0) return "No VS Code items found"
            if (root.currentTabIndex === 1) return "No recent files"
            if (root.currentTabIndex === 2) return "No recent folders"
            if (root.currentTabIndex === 3) return "No frequently used items yet"
            return "No pinned items yet"
        }

        function emptyExplanation() {
            if (root.anyFilterActive) {
                return "Try a different query or clear the current filter."
            }
            if (root.currentTabIndex === 0) {
                return "Open a workspace or configure a custom state.vscdb path in settings."
            }
            if (root.currentTabIndex === 4) {
                return "Use Add or drop local files and folders here to keep them handy."
            }
            return "Files and folders you open will appear here automatically."
        }

        Components.ShortcutController {
            active: fullRoot.visible
            previewOpen: root.previewOpen
            dialogOpen: root.selectionDialogOpen
            searchHasFocus: searchFilterBar.searchHasFocus
            currentTabIndex: root.currentTabIndex
            previewShortcut: String(root.widgetConfig.preview_shortcut || "Space")
            shortcuts: root.widgetConfig.shortcuts || ({})

            onEscapeActivated: root.handleEscapeAction()
            onRefreshActivated: {
                root.refresh(true)
                actions.loadOpenWithApps(null, null)
            }
            onFocusSearchActivated: fullRoot.focusSearchField()
            onSelectTabActivated: function(visiblePosition) {
                root.selectVisibleTabAt(visiblePosition)
            }
            onNextTabActivated: root.cycleVisibleTab(1)
            onPrevTabActivated: root.cycleVisibleTab(-1)
            onCopyPathActivated: root.copySelectedItemPath()
            onCopyContentOrListActivated: root.copySelectedItemContentOrList()
            onEditNoteActivated: root.openNoteEditorForSelected()
            onToggleFavoriteActivated: root.toggleFavoriteForSelected()
            onUnpinSelectedActivated: root.unpinSelectedItem()
            onTogglePreviewActivated: root.togglePreviewForSelected()
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.smallSpacing * 2
            spacing: Kirigami.Units.smallSpacing

            // Header
            RowLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                PlasmaComponents.Label {
                    text: "Plasma Recents"
                    font.bold: true
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.15
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }

                Controls.BusyIndicator {
                    visible: root.isLoading
                    running: visible
                    implicitWidth: Kirigami.Units.iconSizes.smallMedium
                    implicitHeight: Kirigami.Units.iconSizes.smallMedium
                }

                Controls.Button {
                    id: addPinnedButton
                    visible: root.currentTabIndex === 4
                    text: "Add"
                    icon.name: "list-add"
                    onClicked: menus.popupAddPinned(addPinnedButton)
                    Accessible.name: "Add a file or folder to Pinned"
                }

                Controls.ToolButton {
                    id: keepOpenButton
                    icon.name: "window-pin"
                    checkable: true
                    checked: root.pinned
                    onToggled: root.pinned = checked
                    Accessible.name: checked
                        ? "Allow popup to auto-close"
                        : "Keep popup open"
                    Controls.ToolTip.visible: hovered
                    Controls.ToolTip.text: Accessible.name
                }

                Controls.ToolButton {
                    icon.name: "view-refresh"
                    Accessible.name: "Refresh (F5)"
                    Controls.ToolTip.visible: hovered
                    Controls.ToolTip.text: "Refresh (F5)"
                    onClicked: {
                        root.refresh(true)
                        actions.loadOpenWithApps(null, null)
                    }
                }
            }

            // Search bar & inline Type/Time filter menus
            Components.SearchFilterBar {
                id: searchFilterBar
                Layout.fillWidth: true
                searchQuery: root.searchQuery
                activeTypeFilter: root.activeTypeFilter
                activeTimeFilter: root.activeTimeFilter
                anyFilterActive: root.anyFilterActive
                filteredCount: root.totalFilteredCount
                totalCount: root.currentItems.length

                onSearchQueryEdited: function(text) {
                    root.searchQuery = text
                    if (root.searchQuery.length === 0) {
                        root.clearReorderBlockedAlertIfActive()
                    }
                    root.resetPagination()
                    root.applyFilter()
                }
                onTypeFilterSelected: function(value) {
                    root.activeTypeFilter = value
                    if (!root.anyFilterActive) {
                        root.clearReorderBlockedAlertIfActive()
                    }
                    root.resetPagination()
                    root.applyFilter()
                }
                onTimeFilterSelected: function(value) {
                    root.activeTimeFilter = value
                    if (!root.anyFilterActive) {
                        root.clearReorderBlockedAlertIfActive()
                    }
                    root.resetPagination()
                    root.applyFilter()
                }
                onEscapePressed: root.handleEscapeAction()
                onMoveSelectionRequested: function(delta) {
                    root.moveSelection(delta)
                    if (root.selectedIndex >= 0) {
                        listView.positionViewAtIndex(
                            root.selectedIndex,
                            ListView.Contain
                        )
                    }
                }
                onOpenSelectedRequested: function(openFolder) {
                    root.openSelectedItem(openFolder)
                }
            }

            // Tabs
            PlasmaComponents.TabBar {
                id: tabBar
                Layout.fillWidth: true
                clip: true

                Component.onCompleted: currentIndex = root.currentTabIndex

                Connections {
                    target: root
                    function onCurrentTabIndexChanged() {
                        if (tabBar.currentIndex !== root.currentTabIndex) {
                            tabBar.currentIndex = root.currentTabIndex
                        }
                    }
                }

                onCurrentIndexChanged: {
                    if (root.currentTabIndex !== currentIndex) {
                        root.currentTabIndex = currentIndex
                    }
                    root.resetPagination()
                    root.applyFilter()
                }

                PlasmaComponents.TabButton {
                    text: "VS Code"
                    visible: root.widgetConfig.show_vscode_tab !== false
                    width: visible ? Math.max(implicitWidth, tabBar.width / root.visibleTabCount) : 0
                }
                PlasmaComponents.TabButton {
                    text: "Files"
                    visible: root.widgetConfig.show_files_tab !== false
                    width: visible ? Math.max(implicitWidth, tabBar.width / root.visibleTabCount) : 0
                }
                PlasmaComponents.TabButton {
                    text: "Folders"
                    visible: root.widgetConfig.show_directories_tab !== false
                    width: visible ? Math.max(implicitWidth, tabBar.width / root.visibleTabCount) : 0
                }
                PlasmaComponents.TabButton {
                    text: "Most Used"
                    visible: root.widgetConfig.show_most_used_tab !== false
                    width: visible ? Math.max(implicitWidth, tabBar.width / root.visibleTabCount) : 0
                }
                PlasmaComponents.TabButton {
                    text: "Pinned"
                    visible: root.widgetConfig.show_pinned_tab !== false
                    width: visible ? Math.max(implicitWidth, tabBar.width / root.visibleTabCount) : 0
                }
            }

            // Alert banner
            Kirigami.InlineMessage {
                id: alertBanner
                Layout.fillWidth: true
                type: root.alertSeverity
                visible: root.alertText.length > 0
                text: root.alertText
                showCloseButton: true
                onVisibleChanged: {
                    if (!visible && root.alertText.length > 0) {
                        root.alertText = ""
                    }
                }
            }

            // Item list + empty placeholder
            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                Controls.ScrollView {
                    anchors.fill: parent
                    clip: true
                    Controls.ScrollBar.horizontal.policy: Controls.ScrollBar.AlwaysOff

                    ListView {
                        id: listView
                        focus: true
                        model: root.currentModel
                        spacing: Kirigami.Units.smallSpacing
                        boundsBehavior: Flickable.StopAtBounds

                        Keys.onDownPressed: {
                            root.moveSelection(1)
                            if (root.selectedIndex >= 0) {
                                positionViewAtIndex(root.selectedIndex, ListView.Contain)
                            }
                        }
                        Keys.onUpPressed: {
                            root.moveSelection(-1)
                            if (root.selectedIndex >= 0) {
                                positionViewAtIndex(root.selectedIndex, ListView.Contain)
                            }
                        }
                        Keys.onReturnPressed: function(event) {
                            root.openSelectedItem(Boolean(event.modifiers & Qt.ShiftModifier))
                        }
                        Keys.onEnterPressed: function(event) {
                            root.openSelectedItem(Boolean(event.modifiers & Qt.ShiftModifier))
                        }
                        Keys.onSpacePressed: function(event) {
                            const effective = ShortcutUtils.resolveShortcuts(
                                root.widgetConfig
                            )
                            const seq = ShortcutUtils.normalizeShortcut(
                                effective.preview
                            )
                            if (seq === "space") {
                                root.togglePreviewForSelected()
                                event.accepted = true
                            }
                        }

                        footer: Item {
                            width: listView.width
                            height: showMoreButton.visible
                                ? showMoreButton.implicitHeight + Kirigami.Units.smallSpacing
                                : 0

                            Controls.Button {
                                id: showMoreButton
                                anchors.horizontalCenter: parent.horizontalCenter
                                visible: root.totalFilteredCount > root.visibleLimit
                                text: "Show more ("
                                    + (root.totalFilteredCount - root.visibleLimit)
                                    + " remaining)"
                                onClicked: {
                                    const step = Number(root.widgetConfig.page_size) || 16
                                    root.visibleLimit += step
                                    root.applyFilter()
                                }
                            }
                        }

                        delegate: Components.RecentItemDelegate {
                            id: delegateItem
                            width: listView.width

                            itemName: model.display_name
                            itemPath: model.display_path
                            itemKind: model.display_kind
                            itemExists: model.display_exists
                            itemFavorite: model.display_favorite
                            itemPinned: model.display_pinned
                            itemUrl: model.display_url
                            itemTime: model.display_time
                            itemIsGit: model.display_is_git
                            itemGitBranch: model.display_git_branch
                            itemNote: model.display_note
                            itemDueDate: model.display_due_date
                            itemIndex: index
                            pinnedCount: root.pinnedItems.length
                            currentTabIndex: root.currentTabIndex
                            searchActive: root.anyFilterActive
                            isNarrow: fullRoot.isNarrow
                            isCompactActions: fullRoot.isCompactActions
                            isSelected: index === root.selectedIndex
                            isDropTarget: pinnedDropArea.dropTargetPath === model.display_path
                            dropAfterTarget: pinnedDropArea.dropAfterTarget
                            coloredBadges: Boolean(root.widgetConfig.colored_badges)
                            backendClient: backend

                            onSelected: {
                                root.selectedIndex = index
                                listView.forceActiveFocus()
                            }
                            onOpenPrimary: actions.openItemPrimary(
                                model.display_path,
                                model.display_exists
                            )
                            onOpenWith: function(anchor) {
                                actions.showOpenWithMenu(
                                    model.display_path,
                                    anchor,
                                    model.display_exists
                                )
                            }
                            onOpenTerminal: actions.openInTerminal(
                                model.display_path,
                                model.display_exists
                            )
                            onCopyPath: actions.copyPath(
                                model.display_path,
                                "Path copied to clipboard."
                            )
                            onToggleFavorite: actions.toggleFavorite(model.display_path)
                            onEditNote: menus.openNoteDialogForItem(
                                model.display_path,
                                model.display_note,
                                model.display_due_date
                            )
                            onClearNote: actions.updateItemNote(
                                model.display_path,
                                "",
                                ""
                            )
                            onShiftPinned: function(offset) {
                                actions.shiftPinnedItem(model.display_path, offset)
                            }
                            onPinnedReorderBlocked: root.notifyPinnedReorderBlocked()
                            onOpenContextMenu: function(xPos, yPos) {
                                menus.contextItemPath = model.display_path
                                menus.contextItemName = model.display_original_name
                                menus.contextItemAlias = model.display_alias
                                menus.contextItemNote = model.display_note
                                menus.contextItemDueDate = model.display_due_date
                                menus.contextItemKind = model.display_kind
                                menus.contextItemExists = model.display_exists
                                menus.contextItemFavorite = model.display_favorite
                                menus.contextItemPinned = model.display_pinned
                                menus.popupContext(delegateItem, xPos, yPos)
                            }
                            onExternalDragChanged: function(active) {
                                root.externalDragActive = active
                            }
                            onStatusMessage: function(message) {
                                root.setStatus(message, true)
                            }
                            onAlertMessage: function(message) {
                                root.showAlert(message)
                            }
                            onErrorMessage: function(message) {
                                root.showError(message)
                            }
                        }
                    }
                }

                Kirigami.PlaceholderMessage {
                    anchors.centerIn: parent
                    width: parent.width - Kirigami.Units.largeSpacing * 4
                    visible: !root.isLoading && root.totalFilteredCount === 0
                    icon.name: root.anyFilterActive
                        ? "edit-find"
                        : (root.currentTabIndex === 4 ? "pin" : "folder-recent")
                    text: fullRoot.emptyTitle()
                    explanation: fullRoot.emptyExplanation()
                    helpfulAction: root.anyFilterActive ? clearSearchAction : null
                }

                Kirigami.Action {
                    id: clearSearchAction
                    text: "Clear filters"
                    icon.name: "edit-clear"
                    onTriggered: {
                        root.searchQuery = ""
                        root.activeTypeFilter = ""
                        root.activeTimeFilter = ""
                        root.clearReorderBlockedAlertIfActive()
                        root.resetPagination()
                        root.applyFilter()
                    }
                }
            }

            // Cross-tab search matches bar (RF-118)
            Components.CrossTabMatchesBar {
                Layout.fillWidth: true
                matches: root.crossTabMatches
                emphasized: root.totalFilteredCount === 0
                onTabSelected: function(tabIndex) {
                    root.currentTabIndex = tabIndex
                }
            }

            // Subtle footer bar (feedback + item count + last refresh)
            RowLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                PlasmaComponents.Label {
                    Layout.fillWidth: true
                    text: root.statusText
                    color: root.statusHighlighted
                        ? Kirigami.Theme.highlightColor
                        : Kirigami.Theme.textColor
                    font.bold: root.statusHighlighted
                    opacity: root.statusHighlighted ? 1.0 : 0.78
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.92
                    elide: Text.ElideMiddle
                    maximumLineCount: 1
                }

                PlasmaComponents.Label {
                    visible: root.lastRefreshTimestampMs > 0
                    text: DateUtils.lastRefreshLabel(
                        root.lastRefreshTimestampMs,
                        root.refreshClockMs
                    ) + " - " + root.totalFilteredCount
                    opacity: 0.72
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.90
                    elide: Text.ElideRight
                    maximumLineCount: 1
                }
            }
        }

        // DropArea for adding local items and reordering on the Pinned tab
        Components.PinnedDropArea {
            id: pinnedDropArea
            anchors.fill: parent
            enabled: root.currentTabIndex === 4
            z: 1
            targetListView: listView
            searchActive: root.anyFilterActive

            onMovePinnedRequested: function(sourcePath, targetPath, placeAfter) {
                actions.movePinnedItem(sourcePath, targetPath, placeAfter)
            }
            onReorderBlocked: root.notifyPinnedReorderBlocked()
            onDroppedUrlsReceived: function(urls) {
                actions.acceptDroppedUrls(urls)
            }
        }

        // Quick preview overlay (Space / configured shortcut / context menu)
        Components.PreviewOverlay {
            id: previewOverlay
            anchors.fill: parent
            z: 20
            visible: root.previewOpen
            loading: root.previewLoading
            previewData: root.previewPayload
            errorText: root.previewError

            onCloseRequested: root.closePreview()
            onOpenRequested: function(path) {
                root.closePreview()
                actions.openItemPrimary(path, true)
            }
        }
    }
}
