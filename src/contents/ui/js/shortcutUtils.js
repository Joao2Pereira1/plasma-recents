.pragma library

var DEFAULT_SHORTCUTS = {
    focus_search: "Ctrl+F",
    refresh: "F5",
    preview: "Space",
    copy_path: "Ctrl+Shift+C",
    copy_content: "Ctrl+Alt+C",
    edit_note: "Ctrl+E",
    toggle_favorite: "Ctrl+D",
    unpin_selected: "Delete",
    next_tab: "Ctrl+Tab",
    prev_tab: "Ctrl+Shift+Tab"
}

var SHORTCUT_DEFINITIONS = [
    {
        key: "focus_search",
        label: "Focus search bar",
        description: "Focus and select the search input field",
        defaultSequence: DEFAULT_SHORTCUTS.focus_search
    },
    {
        key: "refresh",
        label: "Refresh lists",
        description: "Force-refresh all recent sources and Open With apps",
        defaultSequence: DEFAULT_SHORTCUTS.refresh
    },
    {
        key: "preview",
        label: "Quick preview",
        description: "Toggle quick preview for the selected item",
        defaultSequence: DEFAULT_SHORTCUTS.preview
    },
    {
        key: "copy_path",
        label: "Copy item path",
        description: "Copy the selected item's full path to the clipboard",
        defaultSequence: DEFAULT_SHORTCUTS.copy_path
    },
    {
        key: "copy_content",
        label: "Copy content / file list",
        description: "Copy text file content or folder file names",
        defaultSequence: DEFAULT_SHORTCUTS.copy_content
    },
    {
        key: "edit_note",
        label: "Edit note / deadline",
        description: "Open the note and due-date editor for the selected item",
        defaultSequence: DEFAULT_SHORTCUTS.edit_note
    },
    {
        key: "toggle_favorite",
        label: "Toggle favorite",
        description: "Add or remove the selected item from Favorites",
        defaultSequence: DEFAULT_SHORTCUTS.toggle_favorite
    },
    {
        key: "unpin_selected",
        label: "Remove from Pinned",
        description: "Remove the selected item while on the Pinned tab",
        defaultSequence: DEFAULT_SHORTCUTS.unpin_selected
    },
    {
        key: "next_tab",
        label: "Next visible tab",
        description: "Switch to the next visible tab in the popup",
        defaultSequence: DEFAULT_SHORTCUTS.next_tab
    },
    {
        key: "prev_tab",
        label: "Previous visible tab",
        description: "Switch to the previous visible tab in the popup",
        defaultSequence: DEFAULT_SHORTCUTS.prev_tab
    }
]

function normalizeShortcut(sequence) {
    const cleaned = String(sequence || "").trim()
    if (!cleaned) return ""
    const parts = cleaned.split("+").map(function(part) {
        return part.trim().toLowerCase()
    }).filter(function(part) {
        return part.length > 0
    })
    return parts.join("+")
}

function isTypingSensitiveShortcut(sequence) {
    const normalized = normalizeShortcut(sequence)
    if (!normalized) return false
    const parts = normalized.split("+")
    const hasModifier = parts.some(function(part) {
        return part === "ctrl" || part === "alt" || part === "meta"
    })
    if (hasModifier) return false

    const key = parts[parts.length - 1]
    if (key === "space"
            || key === "delete"
            || key === "del"
            || key === "backspace"
            || key === "return"
            || key === "enter") {
        return true
    }
    return key.length === 1
}

function resolveShortcuts(configObj) {
    const resolved = ({})
    const keys = Object.keys(DEFAULT_SHORTCUTS)
    for (let i = 0; i < keys.length; ++i) {
        resolved[keys[i]] = DEFAULT_SHORTCUTS[keys[i]]
    }
    if (!configObj || typeof configObj !== "object") {
        return resolved
    }

    const legacyPreview = String(configObj.preview_shortcut || "").trim()
    if (legacyPreview.length > 0) {
        resolved.preview = legacyPreview
    }

    const rawShortcuts = configObj.shortcuts
    if (rawShortcuts && typeof rawShortcuts === "object") {
        for (let i = 0; i < keys.length; ++i) {
            const key = keys[i]
            const custom = String(rawShortcuts[key] || "").trim()
            if (custom.length > 0) {
                resolved[key] = custom
            }
        }
    }
    return resolved
}

function findShortcutConflicts(shortcutsMap) {
    const byNormalized = ({})
    const keys = Object.keys(DEFAULT_SHORTCUTS)

    for (let i = 0; i < keys.length; ++i) {
        const key = keys[i]
        const seq = shortcutsMap && shortcutsMap[key] !== undefined
            ? shortcutsMap[key]
            : DEFAULT_SHORTCUTS[key]
        const norm = normalizeShortcut(seq)
        if (!norm) continue
        if (!byNormalized[norm]) {
            byNormalized[norm] = []
        }
        byNormalized[norm].push(key)
    }

    const conflicts = ({})
    const normalizedKeys = Object.keys(byNormalized)
    for (let i = 0; i < normalizedKeys.length; ++i) {
        const group = byNormalized[normalizedKeys[i]]
        if (group.length > 1) {
            for (let j = 0; j < group.length; ++j) {
                const actionKey = group[j]
                conflicts[actionKey] = group.filter(function(other) {
                    return other !== actionKey
                })
            }
        }
    }
    return conflicts
}
