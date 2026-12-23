import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasmoid
import "components" as Components
import "js/itemUtils.js" as ItemUtils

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
    property double refreshClockMs: Date.now()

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
        show_vscode_tab: true,
        show_files_tab: true,
        show_directories_tab: true,
        show_most_used_tab: true,
        show_pinned_tab: true,
        terminal: "",
        terminal_editor: "",
        preview_shortcut: "Space",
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
            openContainingFolder(entry.display_path)
        } else {
            openItemPrimary(entry.display_path, entry.display_exists)
        }
    }

    function copySelectedItemPath() {
        if (root.selectedIndex < 0 || root.selectedIndex >= currentModel.count) {
            return
        }
        const entry = currentModel.get(root.selectedIndex)
        if (!entry) return
        copyPath(entry.display_path, "Path copied to clipboard.")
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
            copyFolderFiles(entry.display_path, entry.display_exists)
        } else {
            copyFileContent(entry.display_path, entry.display_exists)
        }
    }

    function applyFilter() {
        const filtered = ItemUtils.searchItems(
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
                display_time: ItemUtils.formatRelativeTime(item.timestamp),
                display_is_git: Boolean(item.is_git),
                display_git_branch: String(item.git_branch || ""),
                display_note: String(item.note || ""),
                display_due_date: String(item.due_date || "")
            })
        }
        root.selectedIndex = currentModel.count > 0
            ? Math.min(Math.max(0, root.selectedIndex), currentModel.count - 1)
            : -1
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

                root.vscodeItems = ItemUtils.normalizeItemList(payload.vscode, "file")
                root.filesItems = ItemUtils.normalizeItemList(payload.recent_files, "file")
                root.foldersItems = ItemUtils.normalizeItemList(payload.recent_dirs, "folder")
                root.mostUsedItems = ItemUtils.normalizeItemList(payload.most_used, "file")
                root.pinnedItems = ItemUtils.normalizeItemList(payload.pinned, "file")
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

    function loadOpenWithApps(forPath, onLoaded) {
        const args = forPath
            ? "--list-apps --for-path " + backend.shQuote(forPath)
            : "--list-apps"

        backend.callJson(
            args,
            function(payload) {
                menus.openWithApps = payload.apps || []
                menus.appsConfigPath = payload.appsPath || ""
                if (onLoaded) onLoaded()
            },
            function(errMsg) {
                setStatus(errMsg, true)
            },
            "Could not load applications."
        )
    }

    function openItemPrimary(targetPath, itemExists) {
        if (itemExists === false) {
            setStatus("Item no longer exists.", true)
            showAlert("Item no longer exists:\n" + targetPath)
            return
        }
        const app = root.currentTabIndex === 0 ? "code" : "default"
        openPath(targetPath, app)
    }

    function openPath(targetPath, appCommand) {
        const app = appCommand && appCommand.length > 0 ? appCommand : "default"
        const args = "--open " + backend.shQuote(targetPath)
            + " --app " + backend.shQuote(app)
        holdPopupDuringLaunch()

        backend.callJson(
            args,
            function() {
                root.alertText = ""
                setStatus(
                    app === "default"
                        ? "Opened with default application."
                        : "Opened with " + app + ".",
                    true
                )
                closeAfterLaunch()
            },
            function(errMsg, payload) {
                setStatus(errMsg, true)
                if (payload && payload.missing) {
                    showAlert("Item no longer exists:\n" + targetPath)
                } else {
                    showAlert(errMsg)
                }
            },
            "Could not open the item."
        )
    }

    function openContainingFolder(targetPath) {
        holdPopupDuringLaunch()
        backend.callJson(
            "--open-folder " + backend.shQuote(targetPath),
            function() {
                root.alertText = ""
                setStatus("Opened containing folder.", true)
                closeAfterLaunch()
            },
            function(errMsg) {
                setStatus(errMsg, true)
                showAlert(errMsg)
            },
            "Could not open containing folder."
        )
    }

    function openInTerminal(targetPath, itemExists) {
        if (itemExists === false) {
            setStatus("Item no longer exists.", true)
            showAlert("Item no longer exists:\n" + targetPath)
            return
        }
        holdPopupDuringLaunch()
        backend.callJson(
            "--open-terminal " + backend.shQuote(targetPath),
            function() {
                root.alertText = ""
                setStatus("Opened in terminal.", true)
                closeAfterLaunch()
            },
            function(errMsg) {
                setStatus(errMsg, true)
                showAlert(errMsg)
            },
            "Could not open terminal."
        )
    }

    function editInTerminal(targetPath, itemExists) {
        if (itemExists === false) {
            setStatus("Item no longer exists.", true)
            showAlert("Item no longer exists:\n" + targetPath)
            return
        }
        holdPopupDuringLaunch()
        backend.callJson(
            "--edit-in-terminal " + backend.shQuote(targetPath),
            function(payload) {
                root.alertText = ""
                const ed = payload && payload.editor ? payload.editor : "terminal editor"
                setStatus("Opened in " + ed + ".", true)
                closeAfterLaunch()
            },
            function(errMsg, payload) {
                setStatus(errMsg, true)
                if (payload && payload.missing) {
                    showAlert("Item no longer exists:\n" + targetPath)
                } else {
                    showAlert(errMsg)
                }
            },
            "Could not open file in terminal editor."
        )
    }

    function findItemByPath(targetPath) {
        const lists = [
            root.vscodeItems,
            root.filesItems,
            root.foldersItems,
            root.mostUsedItems,
            root.pinnedItems
        ]
        for (let listIdx = 0; listIdx < lists.length; ++listIdx) {
            const list = lists[listIdx]
            for (let itemIdx = 0; itemIdx < list.length; ++itemIdx) {
                if (list[itemIdx].path === targetPath) {
                    return list[itemIdx]
                }
            }
        }
        return null
    }

    function applyFavoriteInMemory(targetPath, isFavorite) {
        root.vscodeItems = ItemUtils.applyFavoriteToItems(
            root.vscodeItems,
            targetPath,
            isFavorite,
            false
        )
        root.filesItems = ItemUtils.applyFavoriteToItems(
            root.filesItems,
            targetPath,
            isFavorite,
            false
        )
        root.foldersItems = ItemUtils.applyFavoriteToItems(
            root.foldersItems,
            targetPath,
            isFavorite,
            false
        )
        root.mostUsedItems = ItemUtils.applyFavoriteToItems(
            root.mostUsedItems,
            targetPath,
            isFavorite,
            true
        )
        applyFilter()
    }

    function applyAliasInMemory(targetPath, aliasText) {
        root.vscodeItems = ItemUtils.applyAliasToItems(
            root.vscodeItems,
            targetPath,
            aliasText
        )
        root.filesItems = ItemUtils.applyAliasToItems(
            root.filesItems,
            targetPath,
            aliasText
        )
        root.foldersItems = ItemUtils.applyAliasToItems(
            root.foldersItems,
            targetPath,
            aliasText
        )
        root.mostUsedItems = ItemUtils.applyAliasToItems(
            root.mostUsedItems,
            targetPath,
            aliasText
        )
        root.pinnedItems = ItemUtils.applyAliasToItems(
            root.pinnedItems,
            targetPath,
            aliasText
        )
        applyFilter()
    }

    function buildOptimisticPinnedItem(targetPath) {
        const existing = findItemByPath(targetPath)
        if (existing) return existing
        const fallbackName = targetPath.split("/").pop() || targetPath
        const fallbackKind = ItemUtils.normalizedKind(menus.contextItemKind) === "folder"
            ? "folder"
            : "file"
        return {
            name: fallbackName,
            original_name: fallbackName,
            alias: "",
            path: targetPath,
            kind: fallbackKind,
            exists: true,
            favorite: false,
            url: "file://" + targetPath,
            timestamp: 0,
            score: 0,
            base_order: root.pinnedItems.length,
            is_git: false,
            git_branch: "",
            note: "",
            due_date: ""
        }
    }

    function toggleFavorite(targetPath) {
        const existing = findItemByPath(targetPath)
        const wasFavorite = existing ? Boolean(existing.favorite) : false
        const nextFavorite = !wasFavorite

        applyFavoriteInMemory(targetPath, nextFavorite)
        setStatus(
            nextFavorite
                ? "Added to Favorites."
                : "Removed from Favorites.",
            true
        )

        backend.callJson(
            "--toggle-favorite " + backend.shQuote(targetPath),
            function(payload) {
                const confirmedFavorite = Boolean(payload.favorite)
                const confirmedPath = String(payload.path || targetPath)
                if (confirmedFavorite !== nextFavorite || confirmedPath !== targetPath) {
                    applyFavoriteInMemory(confirmedPath, confirmedFavorite)
                    if (confirmedPath !== targetPath) {
                        applyFavoriteInMemory(targetPath, confirmedFavorite)
                    }
                }
                setStatus(
                    confirmedFavorite
                        ? "Added to Favorites."
                        : "Removed from Favorites.",
                    true
                )
            },
            function(errMsg) {
                applyFavoriteInMemory(targetPath, wasFavorite)
                setStatus(errMsg, true)
                showAlert(errMsg)
            },
            "Could not update Favorites."
        )
    }

    function setPinned(targetPath, shouldPin) {
        const previousPinned = root.pinnedItems.slice()
        const alreadyPinned = previousPinned.some(function(item) {
            return item.path === targetPath
        })
        const optimisticItem = buildOptimisticPinnedItem(targetPath)
        const itemLabel = ItemUtils.isFolderKind(optimisticItem.kind)
            ? "Folder"
            : "File"

        root.pinnedMutationVersion += 1
        const requestVersion = root.pinnedMutationVersion

        root.pinnedItems = ItemUtils.applyPinnedToggleToItems(
            root.pinnedItems,
            targetPath,
            shouldPin,
            optimisticItem
        )
        applyFilter()
        setStatus(
            shouldPin
                ? (alreadyPinned
                    ? itemLabel + " is already pinned."
                    : itemLabel + " added to Pinned.")
                : itemLabel + " removed from Pinned.",
            true
        )

        const flag = shouldPin ? "--add-pinned " : "--remove-pinned "
        backend.callJson(
            flag + backend.shQuote(targetPath),
            function(payload) {
                if (requestVersion === root.pinnedMutationVersion
                        && Array.isArray(payload.pinned)) {
                    root.pinnedItems = ItemUtils.normalizeItemList(
                        payload.pinned,
                        "file"
                    )
                    applyFilter()
                }
                const pinnedEntry = (payload.pinned || []).find(function(item) {
                    return item.path === targetPath
                })
                const itemKind = ItemUtils.normalizedKind(
                    pinnedEntry ? pinnedEntry.kind : optimisticItem.kind
                )
                const label = itemKind === "folder" ? "Folder" : "File"
                setStatus(
                    shouldPin
                        ? (payload.added
                            ? label + " added to Pinned."
                            : label + " is already pinned.")
                        : label + " removed from Pinned.",
                    true
                )
            },
            function(errMsg) {
                if (requestVersion === root.pinnedMutationVersion) {
                    root.pinnedItems = previousPinned
                    applyFilter()
                }
                setStatus(errMsg, true)
                showAlert(errMsg)
            },
            "Could not update Pinned items."
        )
    }

    function addPinnedPaths(paths) {
        const validPaths = paths.filter(function(path) { return Boolean(path) })
        if (validPaths.length === 0) return

        root.pinnedMutationVersion += 1
        const requestVersion = root.pinnedMutationVersion

        const args = validPaths.map(function(path) {
            return "--add-pinned " + backend.shQuote(path)
        }).join(" ")

        backend.callJson(
            args,
            function(payload) {
                if (requestVersion === root.pinnedMutationVersion
                        && Array.isArray(payload.pinned)) {
                    root.pinnedItems = ItemUtils.normalizeItemList(payload.pinned, "file")
                    applyFilter()
                }
                if (payload.added_count === 0) {
                    setStatus("Dropped items are already pinned.", true)
                } else {
                    setStatus(
                        payload.added_count === 1
                            ? "Item added to Pinned."
                            : payload.added_count + " items added to Pinned.",
                        true
                    )
                }
            },
            function(errMsg, payload) {
                if (requestVersion === root.pinnedMutationVersion
                        && payload && Array.isArray(payload.pinned)) {
                    root.pinnedItems = ItemUtils.normalizeItemList(payload.pinned, "file")
                    applyFilter()
                }
                const errors = payload && Array.isArray(payload.errors)
                    ? payload.errors
                    : [errMsg]
                setStatus("Some items could not be added to Pinned.", true)
                showAlert(errors.join("\n"))
            },
            "Could not add dropped items to Pinned."
        )
    }

    function savePinnedOrder(orderedPaths) {
        const previousPinned = root.pinnedItems.slice()
        root.pinnedMutationVersion += 1
        const requestVersion = root.pinnedMutationVersion

        root.pinnedItems = ItemUtils.reorderItemsByPaths(
            root.pinnedItems,
            orderedPaths
        )
        applyFilter()
        setStatus("Pinned order updated.", true)

        backend.callJson(
            "--reorder-pinned " + backend.shQuote(JSON.stringify(orderedPaths)),
            function(payload) {
                if (requestVersion === root.pinnedMutationVersion
                        && Array.isArray(payload.pinned)) {
                    root.pinnedItems = ItemUtils.normalizeItemList(
                        payload.pinned,
                        "file"
                    )
                    applyFilter()
                }
                setStatus("Pinned order updated.", true)
            },
            function(errMsg) {
                if (requestVersion === root.pinnedMutationVersion) {
                    root.pinnedItems = previousPinned
                    applyFilter()
                }
                setStatus(errMsg, true)
                showAlert(errMsg)
            },
            "Could not save the Pinned order."
        )
    }

    function movePinnedItem(sourcePath, targetPath, placeAfter) {
        if (root.anyFilterActive) {
            notifyPinnedReorderBlocked()
            return
        }
        if (sourcePath === targetPath) return
        const ordered = root.pinnedItems.map(function(item) { return item.path })
        const sourceIdx = ordered.indexOf(sourcePath)
        const targetIdx = ordered.indexOf(targetPath)
        if (sourceIdx < 0 || targetIdx < 0) return

        const moved = ordered.splice(sourceIdx, 1)[0]
        let insertion = targetIdx + (placeAfter ? 1 : 0)
        if (sourceIdx < insertion) insertion -= 1
        ordered.splice(insertion, 0, moved)
        if (root.selectedIndex === sourceIdx) {
            root.selectedIndex = insertion
        }
        savePinnedOrder(ordered)
    }

    function shiftPinnedItem(targetPath, offset) {
        if (root.anyFilterActive) {
            notifyPinnedReorderBlocked()
            return
        }
        const ordered = root.pinnedItems.map(function(item) { return item.path })
        const sourceIdx = ordered.indexOf(targetPath)
        const targetIdx = sourceIdx + offset
        if (sourceIdx < 0 || targetIdx < 0 || targetIdx >= ordered.length) return

        const moved = ordered.splice(sourceIdx, 1)[0]
        ordered.splice(targetIdx, 0, moved)
        if (root.selectedIndex === sourceIdx) {
            root.selectedIndex = targetIdx
        }
        savePinnedOrder(ordered)
    }

    function setItemAlias(targetPath, aliasText) {
        const cleanedAlias = String(aliasText || "").trim()
        const existing = findItemByPath(targetPath)
        const previousAlias = existing ? String(existing.alias || "") : ""

        root.alertText = ""
        applyAliasInMemory(targetPath, cleanedAlias)
        setStatus(
            cleanedAlias
                ? "Renamed item to '" + cleanedAlias + "'."
                : "Custom alias cleared.",
            true
        )

        const args = "--set-alias " + backend.shQuote(targetPath)
            + " --alias " + backend.shQuote(cleanedAlias)
        backend.callJson(
            args,
            function(payload) {
                const confirmedAlias = String(payload.alias || "")
                const confirmedPath = String(payload.path || targetPath)
                if (confirmedAlias !== cleanedAlias || confirmedPath !== targetPath) {
                    applyAliasInMemory(confirmedPath, confirmedAlias)
                }
                setStatus(
                    confirmedAlias
                        ? "Renamed item to '" + confirmedAlias + "'."
                        : "Custom alias cleared.",
                    true
                )
            },
            function(errMsg) {
                applyAliasInMemory(targetPath, previousAlias)
                setStatus(errMsg, true)
                showAlert(errMsg)
            },
            "Could not save alias."
        )
    }

    function applyNoteInMemory(targetPath, noteText, dueDateText) {
        root.vscodeItems = ItemUtils.applyPinnedMetaToItems(
            root.vscodeItems,
            targetPath,
            noteText,
            dueDateText
        )
        root.filesItems = ItemUtils.applyPinnedMetaToItems(
            root.filesItems,
            targetPath,
            noteText,
            dueDateText
        )
        root.foldersItems = ItemUtils.applyPinnedMetaToItems(
            root.foldersItems,
            targetPath,
            noteText,
            dueDateText
        )
        root.mostUsedItems = ItemUtils.applyPinnedMetaToItems(
            root.mostUsedItems,
            targetPath,
            noteText,
            dueDateText
        )
        root.pinnedItems = ItemUtils.applyPinnedMetaToItems(
            root.pinnedItems,
            targetPath,
            noteText,
            dueDateText
        )
        applyFilter()
    }

    function updatePinnedMeta(targetPath, noteText, dueDateText) {
        const cleanedNote = String(noteText || "").trim()
        const cleanedDueDate = String(dueDateText || "").trim()
        const existing = findItemByPath(targetPath)
        const previousNote = existing ? String(existing.note || "") : ""
        const previousDueDate = existing ? String(existing.due_date || "") : ""

        root.alertText = ""
        applyNoteInMemory(targetPath, cleanedNote, cleanedDueDate)
        setStatus(
            (cleanedNote || cleanedDueDate)
                ? "Note / deadline saved."
                : "Note / deadline cleared.",
            true
        )

        const args = "--set-note " + backend.shQuote(targetPath)
            + " --note " + backend.shQuote(cleanedNote)
            + " --due-date " + backend.shQuote(cleanedDueDate)
        backend.callJson(
            args,
            function(payload) {
                const confirmedPath = String(payload.path || targetPath)
                const confirmedNote = String(payload.note || "")
                const confirmedDue = String(payload.due_date || "")
                if (confirmedPath !== targetPath
                        || confirmedNote !== cleanedNote
                        || confirmedDue !== cleanedDueDate) {
                    applyNoteInMemory(confirmedPath, confirmedNote, confirmedDue)
                }
                setStatus(
                    (confirmedNote || confirmedDue)
                        ? "Note / deadline saved."
                        : "Note / deadline cleared.",
                    true
                )
            },
            function(errMsg) {
                applyNoteInMemory(targetPath, previousNote, previousDueDate)
                setStatus(errMsg, true)
                showError(errMsg)
            },
            "Could not save note / deadline."
        )
    }

    function acceptDroppedUrls(urls) {
        const paths = []
        let ignoredCount = 0
        for (let i = 0; i < urls.length; ++i) {
            const url = String(urls[i])
            if (url.startsWith("file://")) {
                paths.push(backend.localPathFromUrl(url))
            } else {
                ignoredCount += 1
            }
        }
        if (ignoredCount > 0) {
            showAlert("Only local file or folder URLs can be added to Pinned.")
        }
        if (paths.length === 0 && ignoredCount === 0) {
            setStatus("No local items were dropped.", true)
        }
        addPinnedPaths(paths)
    }

    function addOpenWithApp(executablePath) {
        setStatus("Adding application…", false)
        backend.callJson(
            "--add-app " + backend.shQuote(executablePath),
            function(payload) {
                setStatus("Application added.", true)
                loadOpenWithApps(menus.selectedOpenWithPath, null)
                openPath(
                    menus.selectedOpenWithPath,
                    payload.command ? payload.command : executablePath
                )
            },
            function(errMsg) {
                setStatus(errMsg, true)
                showAlert(errMsg)
            },
            "Could not add application."
        )
    }

    function showOpenWithMenu(targetPath, anchorItem, itemExists) {
        if (itemExists === false) {
            setStatus("Item no longer exists.", true)
            showAlert("Item no longer exists:\n" + targetPath)
            return
        }
        menus.selectedOpenWithPath = targetPath
        loadOpenWithApps(targetPath, function() {
            menus.popupOpenWith(anchorItem)
        })
    }

    function copyPath(value, successMessage) {
        backend.callJson(
            "--copy-path " + backend.shQuote(value),
            function() {
                setStatus(successMessage || "Path copied to clipboard.", true)
            },
            function(errMsg) {
                setStatus(errMsg, true)
                showAlert(errMsg)
            },
            "Could not copy path."
        )
    }

    function copyFileContent(targetPath, itemExists) {
        if (itemExists === false) {
            setStatus("Item no longer exists.", true)
            showAlert("Item no longer exists:\n" + targetPath)
            return
        }
        backend.callJson(
            "--copy-content " + backend.shQuote(targetPath),
            function() {
                root.alertText = ""
                setStatus("File content copied to clipboard.", true)
            },
            function(errMsg, payload) {
                setStatus(errMsg, true)
                if (payload && payload.missing) {
                    showAlert("Item no longer exists:\n" + targetPath)
                } else {
                    showAlert(errMsg)
                }
            },
            "Could not copy file content."
        )
    }

    function copyFolderFiles(targetPath, itemExists) {
        if (itemExists === false) {
            setStatus("Item no longer exists.", true)
            showAlert("Item no longer exists:\n" + targetPath)
            return
        }
        backend.callJson(
            "--copy-folder-files " + backend.shQuote(targetPath),
            function(payload) {
                root.alertText = ""
                const count = Number(payload.count || 0)
                setStatus(
                    count === 1
                        ? "Copied 1 file name to clipboard."
                        : "Copied " + count + " file names to clipboard.",
                    true
                )
            },
            function(errMsg, payload) {
                setStatus(errMsg, true)
                if (payload && payload.missing) {
                    showAlert("Item no longer exists:\n" + targetPath)
                } else {
                    showAlert(errMsg)
                }
            },
            "Could not copy folder file list."
        )
    }

    // Shared backend bridge, menus, and timers
    // ------------------------------------------------------------------
    Components.BackendClient {
        id: backend
    }

    Components.ItemMenus {
        id: menus
        currentTabIndex: root.currentTabIndex

        onOpenPrimaryRequested: function(path, exists) {
            root.openItemPrimary(path, exists)
        }
        onPreviewRequested: function(path, exists) {
            root.openPreview(path, exists)
        }
        onOpenWithRequested: function(path, exists) {
            root.showOpenWithMenu(path, null, exists)
        }
        onOpenAppRequested: function(path, command) {
            root.openPath(path, command)
        }
        onOpenFolderRequested: function(path) {
            root.openContainingFolder(path)
        }
        onOpenTerminalRequested: function(path, exists) {
            root.openInTerminal(path, exists)
        }
        onEditInTerminalRequested: function(path, exists) {
            root.editInTerminal(path, exists)
        }
        onToggleFavoriteRequested: function(path) {
            root.toggleFavorite(path)
        }
        onTogglePinnedRequested: function(path, shouldPin) {
            root.setPinned(path, shouldPin)
        }
        onRenameAliasRequested: function(path, alias) {
            root.setItemAlias(path, alias)
        }
        onUpdatePinnedMetaRequested: function(path, note, dueDate) {
            root.updatePinnedMeta(path, note, dueDate)
        }
        onCopyPathRequested: function(path) {
            root.copyPath(path, "Path copied to clipboard.")
        }
        onCopyNameRequested: function(name) {
            root.copyPath(name, "Name copied to clipboard.")
        }
        onCopyContentRequested: function(path, exists) {
            root.copyFileContent(path, exists)
        }
        onCopyFolderFilesRequested: function(path, exists) {
            root.copyFolderFiles(path, exists)
        }
        onAddAppSelected: function(executableUrl) {
            root.addOpenWithApp(backend.localPathFromUrl(executableUrl))
        }
        onReloadAppsRequested: function(targetPath) {
            root.loadOpenWithApps(targetPath, null)
        }
        onEditAppsRequested: function(configPath) {
            root.openPath(configPath, "default")
        }
        onAddPinnedFileSelected: function(fileUrl) {
            root.setPinned(backend.localPathFromUrl(fileUrl), true)
        }
        onAddPinnedFolderSelected: function(folderUrl) {
            root.setPinned(backend.localPathFromUrl(folderUrl), true)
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
            root.refresh(false)
        } else {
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
            searchField.forceActiveFocus()
            searchField.selectAll()
        }

        onVisibleChanged: {
            if (visible) {
                Qt.callLater(function() { searchField.forceActiveFocus() })
            }
        }

        Component.onCompleted: {
            menus.popupHost = fullRoot
            if (visible) {
                Qt.callLater(function() { searchField.forceActiveFocus() })
            }
        }

        Connections {
            target: root
            function onExpandedChanged() {
                if (root.expanded) {
                    Qt.callLater(function() { searchField.forceActiveFocus() })
                }
            }
        }

        Keys.onPressed: function(event) {
            if (event.key === Qt.Key_Escape) {
                root.handleEscapeAction()
                event.accepted = true
            } else if (event.key === Qt.Key_F5) {
                root.refresh(true)
                root.loadOpenWithApps(null, null)
                event.accepted = true
            } else if (event.modifiers & Qt.ControlModifier) {
                if (event.key === Qt.Key_F) {
                    fullRoot.focusSearchField()
                    event.accepted = true
                } else if (event.key >= Qt.Key_1 && event.key <= Qt.Key_5) {
                    root.selectVisibleTabAt(event.key - Qt.Key_1)
                    event.accepted = true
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

        Shortcut {
            sequence: "Escape"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
            onActivated: root.handleEscapeAction()
        }

        Shortcut {
            sequence: "F5"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
            onActivated: {
                root.refresh(true)
                root.loadOpenWithApps(null, null)
            }
        }

        Shortcut {
            sequence: "Ctrl+F"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
            onActivated: fullRoot.focusSearchField()
        }

        Shortcut {
            sequence: "Ctrl+1"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
            onActivated: root.selectVisibleTabAt(0)
        }
        Shortcut {
            sequence: "Ctrl+2"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
            onActivated: root.selectVisibleTabAt(1)
        }
        Shortcut {
            sequence: "Ctrl+3"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
            onActivated: root.selectVisibleTabAt(2)
        }
        Shortcut {
            sequence: "Ctrl+4"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
            onActivated: root.selectVisibleTabAt(3)
        }
        Shortcut {
            sequence: "Ctrl+5"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
            onActivated: root.selectVisibleTabAt(4)
        }
        Shortcut {
            sequence: "Ctrl+Shift+C"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
            onActivated: root.copySelectedItemPath()
        }
        Shortcut {
            sequence: "Ctrl+Alt+C"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
            onActivated: root.copySelectedItemContentOrList()
        }
        Shortcut {
            sequence: "Ctrl+E"
            context: Qt.WindowShortcut
            enabled: fullRoot.visible && !root.previewOpen
            onActivated: root.openNoteEditorForSelected()
        }
        Shortcut {
            readonly property string configuredSeq:
                String(root.widgetConfig.preview_shortcut || "Space").trim() || "Space"
            sequence: configuredSeq
            context: Qt.WindowShortcut
            enabled: fullRoot.visible
                && !root.selectionDialogOpen
                && (configuredSeq.toLowerCase() !== "space" || !searchField.activeFocus)
            onActivated: root.togglePreviewForSelected()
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
                        root.loadOpenWithApps(null, null)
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
                    placeholderText: i18n("Search items… (Ctrl+F)")
                    text: root.searchQuery

                    onTextChanged: {
                        if (root.searchQuery !== text) {
                            root.searchQuery = text
                            if (root.searchQuery.length === 0) {
                                root.clearReorderBlockedAlertIfActive()
                            }
                            root.resetPagination()
                            root.applyFilter()
                        }
                    }

                    Keys.onEscapePressed: function(event) {
                        root.handleEscapeAction()
                        event.accepted = true
                    }
                    Keys.onDownPressed: {
                        root.moveSelection(1)
                        if (root.selectedIndex >= 0) {
                            listView.positionViewAtIndex(root.selectedIndex, ListView.Contain)
                        }
                    }
                    Keys.onUpPressed: {
                        root.moveSelection(-1)
                        if (root.selectedIndex >= 0) {
                            listView.positionViewAtIndex(root.selectedIndex, ListView.Contain)
                        }
                    }
                    Keys.onReturnPressed: function(event) {
                        root.openSelectedItem(Boolean(event.modifiers & Qt.ShiftModifier))
                    }
                    Keys.onEnterPressed: function(event) {
                        root.openSelectedItem(Boolean(event.modifiers & Qt.ShiftModifier))
                    }
                }

                Controls.ToolButton {
                    id: typeFilterButton
                    icon.name: "view-filter"
                    checkable: true
                    checked: root.activeTypeFilter.length > 0
                    onClicked: {
                        checked = root.activeTypeFilter.length > 0
                        typeFilterMenu.popup(typeFilterButton, 0, typeFilterButton.height)
                    }
                    Accessible.name: root.activeTypeFilter.length > 0
                        ? "Filter by type (" + root.activeTypeFilter + ")"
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
                                checked: root.activeTypeFilter === modelData.value
                                onTriggered: {
                                    root.activeTypeFilter = modelData.value
                                    if (!root.anyFilterActive) {
                                        root.clearReorderBlockedAlertIfActive()
                                    }
                                    root.resetPagination()
                                    root.applyFilter()
                                }
                            }
                        }
                    }
                }

                Controls.ToolButton {
                    id: timeFilterButton
                    icon.name: "view-history"
                    checkable: true
                    checked: root.activeTimeFilter.length > 0
                    onClicked: {
                        checked = root.activeTimeFilter.length > 0
                        timeFilterMenu.popup(timeFilterButton, 0, timeFilterButton.height)
                    }
                    Accessible.name: root.activeTimeFilter.length > 0
                        ? "Filter by time (" + root.activeTimeFilter + ")"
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
                                checked: root.activeTimeFilter === modelData.value
                                onTriggered: {
                                    root.activeTimeFilter = modelData.value
                                    if (!root.anyFilterActive) {
                                        root.clearReorderBlockedAlertIfActive()
                                    }
                                    root.resetPagination()
                                    root.applyFilter()
                                }
                            }
                        }
                    }
                }

                PlasmaComponents.Label {
                    visible: root.anyFilterActive
                    text: root.totalFilteredCount + " / " + root.currentItems.length
                    opacity: 0.75
                    font.pointSize: Kirigami.Theme.defaultFont.pointSize * 0.85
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
                            const seq = String(root.widgetConfig.preview_shortcut || "Space")
                                .trim().toLowerCase()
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
                            onOpenPrimary: root.openItemPrimary(
                                model.display_path,
                                model.display_exists
                            )
                            onOpenWith: function(anchor) {
                                root.showOpenWithMenu(
                                    model.display_path,
                                    anchor,
                                    model.display_exists
                                )
                            }
                            onOpenTerminal: root.openInTerminal(
                                model.display_path,
                                model.display_exists
                            )
                            onCopyPath: root.copyPath(
                                model.display_path,
                                "Path copied to clipboard."
                            )
                            onToggleFavorite: root.toggleFavorite(model.display_path)
                            onEditNote: menus.openNoteDialogForItem(
                                model.display_path,
                                model.display_note,
                                model.display_due_date
                            )
                            onClearNote: root.updatePinnedMeta(
                                model.display_path,
                                "",
                                ""
                            )
                            onShiftPinned: function(offset) {
                                root.shiftPinnedItem(model.display_path, offset)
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
                    text: ItemUtils.lastRefreshLabel(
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
                root.movePinnedItem(sourcePath, targetPath, placeAfter)
            }
            onReorderBlocked: root.notifyPinnedReorderBlocked()
            onDroppedUrlsReceived: function(urls) {
                root.acceptDroppedUrls(urls)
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
                root.openItemPrimary(path, true)
            }
        }
    }
}
