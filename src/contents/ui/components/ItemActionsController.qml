import QtQuick
import "../js/itemUtils.js" as ItemUtils
import "../js/itemStateUtils.js" as ItemStateUtils

// Centralized backend-mutating actions and optimistic state helpers for items.
Item {
    id: actionsController

    visible: false
    width: 0
    height: 0

    property var backendClient: null
    property var itemMenus: null
    property var host: null

    signal statusMessage(string message, bool highlight)
    signal alertMessage(string message)
    signal errorMessage(string message)
    signal clearAlertRequested()
    signal launchStarted()
    signal launchFinished()
    signal reorderBlockedRequested()

    function loadOpenWithApps(forPath, onLoaded) {
        const args = forPath
            ? "--list-apps --for-path " + backendClient.shQuote(forPath)
            : "--list-apps"

        backendClient.callJson(
            args,
            function(payload) {
                itemMenus.openWithApps = payload.apps || []
                itemMenus.appsConfigPath = payload.appsPath || ""
                if (onLoaded) onLoaded()
            },
            function(errMsg) {
                statusMessage(errMsg, true)
            },
            "Could not load applications."
        )
    }

    function openItemPrimary(targetPath, itemExists) {
        if (itemExists === false) {
            statusMessage("Item no longer exists.", true)
            alertMessage("Item no longer exists:\n" + targetPath)
            return
        }
        const app = host.currentTabIndex === 0 ? "code" : "default"
        openPath(targetPath, app)
    }

    function openPath(targetPath, appCommand) {
        const app = appCommand && appCommand.length > 0 ? appCommand : "default"
        const args = "--open " + backendClient.shQuote(targetPath)
            + " --app " + backendClient.shQuote(app)
        launchStarted()

        backendClient.callJson(
            args,
            function() {
                clearAlertRequested()
                statusMessage(
                    app === "default"
                        ? "Opened with default application."
                        : "Opened with " + app + ".",
                    true
                )
                launchFinished()
            },
            function(errMsg, payload) {
                statusMessage(errMsg, true)
                if (payload && payload.missing) {
                    alertMessage("Item no longer exists:\n" + targetPath)
                } else {
                    alertMessage(errMsg)
                }
            },
            "Could not open the item."
        )
    }

    function openContainingFolder(targetPath) {
        launchStarted()
        backendClient.callJson(
            "--open-folder " + backendClient.shQuote(targetPath),
            function() {
                clearAlertRequested()
                statusMessage("Opened containing folder.", true)
                launchFinished()
            },
            function(errMsg) {
                statusMessage(errMsg, true)
                alertMessage(errMsg)
            },
            "Could not open containing folder."
        )
    }

    function openInTerminal(targetPath, itemExists) {
        if (itemExists === false) {
            statusMessage("Item no longer exists.", true)
            alertMessage("Item no longer exists:\n" + targetPath)
            return
        }
        launchStarted()
        backendClient.callJson(
            "--open-terminal " + backendClient.shQuote(targetPath),
            function() {
                clearAlertRequested()
                statusMessage("Opened in terminal.", true)
                launchFinished()
            },
            function(errMsg) {
                statusMessage(errMsg, true)
                alertMessage(errMsg)
            },
            "Could not open terminal."
        )
    }

    function editInTerminal(targetPath, itemExists) {
        if (itemExists === false) {
            statusMessage("Item no longer exists.", true)
            alertMessage("Item no longer exists:\n" + targetPath)
            return
        }
        launchStarted()
        backendClient.callJson(
            "--edit-in-terminal " + backendClient.shQuote(targetPath),
            function(payload) {
                clearAlertRequested()
                const editorName = payload && payload.editor
                    ? payload.editor
                    : "terminal editor"
                statusMessage("Opened in " + editorName + ".", true)
                launchFinished()
            },
            function(errMsg, payload) {
                statusMessage(errMsg, true)
                if (payload && payload.missing) {
                    alertMessage("Item no longer exists:\n" + targetPath)
                } else {
                    alertMessage(errMsg)
                }
            },
            "Could not open file in terminal editor."
        )
    }

    function findItemByPath(targetPath) {
        const lists = [
            host.vscodeItems,
            host.filesItems,
            host.foldersItems,
            host.mostUsedItems,
            host.pinnedItems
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
        host.vscodeItems = ItemStateUtils.applyFavoriteToItems(
            host.vscodeItems,
            targetPath,
            isFavorite,
            false
        )
        host.filesItems = ItemStateUtils.applyFavoriteToItems(
            host.filesItems,
            targetPath,
            isFavorite,
            false
        )
        host.foldersItems = ItemStateUtils.applyFavoriteToItems(
            host.foldersItems,
            targetPath,
            isFavorite,
            false
        )
        host.mostUsedItems = ItemStateUtils.applyFavoriteToItems(
            host.mostUsedItems,
            targetPath,
            isFavorite,
            true
        )
        host.applyFilter()
    }

    function applyAliasInMemory(targetPath, aliasText) {
        host.vscodeItems = ItemStateUtils.applyAliasToItems(
            host.vscodeItems,
            targetPath,
            aliasText
        )
        host.filesItems = ItemStateUtils.applyAliasToItems(
            host.filesItems,
            targetPath,
            aliasText
        )
        host.foldersItems = ItemStateUtils.applyAliasToItems(
            host.foldersItems,
            targetPath,
            aliasText
        )
        host.mostUsedItems = ItemStateUtils.applyAliasToItems(
            host.mostUsedItems,
            targetPath,
            aliasText
        )
        host.pinnedItems = ItemStateUtils.applyAliasToItems(
            host.pinnedItems,
            targetPath,
            aliasText
        )
        host.applyFilter()
    }

    function applyNoteInMemory(targetPath, noteText, dueDateText) {
        host.vscodeItems = ItemStateUtils.applyNoteToItems(
            host.vscodeItems,
            targetPath,
            noteText,
            dueDateText
        )
        host.filesItems = ItemStateUtils.applyNoteToItems(
            host.filesItems,
            targetPath,
            noteText,
            dueDateText
        )
        host.foldersItems = ItemStateUtils.applyNoteToItems(
            host.foldersItems,
            targetPath,
            noteText,
            dueDateText
        )
        host.mostUsedItems = ItemStateUtils.applyNoteToItems(
            host.mostUsedItems,
            targetPath,
            noteText,
            dueDateText
        )
        host.pinnedItems = ItemStateUtils.applyNoteToItems(
            host.pinnedItems,
            targetPath,
            noteText,
            dueDateText
        )
        host.applyFilter()
    }

    function buildOptimisticPinnedItem(targetPath) {
        const existing = findItemByPath(targetPath)
        if (existing) return existing
        const fallbackName = targetPath.split("/").pop() || targetPath
        const fallbackKind = ItemUtils.normalizedKind(itemMenus.contextItemKind) === "folder"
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
            base_order: host.pinnedItems.length,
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
        statusMessage(
            nextFavorite
                ? "Added to Favorites."
                : "Removed from Favorites.",
            true
        )

        backendClient.callJson(
            "--toggle-favorite " + backendClient.shQuote(targetPath),
            function(payload) {
                const confirmedFavorite = Boolean(payload.favorite)
                const confirmedPath = String(payload.path || targetPath)
                if (confirmedFavorite !== nextFavorite || confirmedPath !== targetPath) {
                    applyFavoriteInMemory(confirmedPath, confirmedFavorite)
                    if (confirmedPath !== targetPath) {
                        applyFavoriteInMemory(targetPath, confirmedFavorite)
                    }
                }
                statusMessage(
                    confirmedFavorite
                        ? "Added to Favorites."
                        : "Removed from Favorites.",
                    true
                )
            },
            function(errMsg) {
                applyFavoriteInMemory(targetPath, wasFavorite)
                statusMessage(errMsg, true)
                alertMessage(errMsg)
            },
            "Could not update Favorites."
        )
    }

    function pinnedStatusMessage(shouldPin, alreadyPresent, label) {
        if (!shouldPin) return label + " removed from Pinned."
        if (alreadyPresent) return label + " is already pinned."
        return label + " added to Pinned."
    }

    function setPinned(targetPath, shouldPin) {
        const previousPinned = host.pinnedItems.slice()
        const alreadyPinned = previousPinned.some(function(item) {
            return item.path === targetPath
        })
        const optimisticItem = buildOptimisticPinnedItem(targetPath)
        const itemLabel = ItemUtils.isFolderKind(optimisticItem.kind)
            ? "Folder"
            : "File"

        host.pinnedMutationVersion += 1
        const requestVersion = host.pinnedMutationVersion

        host.pinnedItems = ItemStateUtils.applyPinnedToggleToItems(
            host.pinnedItems,
            targetPath,
            shouldPin,
            optimisticItem
        )
        host.applyFilter()
        statusMessage(
            pinnedStatusMessage(shouldPin, alreadyPinned, itemLabel),
            true
        )

        const flag = shouldPin ? "--add-pinned " : "--remove-pinned "
        backendClient.callJson(
            flag + backendClient.shQuote(targetPath),
            function(payload) {
                if (requestVersion === host.pinnedMutationVersion
                        && Array.isArray(payload.pinned)) {
                    host.pinnedItems = ItemStateUtils.normalizeItemList(
                        payload.pinned,
                        "file"
                    )
                    host.applyFilter()
                }
                const pinnedEntry = (payload.pinned || []).find(function(item) {
                    return item.path === targetPath
                })
                const itemKind = ItemUtils.normalizedKind(
                    pinnedEntry ? pinnedEntry.kind : optimisticItem.kind
                )
                const label = itemKind === "folder" ? "Folder" : "File"
                statusMessage(
                    pinnedStatusMessage(shouldPin, !payload.added, label),
                    true
                )
            },
            function(errMsg) {
                if (requestVersion === host.pinnedMutationVersion) {
                    host.pinnedItems = previousPinned
                    host.applyFilter()
                }
                statusMessage(errMsg, true)
                alertMessage(errMsg)
            },
            "Could not update Pinned items."
        )
    }

    function addPinnedPaths(paths) {
        const validPaths = paths.filter(function(path) { return Boolean(path) })
        if (validPaths.length === 0) return

        host.pinnedMutationVersion += 1
        const requestVersion = host.pinnedMutationVersion

        const args = validPaths.map(function(path) {
            return "--add-pinned " + backendClient.shQuote(path)
        }).join(" ")

        backendClient.callJson(
            args,
            function(payload) {
                if (requestVersion === host.pinnedMutationVersion
                        && Array.isArray(payload.pinned)) {
                    host.pinnedItems = ItemStateUtils.normalizeItemList(
                        payload.pinned,
                        "file"
                    )
                    host.applyFilter()
                }
                if (payload.added_count === 0) {
                    statusMessage("Dropped items are already pinned.", true)
                } else {
                    statusMessage(
                        payload.added_count === 1
                            ? "Item added to Pinned."
                            : payload.added_count + " items added to Pinned.",
                        true
                    )
                }
            },
            function(errMsg, payload) {
                if (requestVersion === host.pinnedMutationVersion
                        && payload && Array.isArray(payload.pinned)) {
                    host.pinnedItems = ItemStateUtils.normalizeItemList(
                        payload.pinned,
                        "file"
                    )
                    host.applyFilter()
                }
                const errors = payload && Array.isArray(payload.errors)
                    ? payload.errors
                    : [errMsg]
                statusMessage("Some items could not be added to Pinned.", true)
                alertMessage(errors.join("\n"))
            },
            "Could not add dropped items to Pinned."
        )
    }

    function savePinnedOrder(orderedPaths) {
        const previousPinned = host.pinnedItems.slice()
        host.pinnedMutationVersion += 1
        const requestVersion = host.pinnedMutationVersion

        host.pinnedItems = ItemStateUtils.reorderItemsByPaths(
            host.pinnedItems,
            orderedPaths
        )
        host.applyFilter()
        statusMessage("Pinned order updated.", true)

        backendClient.callJson(
            "--reorder-pinned " + backendClient.shQuote(JSON.stringify(orderedPaths)),
            function(payload) {
                if (requestVersion === host.pinnedMutationVersion
                        && Array.isArray(payload.pinned)) {
                    host.pinnedItems = ItemStateUtils.normalizeItemList(
                        payload.pinned,
                        "file"
                    )
                    host.applyFilter()
                }
                statusMessage("Pinned order updated.", true)
            },
            function(errMsg) {
                if (requestVersion === host.pinnedMutationVersion) {
                    host.pinnedItems = previousPinned
                    host.applyFilter()
                }
                statusMessage(errMsg, true)
                alertMessage(errMsg)
            },
            "Could not save the Pinned order."
        )
    }

    function movePinnedItem(sourcePath, targetPath, placeAfter) {
        if (host.anyFilterActive) {
            reorderBlockedRequested()
            return
        }
        if (sourcePath === targetPath) return
        const ordered = host.pinnedItems.map(function(item) { return item.path })
        const sourceIdx = ordered.indexOf(sourcePath)
        const targetIdx = ordered.indexOf(targetPath)
        if (sourceIdx < 0 || targetIdx < 0) return

        const moved = ordered.splice(sourceIdx, 1)[0]
        let insertion = targetIdx + (placeAfter ? 1 : 0)
        if (sourceIdx < insertion) insertion -= 1
        ordered.splice(insertion, 0, moved)
        if (host.selectedIndex === sourceIdx) {
            host.selectedIndex = insertion
        }
        savePinnedOrder(ordered)
    }

    function shiftPinnedItem(targetPath, offset) {
        if (host.anyFilterActive) {
            reorderBlockedRequested()
            return
        }
        const ordered = host.pinnedItems.map(function(item) { return item.path })
        const sourceIdx = ordered.indexOf(targetPath)
        const targetIdx = sourceIdx + offset
        if (sourceIdx < 0 || targetIdx < 0 || targetIdx >= ordered.length) return

        const moved = ordered.splice(sourceIdx, 1)[0]
        ordered.splice(targetIdx, 0, moved)
        if (host.selectedIndex === sourceIdx) {
            host.selectedIndex = targetIdx
        }
        savePinnedOrder(ordered)
    }

    function setItemAlias(targetPath, aliasText) {
        const cleanedAlias = String(aliasText || "").trim()
        const existing = findItemByPath(targetPath)
        const previousAlias = existing ? String(existing.alias || "") : ""

        clearAlertRequested()
        applyAliasInMemory(targetPath, cleanedAlias)
        statusMessage(
            cleanedAlias
                ? "Renamed item to '" + cleanedAlias + "'."
                : "Custom alias cleared.",
            true
        )

        const args = "--set-alias " + backendClient.shQuote(targetPath)
            + " --alias " + backendClient.shQuote(cleanedAlias)
        backendClient.callJson(
            args,
            function(payload) {
                const confirmedAlias = String(payload.alias || "")
                const confirmedPath = String(payload.path || targetPath)
                if (confirmedAlias !== cleanedAlias || confirmedPath !== targetPath) {
                    applyAliasInMemory(confirmedPath, confirmedAlias)
                }
                statusMessage(
                    confirmedAlias
                        ? "Renamed item to '" + confirmedAlias + "'."
                        : "Custom alias cleared.",
                    true
                )
            },
            function(errMsg) {
                applyAliasInMemory(targetPath, previousAlias)
                statusMessage(errMsg, true)
                alertMessage(errMsg)
            },
            "Could not save alias."
        )
    }

    function updateItemNote(targetPath, noteText, dueDateText) {
        const cleanedNote = String(noteText || "").trim()
        const cleanedDueDate = String(dueDateText || "").trim()
        const existing = findItemByPath(targetPath)
        const previousNote = existing ? String(existing.note || "") : ""
        const previousDueDate = existing ? String(existing.due_date || "") : ""

        clearAlertRequested()
        applyNoteInMemory(targetPath, cleanedNote, cleanedDueDate)
        statusMessage(
            (cleanedNote || cleanedDueDate)
                ? "Note / deadline saved."
                : "Note / deadline cleared.",
            true
        )

        const args = "--set-note " + backendClient.shQuote(targetPath)
            + " --note " + backendClient.shQuote(cleanedNote)
            + " --due-date " + backendClient.shQuote(cleanedDueDate)
        backendClient.callJson(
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
                statusMessage(
                    (confirmedNote || confirmedDue)
                        ? "Note / deadline saved."
                        : "Note / deadline cleared.",
                    true
                )
            },
            function(errMsg) {
                applyNoteInMemory(targetPath, previousNote, previousDueDate)
                statusMessage(errMsg, true)
                errorMessage(errMsg)
            },
            "Could not save note / deadline."
        )
    }

    function hideItem(targetPath) {
        if (!targetPath) return
        const previousVscode = host.vscodeItems.slice()
        const previousFiles = host.filesItems.slice()
        const previousFolders = host.foldersItems.slice()
        const previousMostUsed = host.mostUsedItems.slice()

        clearAlertRequested()
        host.vscodeItems = ItemStateUtils.removeItemByPath(
            host.vscodeItems,
            targetPath
        )
        host.filesItems = ItemStateUtils.removeItemByPath(
            host.filesItems,
            targetPath
        )
        host.foldersItems = ItemStateUtils.removeItemByPath(
            host.foldersItems,
            targetPath
        )
        host.mostUsedItems = ItemStateUtils.removeItemByPath(
            host.mostUsedItems,
            targetPath
        )
        host.applyFilter()
        statusMessage("Item hidden from recents.", true)

        backendClient.callJson(
            "--hide-item " + backendClient.shQuote(targetPath),
            function(payload) {
                const confirmedPath = String(payload.path || targetPath)
                if (confirmedPath !== targetPath) {
                    host.vscodeItems = ItemStateUtils.removeItemByPath(
                        host.vscodeItems,
                        confirmedPath
                    )
                    host.filesItems = ItemStateUtils.removeItemByPath(
                        host.filesItems,
                        confirmedPath
                    )
                    host.foldersItems = ItemStateUtils.removeItemByPath(
                        host.foldersItems,
                        confirmedPath
                    )
                    host.mostUsedItems = ItemStateUtils.removeItemByPath(
                        host.mostUsedItems,
                        confirmedPath
                    )
                    host.applyFilter()
                }
                statusMessage("Item hidden from recents.", true)
            },
            function(errMsg) {
                host.vscodeItems = previousVscode
                host.filesItems = previousFiles
                host.foldersItems = previousFolders
                host.mostUsedItems = previousMostUsed
                host.applyFilter()
                statusMessage(errMsg, true)
                alertMessage(errMsg)
            },
            "Could not hide item."
        )
    }

    function acceptDroppedUrls(urls) {
        const paths = []
        let ignoredCount = 0
        for (let i = 0; i < urls.length; ++i) {
            const url = String(urls[i])
            if (url.startsWith("file://")) {
                paths.push(backendClient.localPathFromUrl(url))
            } else {
                ignoredCount += 1
            }
        }
        if (ignoredCount > 0) {
            alertMessage("Only local file or folder URLs can be added to Pinned.")
        }
        if (paths.length === 0 && ignoredCount === 0) {
            statusMessage("No local items were dropped.", true)
        }
        addPinnedPaths(paths)
    }

    function addOpenWithApp(executablePath) {
        statusMessage("Adding application…", false)
        backendClient.callJson(
            "--add-app " + backendClient.shQuote(executablePath),
            function(payload) {
                statusMessage("Application added.", true)
                loadOpenWithApps(itemMenus.selectedOpenWithPath, null)
                openPath(
                    itemMenus.selectedOpenWithPath,
                    payload.command ? payload.command : executablePath
                )
            },
            function(errMsg) {
                statusMessage(errMsg, true)
                alertMessage(errMsg)
            },
            "Could not add application."
        )
    }

    function showOpenWithMenu(targetPath, anchorItem, itemExists) {
        if (itemExists === false) {
            statusMessage("Item no longer exists.", true)
            alertMessage("Item no longer exists:\n" + targetPath)
            return
        }
        itemMenus.selectedOpenWithPath = targetPath
        loadOpenWithApps(targetPath, function() {
            itemMenus.popupOpenWith(anchorItem)
        })
    }

    function copyPath(value, successMessage) {
        backendClient.callJson(
            "--copy-path " + backendClient.shQuote(value),
            function() {
                statusMessage(successMessage || "Path copied to clipboard.", true)
            },
            function(errMsg) {
                statusMessage(errMsg, true)
                alertMessage(errMsg)
            },
            "Could not copy path."
        )
    }

    function copyFileContent(targetPath, itemExists) {
        if (itemExists === false) {
            statusMessage("Item no longer exists.", true)
            alertMessage("Item no longer exists:\n" + targetPath)
            return
        }
        backendClient.callJson(
            "--copy-content " + backendClient.shQuote(targetPath),
            function() {
                clearAlertRequested()
                statusMessage("File content copied to clipboard.", true)
            },
            function(errMsg, payload) {
                statusMessage(errMsg, true)
                if (payload && payload.missing) {
                    alertMessage("Item no longer exists:\n" + targetPath)
                } else {
                    alertMessage(errMsg)
                }
            },
            "Could not copy file content."
        )
    }

    function copyFolderFiles(targetPath, itemExists) {
        if (itemExists === false) {
            statusMessage("Item no longer exists.", true)
            alertMessage("Item no longer exists:\n" + targetPath)
            return
        }
        backendClient.callJson(
            "--copy-folder-files " + backendClient.shQuote(targetPath),
            function(payload) {
                clearAlertRequested()
                const count = Number(payload.count || 0)
                statusMessage(
                    count === 1
                        ? "Copied 1 file name to clipboard."
                        : "Copied " + count + " file names to clipboard.",
                    true
                )
            },
            function(errMsg, payload) {
                statusMessage(errMsg, true)
                if (payload && payload.missing) {
                    alertMessage("Item no longer exists:\n" + targetPath)
                } else {
                    alertMessage(errMsg)
                }
            },
            "Could not copy folder file list."
        )
    }
}
