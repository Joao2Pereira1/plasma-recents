import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import QtQuick.Dialogs as Dialogs
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.plasma.plasmoid
import "components" as Components

// Recents Tracker
// ----------------------------------------------------------------------------
// KDE Plasma 6 widget that shows recently used items grouped into tabs:
//   1. VS Code workspaces/files
//   2. Recently opened files
//   3. Recently opened folders
//   4. Most Used (frecency-ranked)
//
// The Python helper collects data, validates paths, and launches apps.
// This file handles the UI, user actions, filtering, and context menus.
PlasmoidItem {
    id: root

    Plasmoid.icon: Qt.resolvedUrl("../icons/icon.svg")
    Plasmoid.title: "Recents Tracker"
    preferredRepresentation: compactRepresentation
    hideOnWindowDeactivate: !root.pinned
        && !root.launchingApp
        && !root.selectionDialogOpen
        && !root.externalDragActive

    // UI state
    // ------------------------------------------------------------------

    property string statusText: "Press Refresh to load recent items."
    property string alertText: ""
    property var openWithApps: []
    property string selectedOpenWithPath: ""
    property string appsConfigPath: ""
    property string userConfigPath: ""
    property int currentTabIndex: 0
    property string searchQuery: ""
    property double lastRefreshTimestampMs: 0
    property double refreshClockMs: Date.now()

    property bool pinned: false
    property bool launchingApp: false
    property bool selectionDialogOpen: false
    property bool externalDragActive: false
    property string pinnedDropTargetPath: ""
    property bool pinnedDropAfterTarget: false

    property var widgetConfig: ({
        max_items: 50,
        page_size: 16,
        show_missing_files: false,
        vscode_db_path: "",
        excluded_directories: [],
        show_vscode_tab: true,
        show_files_tab: true,
        show_directories_tab: true,
        show_most_used_tab: true,
        show_pinned_tab: true,
        terminal: "",
        refresh_interval: 0
    })
    property int visibleLimit: 16
    property int totalFilteredCount: 0

    readonly property int visibleTabCount: Math.max(
        1,
        (widgetConfig.show_vscode_tab !== false ? 1 : 0)
        + (widgetConfig.show_files_tab !== false ? 1 : 0)
        + (widgetConfig.show_directories_tab !== false ? 1 : 0)
        + (widgetConfig.show_most_used_tab !== false ? 1 : 0)
        + (widgetConfig.show_pinned_tab !== false ? 1 : 0)
    )

    // Context menu target metadata
    property string contextItemPath: ""
    property string contextItemName: ""
    property string contextItemKind: "file"
    property bool contextItemExists: true
    property bool contextItemFavorite: false
    property bool contextItemPinned: false

    // Recent items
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

    // Paths and helpers
    // ------------------------------------------------------------------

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

    function transparentColor(baseColor, alpha) {
        return Qt.rgba(baseColor.r, baseColor.g, baseColor.b, alpha)
    }

    function showAlert(message) {
        root.alertText = String(message || "")
    }

    function holdPopupDuringLaunch() {
        root.launchingApp = true
        launchKeepOpenTimer.restart()
    }

    function resetPagination() {
        const pageSize = Number(root.widgetConfig.page_size)
        root.visibleLimit = pageSize > 0 ? pageSize : 16
    }

    function ensureVisibleTabSelected() {
        const tabs = [
            root.widgetConfig.show_vscode_tab !== false,
            root.widgetConfig.show_files_tab !== false,
            root.widgetConfig.show_directories_tab !== false,
            root.widgetConfig.show_most_used_tab !== false,
            root.widgetConfig.show_pinned_tab !== false
        ]
        if (tabs[root.currentTabIndex]) {
            return
        }
        for (let i = 0; i < tabs.length; ++i) {
            if (tabs[i]) {
                root.currentTabIndex = i
                return
            }
        }
    }

    function formatRelativeTime(timestampSec) {
        const ts = Number(timestampSec)
        if (!ts || ts <= 0) return ""

        const nowSec = Math.floor(Date.now() / 1000)
        const diff = Math.max(0, nowSec - ts)

        if (diff < 60) return "just now"
        if (diff < 3600) {
            const mins = Math.floor(diff / 60)
            return mins + (mins === 1 ? " min ago" : " mins ago")
        }
        if (diff < 86400) {
            const hours = Math.floor(diff / 3600)
            return hours + (hours === 1 ? " h ago" : " h ago")
        }
        const days = Math.floor(diff / 86400)
        if (days === 1) return "yesterday"
        if (days < 30) return days + " days ago"
        return new Date(ts * 1000).toLocaleDateString()
    }

    function lastRefreshLabel() {
        if (root.lastRefreshTimestampMs <= 0) return ""
        const seconds = Math.max(
            0,
            Math.floor((root.refreshClockMs - root.lastRefreshTimestampMs) / 1000)
        )
        if (seconds < 60) return "Updated just now"
        if (seconds < 3600) {
            const minutes = Math.floor(seconds / 60)
            return "Updated " + minutes + (minutes === 1 ? " min ago" : " mins ago")
        }
        if (seconds < 86400) {
            const hours = Math.floor(seconds / 3600)
            return "Updated " + hours + (hours === 1 ? " hour ago" : " hours ago")
        }
        const days = Math.floor(seconds / 86400)
        return "Updated " + days + (days === 1 ? " day ago" : " days ago")
    }

    // Item type helpers
    // ------------------------------------------------------------------

    function normalizedKind(kind) {
        return String(kind || "").toLowerCase().trim()
    }

    function kindLabel(kind) {
        const value = normalizedKind(kind)
        if (value === "workspace") return "Workspace"
        if (value === "folder" || value === "project" || value === "pasta" || value === "projeto") return "Folder"
        if (value === "file" || value === "ficheiro") return "File"
        return kind || "Item"
    }

    function kindColor(kind) {
        const value = normalizedKind(kind)
        if (value === "workspace") return Kirigami.Theme.negativeTextColor
        if (value === "folder" || value === "project" || value === "pasta" || value === "projeto") return Kirigami.Theme.neutralTextColor
        if (value === "file" || value === "ficheiro") return Kirigami.Theme.positiveTextColor
        return Kirigami.Theme.highlightColor
    }

    // Python helper communication
    // ------------------------------------------------------------------

    function runHelper(args, callback) {
        executable.exec("python3 " + shQuote(helperPath) + " " + args, callback)
    }

    function parseJsonResponse(stdout) {
        const clean = String(stdout || "").trim()
        if (!clean) return null
        return JSON.parse(clean)
    }

    // Core actions
    // ------------------------------------------------------------------

    function normalizeItemList(rawList, defaultKind) {
        let out = []
        if (!rawList) return out
        for (let i = 0; i < rawList.length; ++i) {
            let item = rawList[i]
            out.push({
                name: String(item.name || ""),
                path: String(item.path || ""),
                kind: String(item.kind || defaultKind),
                exists: item.exists !== false,
                favorite: Boolean(item.favorite),
                url: String(item.url || ""),
                timestamp: Number(item.timestamp || 0)
            })
        }
        return out
    }

    function refresh(forceRescan) {
        statusText = "Loading recent items..."
        const args = forceRescan === true ? "--force-refresh" : ""

        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            if (exitCode !== 0) {
                statusText = "Could not refresh recent items."
                showAlert("Backend error while refreshing recent items.")
                console.log("refresh() failed:", exitCode, exitStatus, stderr)
                return
            }

            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (e) {
                statusText = "Could not load recent items."
                showAlert("Invalid data received from backend.")
                console.log("refresh() JSON parsing failed:", e.message)
                console.log("refresh() stdout:", stdout)
                return
            }

            if (!payload) {
                statusText = "Empty response from backend."
                return
            }

            if (payload.config) {
                root.widgetConfig = payload.config
            }
            if (payload.configPath) {
                root.userConfigPath = String(payload.configPath)
            }

            root.vscodeItems = normalizeItemList(payload.vscode, "file")
            root.filesItems = normalizeItemList(payload.recent_files, "file")
            root.foldersItems = normalizeItemList(payload.recent_dirs, "folder")
            root.mostUsedItems = normalizeItemList(payload.most_used, "file")
            root.pinnedItems = normalizeItemList(payload.pinned, "file")
            root.lastRefreshTimestampMs = Date.now()
            root.refreshClockMs = root.lastRefreshTimestampMs

            ensureVisibleTabSelected()
            resetPagination()
            applyFilter()

            if (payload.errors && payload.errors.length > 0) {
                showAlert(payload.errors.join("\n"))
                statusText = "Updated with warnings."
            } else {
                root.alertText = ""
                statusText = "Recent items updated."
            }
        })
    }

    function loadOpenWithApps(forPath, onLoaded) {
        const args = forPath
            ? "--list-apps --for-path " + shQuote(forPath)
            : "--list-apps"

        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            if (exitCode !== 0) {
                statusText = "Could not load applications."
                console.log("loadOpenWithApps() failed:", exitCode, exitStatus, stderr)
                return
            }

            try {
                const payload = parseJsonResponse(stdout)
                if (!payload || !payload.ok) {
                    statusText = "Could not load applications."
                    return
                }

                root.openWithApps = payload.apps || []
                root.appsConfigPath = payload.appsPath || ""
                if (onLoaded) {
                    onLoaded()
                }
            } catch (e) {
                statusText = "Could not load application list."
                console.log("loadOpenWithApps() JSON parsing failed:", e.message)
            }
        })
    }

    function openItemPrimary(targetPath, itemExists) {
        if (itemExists === false) {
            const msg = "Item no longer exists:\n" + targetPath
            statusText = "Item no longer exists."
            showAlert(msg)
            return
        }
        const app = root.currentTabIndex === 0 ? "code" : "default"
        openPath(targetPath, app)
    }

    function openPath(targetPath, appCommand) {
        const app = appCommand && appCommand.length > 0 ? appCommand : "default"
        const args = "--open " + shQuote(targetPath) + " --app " + shQuote(app)
        holdPopupDuringLaunch()

        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (e) {
                payload = null
            }

            if (exitCode !== 0 || (payload && !payload.ok)) {
                const errMsg = (payload && payload.error)
                    ? payload.error
                    : "Could not open the item."
                statusText = errMsg
                if (payload && payload.missing) {
                    showAlert("Item no longer exists:\n" + targetPath)
                } else {
                    showAlert(errMsg)
                }
                return
            }

            root.alertText = ""
            statusText = app === "default"
                ? "Opened with the default application."
                : "Opened with " + app + "."
            closeAfterLaunch()
        })
    }

    function openContainingFolder(targetPath) {
        const args = "--open-folder " + shQuote(targetPath)
        holdPopupDuringLaunch()

        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (e) {
                payload = null
            }

            if (exitCode !== 0 || (payload && !payload.ok)) {
                const errMsg = (payload && payload.error)
                    ? payload.error
                    : "Could not open containing folder."
                statusText = errMsg
                showAlert(errMsg)
                return
            }

            root.alertText = ""
            statusText = "Opened containing folder."
            closeAfterLaunch()
        })
    }

    function openInTerminal(targetPath, itemExists) {
        if (itemExists === false) {
            const msg = "Item no longer exists:\n" + targetPath
            statusText = "Item no longer exists."
            showAlert(msg)
            return
        }

        const args = "--open-terminal " + shQuote(targetPath)
        holdPopupDuringLaunch()

        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (e) {
                payload = null
            }

            if (exitCode !== 0 || (payload && !payload.ok)) {
                const errMsg = (payload && payload.error)
                    ? payload.error
                    : "Could not open terminal."
                statusText = errMsg
                showAlert(errMsg)
                return
            }

            root.alertText = ""
            statusText = "Opened in terminal."
            closeAfterLaunch()
        })
    }

    function toggleFavorite(targetPath) {
        const args = "--toggle-favorite " + shQuote(targetPath)

        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (e) {
                payload = null
            }

            if (exitCode !== 0 || !payload || !payload.ok) {
                const errMsg = (payload && payload.error)
                    ? payload.error
                    : "Could not update favorite."
                statusText = errMsg
                showAlert(errMsg)
                return
            }

            statusText = payload.favorite
                ? "Item pinned to favorites."
                : "Item removed from favorites."
            refresh(false)
        })
    }

    function isPinnedPath(targetPath) {
        return root.pinnedItems.some(function(item) {
            return item.path === targetPath
        })
    }

    function setPinned(targetPath, shouldPin) {
        const option = shouldPin ? "--add-pinned " : "--remove-pinned "
        const args = option + shQuote(targetPath)

        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (e) {
                payload = null
            }

            if (exitCode !== 0 || !payload || !payload.ok) {
                const errMsg = (payload && payload.error)
                    ? payload.error
                    : "Could not update Pinned files."
                statusText = errMsg
                showAlert(errMsg)
                return
            }

            root.pinnedItems = normalizeItemList(payload.pinned, "file")
            applyFilter()
            const pinnedEntry = (payload.pinned || []).find(function(item) {
                return item.path === targetPath
            })
            const itemKind = root.normalizedKind(
                pinnedEntry ? pinnedEntry.kind : root.contextItemKind
            )
            const itemLabel = itemKind === "folder" ? "Folder" : "File"
            statusText = shouldPin
                ? (payload.added ? itemLabel + " added to Pinned." : itemLabel + " is already pinned.")
                : itemLabel + " removed from Pinned."
        })
    }

    function addPinnedFiles(paths) {
        const validPaths = paths.filter(function(path) {
            return Boolean(path)
        })
        if (validPaths.length === 0) return

        const args = validPaths.map(function(path) {
            return "--add-pinned " + shQuote(path)
        }).join(" ")
        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (e) {
                payload = null
            }

            if (exitCode !== 0 || !payload || !payload.ok) {
                const errors = payload && Array.isArray(payload.errors)
                    ? payload.errors
                    : [payload && payload.error
                        ? payload.error
                        : "Could not add dropped files to Pinned."]
                statusText = "Some items could not be added to Pinned."
                showAlert(errors.join("\n"))
            } else if (payload.added_count === 0) {
                statusText = "Dropped items are already pinned."
            } else {
                statusText = payload.added_count === 1
                    ? "Item added to Pinned."
                    : payload.added_count + " items added to Pinned."
            }

            if (payload && Array.isArray(payload.pinned)) {
                root.pinnedItems = normalizeItemList(payload.pinned, "file")
                applyFilter()
            }
        })
    }

    function movePinnedFile(sourcePath, targetPath, placeAfter) {
        if (sourcePath === targetPath) return

        const orderedPaths = root.pinnedItems.map(function(item) {
            return item.path
        })
        const sourceIndex = orderedPaths.indexOf(sourcePath)
        const targetIndex = orderedPaths.indexOf(targetPath)
        if (sourceIndex < 0 || targetIndex < 0) return

        const movedPath = orderedPaths.splice(sourceIndex, 1)[0]
        let insertionIndex = targetIndex + (placeAfter ? 1 : 0)
        if (sourceIndex < insertionIndex) insertionIndex -= 1
        orderedPaths.splice(insertionIndex, 0, movedPath)
        const args = "--reorder-pinned " + shQuote(JSON.stringify(orderedPaths))
        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (e) {
                payload = null
            }

            if (exitCode !== 0 || !payload || !payload.ok) {
                const errMsg = payload && payload.error
                    ? payload.error
                    : "Could not save the Pinned order."
                statusText = errMsg
                showAlert(errMsg)
                return
            }

            root.pinnedItems = normalizeItemList(payload.pinned, "file")
            applyFilter()
            statusText = "Pinned order updated."
        })
    }

    function shiftPinnedItem(targetPath, offset) {
        const orderedPaths = root.pinnedItems.map(function(item) { return item.path })
        const sourceIndex = orderedPaths.indexOf(targetPath)
        const targetIndex = sourceIndex + offset
        if (sourceIndex < 0 || targetIndex < 0 || targetIndex >= orderedPaths.length) return
        const movedPath = orderedPaths.splice(sourceIndex, 1)[0]
        orderedPaths.splice(targetIndex, 0, movedPath)
        const args = "--reorder-pinned " + shQuote(JSON.stringify(orderedPaths))
        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try { payload = parseJsonResponse(stdout) } catch (e) { payload = null }
            if (exitCode !== 0 || !payload || !payload.ok) {
                const errMsg = payload && payload.error ? payload.error : "Could not save the Pinned order."
                statusText = errMsg
                showAlert(errMsg)
                return
            }
            root.pinnedItems = normalizeItemList(payload.pinned, "file")
            applyFilter()
            statusText = "Pinned order updated."
        })
    }

    function acceptDroppedUrls(urls) {
        const paths = []
        let ignoredCount = 0
        for (let i = 0; i < urls.length; ++i) {
            const url = String(urls[i])
            if (url.startsWith("file://")) {
                paths.push(localPathFromUrl(url))
            } else {
                ignoredCount += 1
            }
        }
        if (ignoredCount > 0) {
            showAlert("Only local file or folder URLs can be added to Pinned.")
        }
        if (paths.length === 0 && ignoredCount === 0) {
            statusText = "No local items were dropped."
        }
        addPinnedFiles(paths)
    }

    function closeAfterLaunch() {
        launchKeepOpenTimer.stop()
        root.launchingApp = false
        if (!root.pinned) root.expanded = false
    }

    function addOpenWithApp(executablePath) {
        statusText = "Adding application..."
        const args = "--add-app " + shQuote(executablePath)

        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (e) {
                payload = null
            }

            if (exitCode !== 0 || !payload || !payload.ok) {
                const errMsg = (payload && payload.error)
                    ? payload.error
                    : "Could not add application."
                statusText = errMsg
                showAlert(errMsg)
                return
            }

            statusText = "Application added."
            root.loadOpenWithApps(root.selectedOpenWithPath, null)

            if (payload.command) {
                root.openPath(root.selectedOpenWithPath, payload.command)
            } else {
                root.openPath(root.selectedOpenWithPath, executablePath)
            }
        })
    }

    function showOpenWithMenu(targetPath, anchorItem, itemExists) {
        if (itemExists === false) {
            const msg = "Item no longer exists:\n" + targetPath
            statusText = "Item no longer exists."
            showAlert(msg)
            return
        }
        selectedOpenWithPath = targetPath
        loadOpenWithApps(targetPath, function() {
            if (anchorItem) {
                openWithMenu.popup(anchorItem, 0, anchorItem.height)
            } else {
                openWithMenu.popup()
            }
        })
    }

    function copyPath(path, successMessage) {
        const args = "--copy-path " + shQuote(path)

        runHelper(args, function(cmd, exitCode, exitStatus, stdout, stderr) {
            let payload = null
            try {
                payload = parseJsonResponse(stdout)
            } catch (e) {
                payload = null
            }

            if (exitCode !== 0 || (payload && !payload.ok)) {
                const errMsg = (payload && payload.error)
                    ? payload.error
                    : "Could not copy path."
                statusText = errMsg
                showAlert(errMsg)
                return
            }

            statusText = successMessage || "Path copied to clipboard."
        })
    }

    // Search & filtering
    // ------------------------------------------------------------------

    function fuzzyMatch(query, target) {
        query = query.toLowerCase()
        target = target.toLowerCase()

        if (query.length === 0) return { match: true, score: 0 }

        let queryIdx = 0
        let score = 0
        let lastMatchIdx = -1
        let consecutiveBonus = 0

        for (let i = 0; i < target.length && queryIdx < query.length; i++) {
            if (target[i] === query[queryIdx]) {
                if (i === 0) score += 10

                if (lastMatchIdx === i - 1) {
                    consecutiveBonus += 5
                    score += consecutiveBonus
                } else {
                    consecutiveBonus = 0
                }

                if (i > 0 && /[\/_\-\s.]/.test(target[i - 1])) {
                    score += 8
                }

                score += 1
                lastMatchIdx = i
                queryIdx++
            }
        }

        const isMatch = queryIdx === query.length
        if (isMatch) score -= target.length * 0.1

        return { match: isMatch, score: isMatch ? score : -1 }
    }

    function searchItems(query, items) {
        if (!query || query.length === 0) return items

        let results = []
        for (let item of items) {
            let nameMatch = fuzzyMatch(query, item.name)
            let pathMatch = fuzzyMatch(query, item.path)

            if (nameMatch.match || pathMatch.match) {
                let finalScore = nameMatch.match
                    ? nameMatch.score * 1.5
                    : pathMatch.score
                results.push({ item: item, score: finalScore })
            }
        }

        results.sort((a, b) => b.score - a.score)
        return results.map(r => r.item)
    }

    function applyFilter() {
        const filtered = searchItems(root.searchQuery, currentItems)
        root.totalFilteredCount = filtered.length
        const maxCount = Math.min(filtered.length, root.visibleLimit)

        currentModel.clear()
        for (let i = 0; i < maxCount; ++i) {
            let item = filtered[i]
            currentModel.append({
                display_name: item.name,
                display_path: item.path,
                display_kind: item.kind,
                display_exists: item.exists !== false,
                display_favorite: Boolean(item.favorite),
                display_pinned: root.isPinnedPath(item.path),
                display_url: item.url,
                display_time: formatRelativeTime(item.timestamp)
            })
        }
    }

    // Backend process execution
    // ------------------------------------------------------------------
    Plasma5Support.DataSource {
        id: executable
        engine: "executable"
        connectedSources: []

        property var callbacks: ({})

        function uniqueCommand(cmd) {
            let candidate = cmd
            while (connectedSources.indexOf(candidate) !== -1 || callbacks[candidate]) {
                candidate += " "
            }
            return candidate
        }

        function exec(cmd, callback) {
            const commandId = uniqueCommand(cmd)
            if (callback) {
                callbacks[commandId] = callback
            }
            connectSource(commandId)
        }

        onNewData: function(sourceName, data) {
            const callback = callbacks[sourceName]
            if (callback) {
                callback(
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

    Timer {
        id: launchKeepOpenTimer
        interval: 800
        repeat: false
        onTriggered: root.launchingApp = false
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
            root.refresh(false)
        } else {
            root.externalDragActive = false
        }
    }

    Shortcut {
        sequence: "Escape"
        enabled: root.expanded
        onActivated: {
            root.pinned = false
            root.launchingApp = false
            root.expanded = false
        }
    }

    Shortcut {
        sequence: "F5"
        enabled: root.expanded
        onActivated: {
            root.refresh(true)
            root.loadOpenWithApps(null, null)
        }
    }

    // Dialogs & menus
    // ------------------------------------------------------------------

    Dialogs.FileDialog {
        id: appFileDialog
        title: "Choose application"
        currentFolder: "file:///usr/share/applications"
        nameFilters: ["Applications (*.desktop)", "All files (*)"]

        onAccepted: {
            const appPath = root.localPathFromUrl(appFileDialog.selectedFile)
            addOpenWithApp(appPath)
        }
    }

    Dialogs.FolderDialog {
        id: pinnedFolderDialog
        title: "Add folder to Pinned"
        onAccepted: {
            root.setPinned(root.localPathFromUrl(selectedFolder), true)
            root.selectionDialogOpen = false
        }
        onRejected: root.selectionDialogOpen = false
    }

    Controls.Menu {
        id: addPinnedMenu
        Controls.MenuItem {
            text: "Add File…"
            onTriggered: {
                root.selectionDialogOpen = true
                pinnedFileDialog.open()
            }
        }
        Controls.MenuItem {
            text: "Add Folder…"
            onTriggered: {
                root.selectionDialogOpen = true
                pinnedFolderDialog.open()
            }
        }
    }

    Dialogs.FileDialog {
        id: pinnedFileDialog
        title: "Add file to Pinned"
        nameFilters: ["All files (*)"]

        onAccepted: {
            const filePath = root.localPathFromUrl(pinnedFileDialog.selectedFile)
            root.setPinned(filePath, true)
            root.selectionDialogOpen = false
        }
        onRejected: root.selectionDialogOpen = false
    }

    Component.onCompleted: {
        Qt.callLater(function() { root.refresh(false) })
    }

    Controls.Menu {
        id: openWithMenu

        Repeater {
            model: root.openWithApps

            delegate: Controls.MenuItem {
                text: modelData.name
                onTriggered: {
                    root.openPath(root.selectedOpenWithPath, modelData.command)
                }
            }
        }

        Controls.MenuSeparator {}

        Controls.MenuItem {
            text: "Add application..."
            onTriggered: appFileDialog.open()
        }

        Controls.MenuItem {
            text: "Reload applications"
            onTriggered: root.loadOpenWithApps(root.selectedOpenWithPath, null)
        }

        Controls.MenuItem {
            text: "Edit apps.json"
            enabled: root.appsConfigPath.length > 0
            onTriggered: root.openPath(root.appsConfigPath, "default")
        }
    }

    Controls.Menu {
        id: itemContextMenu

        Controls.MenuItem {
            text: root.currentTabIndex === 0 ? "Code" : "Open"
            icon.name: root.currentTabIndex === 0 ? "vscode" : "document-open"
            Accessible.name: root.currentTabIndex === 0 ? "Open in Code" : "Open"
            onTriggered: root.openItemPrimary(root.contextItemPath, root.contextItemExists)
        }

        Controls.MenuItem {
            text: "Open with..."
            icon.name: "system-run"
            onTriggered: root.showOpenWithMenu(
                root.contextItemPath,
                null,
                root.contextItemExists
            )
        }

        Controls.MenuItem {
            text: "Open Containing Folder"
            icon.name: "folder-open"
            onTriggered: root.openContainingFolder(root.contextItemPath)
        }

        Controls.MenuItem {
            text: "Open in Terminal"
            icon.name: "utilities-terminal"
            onTriggered: root.openInTerminal(root.contextItemPath, root.contextItemExists)
        }

        Controls.MenuSeparator {}

        Controls.MenuItem {
            text: root.contextItemFavorite ? "Unpin Favorite" : "Pin to Favorites"
            icon.name: root.contextItemFavorite ? "non-starred-symbolic" : "starred-symbolic"
            onTriggered: root.toggleFavorite(root.contextItemPath)
        }

        Controls.MenuItem {
            visible: root.currentTabIndex === 4
                || root.normalizedKind(root.contextItemKind) === "file"
                || root.normalizedKind(root.contextItemKind) === "folder"
            text: root.contextItemPinned ? "Remove from Pinned" : "Add to Pinned"
            icon.name: root.contextItemPinned ? "list-remove" : "list-add"
            onTriggered: root.setPinned(root.contextItemPath, !root.contextItemPinned)
        }

        Controls.MenuItem {
            text: "Copy Path"
            icon.name: "edit-copy"
            onTriggered: root.copyPath(root.contextItemPath)
        }

        Controls.MenuItem {
            text: "Copy Name"
            icon.name: "edit-copy"
            onTriggered: root.copyPath(root.contextItemName, "Name copied to clipboard.")
        }
    }

    // UI: compact representation (panel icon)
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

    // UI: full representation (expanded panel)
    // ------------------------------------------------------------------

    fullRepresentation: Item {
        id: fullRoot

        Layout.minimumWidth: Kirigami.Units.gridUnit * 16
        Layout.minimumHeight: Kirigami.Units.gridUnit * 16
        Layout.preferredWidth: Kirigami.Units.gridUnit * 32
        Layout.preferredHeight: Kirigami.Units.gridUnit * 34

        readonly property bool isNarrow: width < Kirigami.Units.gridUnit * 25
        readonly property bool isCompactActions: width < Kirigami.Units.gridUnit * 22

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.smallSpacing * 2
            spacing: Kirigami.Units.smallSpacing

            // Header: title + pin + manual refresh button
            RowLayout {
                Layout.fillWidth: true

                PlasmaComponents.Label {
                    text: "Recents Tracker"
                    font.bold: true
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.2
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }

                Controls.ToolButton {
                    id: pinButton
                    icon.name: "window-pin"
                    checkable: true
                    checked: root.pinned
                    onToggled: root.pinned = checked
                    Controls.ToolTip.visible: hovered
                    Controls.ToolTip.text: checked ? "Unpin popup" : "Pin popup open"
                }

                Controls.Button {
                    id: addPinnedButton
                    visible: root.currentTabIndex === 4
                    text: "Add"
                    icon.name: "list-add"
                    onClicked: addPinnedMenu.popup(addPinnedButton, 0, addPinnedButton.height)
                    Accessible.name: "Add a file or folder to Pinned"
                }

                PlasmaComponents.Label {
                    visible: root.lastRefreshTimestampMs > 0
                    text: root.lastRefreshLabel()
                    opacity: 0.75
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.8
                    elide: Text.ElideRight
                    maximumLineCount: 1
                    Layout.maximumWidth: fullRoot.width * 0.25
                    Layout.alignment: Qt.AlignVCenter
                }

                Controls.Button {
                    text: "Refresh"
                    icon.name: "view-refresh"
                    display: fullRoot.isNarrow
                        ? Controls.AbstractButton.IconOnly
                        : Controls.AbstractButton.TextBesideIcon
                    Controls.ToolTip.visible: fullRoot.isNarrow && hovered
                    Controls.ToolTip.text: "Refresh"
                    onClicked: {
                        refresh(true)
                        loadOpenWithApps(null, null)
                    }
                }
            }

            // Search bar
            RowLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                Kirigami.SearchField {
                    id: searchField
                    Layout.fillWidth: true
                    placeholderText: i18n("Search for items")

                    onTextChanged: {
                        root.searchQuery = text
                        root.resetPagination()
                        root.applyFilter()
                    }
                }

                PlasmaComponents.Label {
                    visible: root.searchQuery.length > 0
                    text: root.totalFilteredCount + " of " + root.currentItems.length + " items"
                    opacity: 0.75
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.85
                    horizontalAlignment: Text.AlignRight
                    Layout.alignment: Qt.AlignVCenter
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

            // Alert banner for missing items or backend errors
            Kirigami.InlineMessage {
                id: alertBanner
                Layout.fillWidth: true
                type: Kirigami.MessageType.Warning
                visible: root.alertText.length > 0
                text: root.alertText
                showCloseButton: true
                onVisibleChanged: {
                    if (!visible && root.alertText.length > 0) {
                        root.alertText = ""
                    }
                }
            }

            // Status line
            PlasmaComponents.Label {
                Layout.fillWidth: true
                text: statusText
                opacity: 1.0
                color: Kirigami.Theme.highlightColor
                font.bold: true
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.9
                elide: Text.ElideMiddle
                maximumLineCount: 1
            }

            // Item list
            Controls.ScrollView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                Controls.ScrollBar.horizontal.policy: Controls.ScrollBar.AlwaysOff

                ListView {
                    id: listView
                    model: root.currentModel
                    spacing: Kirigami.Units.smallSpacing
                    boundsBehavior: Flickable.StopAtBounds

                    footer: Item {
                        width: listView.width
                        height: showMoreButton.visible ? showMoreButton.implicitHeight + Kirigami.Units.smallSpacing : 0

                        Controls.Button {
                            id: showMoreButton
                            anchors.horizontalCenter: parent.horizontalCenter
                            visible: root.totalFilteredCount > root.visibleLimit
                            text: "Show more (" + (root.totalFilteredCount - root.visibleLimit) + " remaining)"
                            onClicked: {
                                const step = Number(root.widgetConfig.page_size) || 16
                                root.visibleLimit += step
                                root.applyFilter()
                            }
                        }
                    }

                    header: Item {
                        width: listView.width
                        height: root.currentTabIndex === 4
                            && root.totalFilteredCount === 0
                            ? emptyPinnedLabel.implicitHeight
                                + Kirigami.Units.largeSpacing
                            : 0

                        PlasmaComponents.Label {
                            id: emptyPinnedLabel
                            anchors.centerIn: parent
                            visible: root.currentTabIndex === 4
                                && root.totalFilteredCount === 0
                            text: root.searchQuery.length > 0
                                ? "No pinned items match your search."
                                : "No pinned items yet. Use Add or drop items here."
                            opacity: 0.65
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.Wrap
                        }
                    }

                    delegate: Controls.ItemDelegate {
                        id: itemDelegate
                        width: listView.width
                        implicitHeight: itemLayout.implicitHeight + Kirigami.Units.smallSpacing * 2
                        opacity: model.display_exists ? 1.0 : 0.65

                        background: Item {
                            Rectangle {
                                anchors.fill: parent
                                radius: Kirigami.Units.smallSpacing
                                color: root.pinnedDropTargetPath === model.display_path
                                    ? root.transparentColor(Kirigami.Theme.highlightColor, 0.14)
                                    : "transparent"
                            }

                            Rectangle {
                                visible: root.pinnedDropTargetPath === model.display_path
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.leftMargin: Kirigami.Units.smallSpacing
                                anchors.rightMargin: Kirigami.Units.smallSpacing
                                height: 3
                                y: root.pinnedDropAfterTarget
                                    ? parent.height - height
                                    : 0
                                radius: height / 2
                                color: Kirigami.Theme.highlightColor
                            }
                        }

                        onDoubleClicked: {
                            root.openItemPrimary(model.display_path, model.display_exists)
                        }

                        MouseArea {
                            anchors.fill: parent
                            acceptedButtons: Qt.RightButton
                            onClicked: function(mouse) {
                                root.contextItemPath = model.display_path
                                root.contextItemName = model.display_name
                                root.contextItemKind = model.display_kind
                                root.contextItemExists = model.display_exists
                                root.contextItemFavorite = model.display_favorite
                                root.contextItemPinned = model.display_pinned
                                itemContextMenu.popup(itemDelegate, mouse.x, mouse.y)
                            }
                        }

                        contentItem: ColumnLayout {
                            id: itemLayout
                            spacing: Kirigami.Units.smallSpacing

                            // Name + favorite + Not found + kind tag
                            RowLayout {
                                Layout.fillWidth: true

                                Rectangle {
                                    id: fileDragHandle
                                    readonly property bool fileDrag:
                                        (root.currentTabIndex === 1
                                            || root.currentTabIndex === 4)
                                        && root.normalizedKind(model.display_kind) === "file"
                                        && model.display_exists
                                        && model.display_url.length > 0
                                    readonly property bool isFolder:
                                        ["folder", "project", "pasta", "projeto"].indexOf(
                                            root.normalizedKind(model.display_kind)
                                        ) >= 0
                                    readonly property bool folderDrag:
                                        root.currentTabIndex !== 4 && isFolder
                                    property string dragUrl: ""
                                    property string dragToken: ""
                                    property bool dragReady: false
                                    property bool preparingZip: false
                                    property bool zipDragCancelled: false
                                    property bool temporaryFolderZip: folderDrag
                                        && dragToken.length > 0

                                    function prepareFolderArchive() {
                                        if (preparingZip || dragToken.length > 0) return
                                        preparingZip = true
                                        zipDragCancelled = false
                                        dragReady = false
                                        root.externalDragActive = true
                                        root.statusText = "Preparing folder ZIP..."
                                        root.runHelper(
                                            "--create-folder-zip " + root.shQuote(model.display_path),
                                            function(cmd, exitCode, exitStatus, stdout, stderr) {
                                                preparingZip = false
                                                let payload = null
                                                try {
                                                    payload = root.parseJsonResponse(stdout)
                                                } catch (error) {
                                                    payload = null
                                                }
                                                if (!payload || !payload.ok) {
                                                    root.externalDragActive = false
                                                    root.statusText = payload && payload.error
                                                        ? String(payload.error)
                                                        : "Could not prepare folder ZIP."
                                                    root.showAlert(root.statusText)
                                                    return
                                                }
                                                if (zipDragCancelled || !pinnedDragHandler.active) {
                                                    root.runHelper(
                                                        "--cleanup-drag-export " + root.shQuote(payload.token),
                                                        function() {}
                                                    )
                                                    root.externalDragActive = false
                                                    return
                                                }
                                                dragToken = String(payload.token)
                                                dragUrl = String(payload.url)
                                                dragReady = dragUrl.length > 0
                                                if (!dragReady) {
                                                    root.runHelper(
                                                        "--cleanup-drag-export " + root.shQuote(dragToken),
                                                        function() {}
                                                    )
                                                    dragToken = ""
                                                }
                                                root.statusText = dragReady
                                                    ? "Folder ZIP ready to drop."
                                                    : "Could not prepare folder ZIP."
                                                if (!dragReady) {
                                                    root.externalDragActive = false
                                                    root.showAlert(root.statusText)
                                                }
                                            }
                                        )
                                    }

                                    visible: fileDrag
                                        || (model.display_exists && folderDrag)
                                        || (root.currentTabIndex === 4 && model.display_exists)
                                    implicitWidth: dragLabel.implicitWidth
                                        + dragIcon.implicitWidth
                                        + Kirigami.Units.largeSpacing * 2
                                        + Kirigami.Units.smallSpacing
                                    implicitHeight: Math.max(
                                        dragLabel.implicitHeight,
                                        dragIcon.implicitHeight
                                    ) + Kirigami.Units.smallSpacing * 2
                                    Layout.preferredWidth: visible ? implicitWidth : 0
                                    Layout.preferredHeight: visible ? implicitHeight : 0
                                    Layout.alignment: Qt.AlignVCenter
                                    radius: Kirigami.Units.smallSpacing
                                    color: root.transparentColor(
                                        Kirigami.Theme.highlightColor,
                                        0.12
                                    )
                                    border.color: root.transparentColor(
                                        Kirigami.Theme.highlightColor,
                                        0.5
                                    )
                                    border.width: 1
                                    property string pinnedDragPath:
                                        root.currentTabIndex === 4
                                        ? model.display_path
                                        : ""

                                    RowLayout {
                                        anchors.centerIn: parent
                                        spacing: Kirigami.Units.smallSpacing

                                        Kirigami.Icon {
                                            id: dragIcon
                                            source: "handle-sort"
                                            implicitWidth: Kirigami.Units.iconSizes.small
                                            implicitHeight: Kirigami.Units.iconSizes.small
                                        }

                                        PlasmaComponents.Label {
                                            id: dragLabel
                                            text: root.currentTabIndex === 4
                                                ? "Move"
                                                : (fileDragHandle.folderDrag ? "ZIP & Drag" : "Drag")
                                            font.bold: true
                                            color: Kirigami.Theme.highlightColor
                                        }
                                    }

                                    Drag.dragType: Drag.Automatic
                                    Drag.active: pinnedDragHandler.active
                                        && (folderDrag ? dragReady : true)
                                    Drag.keys: ["pinned-file"]
                                    Drag.supportedActions: folderDrag
                                        ? Qt.CopyAction | Qt.LinkAction
                                        : Qt.CopyAction
                                    Drag.mimeData: ({
                                        "text/uri-list": (folderDrag ? dragUrl : model.display_url) + "\r\n"
                                    })
                                    Drag.onDragStarted: {
                                        root.externalDragActive = true
                                    }
                                    Drag.onDragFinished: function(dropAction) {
                                        const archiveWasDropped = dropAction === Qt.CopyAction
                                            || dropAction === Qt.LinkAction
                                        if (dragToken.length > 0 && !archiveWasDropped) {
                                            root.runHelper(
                                                "--cleanup-drag-export " + root.shQuote(dragToken),
                                                function() {}
                                            )
                                        } else if (dragToken.length > 0) {
                                            root.statusText = dropAction === Qt.LinkAction
                                                ? "ZIP linked; it remains available for 24 hours."
                                                : "ZIP copied; it remains available for 24 hours."
                                        }
                                        dragToken = ""
                                        dragUrl = ""
                                        dragReady = false
                                        preparingZip = false
                                        root.externalDragActive = false
                                    }

                                    DragHandler {
                                        id: pinnedDragHandler
                                        target: null
                                        cursorShape: active
                                            ? Qt.ClosedHandCursor
                                            : Qt.OpenHandCursor
                                        onActiveChanged: {
                                            if (active && fileDragHandle.folderDrag) {
                                                fileDragHandle.prepareFolderArchive()
                                            } else if (!active && fileDragHandle.preparingZip) {
                                                fileDragHandle.zipDragCancelled = true
                                                root.externalDragActive = false
                                            }
                                        }
                                    }
                                }

                                Controls.ToolButton {
                                    visible: root.currentTabIndex === 4
                                    icon.name: "go-up"
                                    enabled: root.pinnedItems.findIndex(function(item) {
                                        return item.path === model.display_path
                                    }) > 0
                                    onClicked: root.shiftPinnedItem(model.display_path, -1)
                                    Controls.ToolTip.text: "Move up"
                                    Controls.ToolTip.visible: hovered
                                    Accessible.name: "Move item up"
                                }

                                Controls.ToolButton {
                                    visible: root.currentTabIndex === 4
                                    icon.name: "go-down"
                                    enabled: {
                                        const index = root.pinnedItems.findIndex(function(item) {
                                            return item.path === model.display_path
                                        })
                                        return index >= 0 && index < root.pinnedItems.length - 1
                                    }
                                    onClicked: root.shiftPinnedItem(model.display_path, 1)
                                    Controls.ToolTip.text: "Move down"
                                    Controls.ToolTip.visible: hovered
                                    Accessible.name: "Move item down"
                                }

                                Kirigami.Icon {
                                    visible: model.display_favorite
                                    source: "starred-symbolic"
                                    implicitWidth: Kirigami.Units.iconSizes.small
                                    implicitHeight: Kirigami.Units.iconSizes.small
                                    color: "#d49a00"
                                    Accessible.name: "Favorite"
                                }

                                PlasmaComponents.Label {
                                    text: model.display_name
                                    color: root.kindColor(model.display_kind)
                                    font.bold: true
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                    Layout.minimumWidth: Kirigami.Units.gridUnit * 4
                                }

                                PlasmaComponents.Label {
                                    visible: !fullRoot.isNarrow && model.display_time.length > 0
                                    text: model.display_time
                                    opacity: 0.6
                                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.85
                                }

                                Rectangle {
                                    visible: !model.display_exists
                                    Layout.alignment: Qt.AlignVCenter
                                    implicitWidth: missingText.implicitWidth + Kirigami.Units.largeSpacing
                                    implicitHeight: missingText.implicitHeight + Kirigami.Units.smallSpacing
                                    radius: Kirigami.Units.smallSpacing
                                    color: root.transparentColor(Kirigami.Theme.negativeTextColor, 0.18)
                                    border.color: root.transparentColor(Kirigami.Theme.negativeTextColor, 0.65)
                                    border.width: 1

                                    PlasmaComponents.Label {
                                        id: missingText
                                        anchors.centerIn: parent
                                        text: "NOT FOUND"
                                        color: Kirigami.Theme.negativeTextColor
                                        font.bold: true
                                        font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.8
                                    }
                                }

                                Rectangle {
                                    Layout.alignment: Qt.AlignVCenter
                                    implicitWidth: kindText.implicitWidth + Kirigami.Units.largeSpacing
                                    implicitHeight: kindText.implicitHeight + Kirigami.Units.smallSpacing
                                    radius: Kirigami.Units.smallSpacing
                                    color: root.transparentColor(root.kindColor(model.display_kind), 0.18)
                                    border.color: root.transparentColor(root.kindColor(model.display_kind), 0.65)
                                    border.width: 1

                                    PlasmaComponents.Label {
                                        id: kindText
                                        anchors.centerIn: parent
                                        text: root.kindLabel(model.display_kind).toUpperCase()
                                        color: root.kindColor(model.display_kind)
                                        font.bold: true
                                        font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.8
                                    }
                                }
                            }

                            // Full path (+ relative timestamp when narrow)
                            RowLayout {
                                Layout.fillWidth: true

                                PlasmaComponents.Label {
                                    id: itemPathLabel
                                    Layout.fillWidth: true
                                    text: model.display_path
                                    opacity: 0.5
                                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.9
                                    elide: Text.ElideLeft
                                    maximumLineCount: 1

                                    Controls.ToolTip.visible:
                                        pathHoverHandler.hovered && itemPathLabel.truncated
                                    Controls.ToolTip.text: model.display_path

                                    HoverHandler {
                                        id: pathHoverHandler
                                    }
                                }

                                PlasmaComponents.Label {
                                    visible: fullRoot.isNarrow && model.display_time.length > 0
                                    text: model.display_time
                                    opacity: 0.6
                                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.85
                                }
                            }

                            // Responsive wrapping action buttons
                            Flow {
                                Layout.fillWidth: true
                                spacing: Kirigami.Units.smallSpacing

                                Controls.Button {
                                    text: root.currentTabIndex === 0 ? "Code" : "Open"
                                    icon.name: root.currentTabIndex === 0 ? "vscode" : "document-open"
                                    Accessible.name: root.currentTabIndex === 0 ? "Open in Code" : "Open"
                                    display: fullRoot.isCompactActions
                                        ? Controls.AbstractButton.IconOnly
                                        : Controls.AbstractButton.TextBesideIcon
                                    Controls.ToolTip.visible: fullRoot.isCompactActions && hovered
                                    Controls.ToolTip.text: text
                                    onClicked: {
                                        root.openItemPrimary(model.display_path, model.display_exists)
                                    }
                                }

                                Controls.Button {
                                    id: openWithButton
                                    text: "Open with..."
                                    icon.name: "system-run"
                                    display: fullRoot.isCompactActions
                                        ? Controls.AbstractButton.IconOnly
                                        : Controls.AbstractButton.TextBesideIcon
                                    Controls.ToolTip.visible: fullRoot.isCompactActions && hovered
                                    Controls.ToolTip.text: text
                                    onClicked: root.showOpenWithMenu(
                                        model.display_path,
                                        openWithButton,
                                        model.display_exists
                                    )
                                }

                                Controls.Button {
                                    id: terminalButton
                                    text: "Terminal"
                                    icon.name: "utilities-terminal"
                                    display: fullRoot.isCompactActions
                                        ? Controls.AbstractButton.IconOnly
                                        : Controls.AbstractButton.TextBesideIcon
                                    Controls.ToolTip.visible: fullRoot.isCompactActions && hovered
                                    Controls.ToolTip.text: text
                                    onClicked: root.openInTerminal(
                                        model.display_path,
                                        model.display_exists
                                    )
                                }

                                Controls.Button {
                                    id: copyPathButton
                                    text: "Copy path"
                                    icon.name: "edit-copy"
                                    display: fullRoot.isCompactActions
                                        ? Controls.AbstractButton.IconOnly
                                        : Controls.AbstractButton.TextBesideIcon
                                    Controls.ToolTip.visible: fullRoot.isCompactActions && hovered
                                    Controls.ToolTip.text: text
                                    onClicked: root.copyPath(model.display_path)
                                }
                            }
                        }
                    }
                }
            }
        }

        DropArea {
            id: pinnedDropArea
            anchors.fill: parent
            enabled: root.currentTabIndex === 4
            z: 1

            function updateInsertionTarget(drag) {
                const sourcePath = drag.source
                    ? String(drag.source.pinnedDragPath || "")
                    : ""
                if (!sourcePath) {
                    root.pinnedDropTargetPath = ""
                    return
                }

                const listPoint = listView.mapFromItem(pinnedDropArea, drag.x, drag.y)
                const contentPoint = listView.mapToItem(
                    listView.contentItem,
                    listPoint.x,
                    listPoint.y
                )
                const targetIndex = listView.indexAt(contentPoint.x, contentPoint.y)
                if (targetIndex < 0) {
                    root.pinnedDropTargetPath = ""
                    return
                }

                const targetItem = listView.model.get(targetIndex)
                const targetDelegate = listView.itemAtIndex(targetIndex)
                if (!targetDelegate || targetItem.display_path === sourcePath) {
                    root.pinnedDropTargetPath = ""
                    return
                }
                root.pinnedDropTargetPath = targetItem.display_path
                root.pinnedDropAfterTarget = contentPoint.y
                    >= targetDelegate.y + targetDelegate.height / 2
            }

            function acceptPinnedDrop(drag) {
                const listPoint = listView.mapFromItem(
                    pinnedDropArea,
                    drag.x,
                    drag.y
                )
                const overList = listPoint.x >= 0
                    && listPoint.y >= 0
                    && listPoint.x <= listView.width
                    && listPoint.y <= listView.height
                const isInternalPinnedDrag = drag.source
                    && Boolean(drag.source.pinnedDragPath)
                const isTemporaryFolderZip = drag.source
                    && Boolean(drag.source.temporaryFolderZip)
                drag.accepted = overList
                    && !isTemporaryFolderZip
                    && (drag.hasUrls || isInternalPinnedDrag)
                if (drag.accepted) {
                    drag.accept(Qt.CopyAction)
                }
            }

            onEntered: function(drag) {
                acceptPinnedDrop(drag)
                updateInsertionTarget(drag)
            }

            onPositionChanged: function(drag) {
                acceptPinnedDrop(drag)
                updateInsertionTarget(drag)
            }

            onExited: {
                root.pinnedDropTargetPath = ""
            }

            onDropped: function(drop) {
                const listPoint = listView.mapFromItem(
                    pinnedDropArea,
                    drop.x,
                    drop.y
                )
                const overList = listPoint.x >= 0
                    && listPoint.y >= 0
                    && listPoint.x <= listView.width
                    && listPoint.y <= listView.height
                if (!overList) return

                const sourcePath = drop.source
                    ? String(drop.source.pinnedDragPath || "")
                    : ""
                if (sourcePath) {
                    updateInsertionTarget(drop)
                    const targetPath = root.pinnedDropTargetPath
                    const placeAfter = root.pinnedDropAfterTarget
                    const contentPoint = listView.mapToItem(
                        listView.contentItem,
                        listPoint.x,
                        listPoint.y
                    )
                    const targetIndex = listView.indexAt(
                        contentPoint.x,
                        contentPoint.y
                    )
                    if (targetIndex >= 0) {
                        const targetItem = listView.model.get(targetIndex)
                        root.movePinnedFile(
                            sourcePath,
                            targetPath || targetItem.display_path,
                            placeAfter
                        )
                    }
                    root.pinnedDropTargetPath = ""
                    drop.accept(Qt.CopyAction)
                    return
                }

                if (drop.hasUrls) {
                    drop.accept(Qt.CopyAction)
                    root.acceptDroppedUrls(drop.urls)
                }
            }
        }
    }
}
