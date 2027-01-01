.pragma library

function cloneItemWith(item, overrides) {
    const copy = {
        name: item.name,
        original_name: item.original_name,
        alias: item.alias,
        path: item.path,
        kind: item.kind,
        exists: item.exists,
        favorite: item.favorite,
        url: item.url,
        timestamp: item.timestamp,
        score: item.score,
        base_order: item.base_order,
        is_git: item.is_git,
        git_branch: item.git_branch,
        note: item.note,
        due_date: item.due_date
    }
    if (overrides) {
        const keys = Object.keys(overrides)
        for (let i = 0; i < keys.length; ++i) {
            copy[keys[i]] = overrides[keys[i]]
        }
    }
    return copy
}

function compareRegularItems(leftItem, rightItem) {
    const leftTs = Number(leftItem.timestamp || 0)
    const rightTs = Number(rightItem.timestamp || 0)
    if (leftTs !== rightTs && (leftTs > 0 || rightTs > 0)) {
        return rightTs - leftTs
    }
    return Number(leftItem.base_order || 0) - Number(rightItem.base_order || 0)
}

function compareMostUsedItems(leftItem, rightItem) {
    if (Boolean(leftItem.favorite) !== Boolean(rightItem.favorite)) {
        return leftItem.favorite ? -1 : 1
    }
    const scoreDiff = Number(rightItem.score || 0) - Number(leftItem.score || 0)
    if (scoreDiff !== 0) return scoreDiff
    const tsDiff = Number(rightItem.timestamp || 0) - Number(leftItem.timestamp || 0)
    if (tsDiff !== 0) return tsDiff
    return Number(leftItem.base_order || 0) - Number(rightItem.base_order || 0)
}

function applyFavoriteToItems(items, targetPath, isFavorite, sortByScore) {
    if (!Array.isArray(items) || items.length === 0) return []
    const promoted = []
    const favItems = []
    const regularItems = []

    for (let i = 0; i < items.length; ++i) {
        const item = items[i]
        const matches = item.path === targetPath
        const updated = matches
            ? cloneItemWith(item, { favorite: Boolean(isFavorite) })
            : item
        if (updated.favorite) {
            if (matches && isFavorite && !sortByScore) {
                promoted.push(updated)
            } else {
                favItems.push(updated)
            }
        } else {
            regularItems.push(updated)
        }
    }

    if (sortByScore) {
        const combined = promoted.concat(favItems, regularItems)
        combined.sort(compareMostUsedItems)
        return combined
    }

    regularItems.sort(compareRegularItems)
    return promoted.concat(favItems, regularItems)
}

function applyAliasToItems(items, targetPath, aliasText) {
    if (!Array.isArray(items) || items.length === 0) return []
    const cleaned = String(aliasText || "").trim()
    const updatedList = []

    for (let i = 0; i < items.length; ++i) {
        const item = items[i]
        if (item.path !== targetPath) {
            updatedList.push(item)
            continue
        }
        const originalName = item.original_name || item.name
        updatedList.push(
            cloneItemWith(item, {
                alias: cleaned,
                name: cleaned.length > 0 ? cleaned : originalName
            })
        )
    }
    return updatedList
}

function applyNoteToItems(items, targetPath, noteText, dueDateText) {
    if (!Array.isArray(items) || items.length === 0) return []
    const cleanedNote = String(noteText || "").trim()
    const cleanedDueDate = String(dueDateText || "").trim()
    const updatedList = []

    for (let i = 0; i < items.length; ++i) {
        const item = items[i]
        if (item.path !== targetPath) {
            updatedList.push(item)
            continue
        }
        updatedList.push(
            cloneItemWith(item, {
                note: cleanedNote,
                due_date: cleanedDueDate
            })
        )
    }
    return updatedList
}

function applyPinnedMetaToItems(items, targetPath, noteText, dueDateText) {
    return applyNoteToItems(items, targetPath, noteText, dueDateText)
}

function reorderItemsByPaths(items, orderedPaths) {
    if (!Array.isArray(items) || items.length === 0) return []
    const byPath = ({})
    for (let i = 0; i < items.length; ++i) {
        byPath[items[i].path] = items[i]
    }
    const reordered = []
    const seen = ({})
    for (let i = 0; i < orderedPaths.length; ++i) {
        const path = orderedPaths[i]
        if (byPath[path] && !seen[path]) {
            reordered.push(byPath[path])
            seen[path] = true
        }
    }
    for (let i = 0; i < items.length; ++i) {
        if (!seen[items[i].path]) {
            reordered.push(items[i])
        }
    }
    return reordered
}

function applyPinnedToggleToItems(pinnedItems, targetPath, shouldPin, fallbackItem) {
    const current = Array.isArray(pinnedItems) ? pinnedItems : []
    if (!shouldPin) {
        const remaining = []
        for (let i = 0; i < current.length; ++i) {
            if (current[i].path !== targetPath) {
                remaining.push(current[i])
            }
        }
        return remaining
    }

    for (let i = 0; i < current.length; ++i) {
        if (current[i].path === targetPath) {
            return current.slice()
        }
    }

    const updated = current.slice()
    if (fallbackItem) {
        updated.push(cloneItemWith(fallbackItem, { favorite: false }))
    }
    return updated
}

function removeItemByPath(items, targetPath) {
    if (!Array.isArray(items) || items.length === 0) return []
    const remaining = []
    for (let i = 0; i < items.length; ++i) {
        if (items[i].path !== targetPath) {
            remaining.push(items[i])
        }
    }
    return remaining
}

function normalizeItemList(rawList, defaultKind) {
    const out = []
    if (!rawList) return out
    for (let i = 0; i < rawList.length; ++i) {
        const item = rawList[i]
        out.push({
            name: String(item.name || ""),
            original_name: String(item.original_name || item.name || ""),
            alias: String(item.alias || ""),
            path: String(item.path || ""),
            kind: String(item.kind || defaultKind),
            exists: item.exists !== false,
            favorite: Boolean(item.favorite),
            url: String(item.url || ""),
            timestamp: Number(item.timestamp || 0),
            score: Number(item.score || 0),
            base_order: i,
            is_git: Boolean(item.is_git),
            git_branch: String(item.git_branch || ""),
            note: String(item.note || ""),
            due_date: String(item.due_date || "")
        })
    }
    return out
}
