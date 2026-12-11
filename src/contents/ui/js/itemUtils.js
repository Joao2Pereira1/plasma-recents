.pragma library

function normalizedKind(kind) {
    return String(kind || "").toLowerCase().trim()
}

function isFolderKind(kind) {
    const value = normalizedKind(kind)
    return value === "folder"
        || value === "project"
        || value === "pasta"
        || value === "projeto"
}

function kindLabel(kind) {
    const value = normalizedKind(kind)
    if (value === "workspace") return "Workspace"
    if (isFolderKind(value)) return "Folder"
    if (value === "file" || value === "ficheiro") return "File"
    return kind || "Item"
}

function kindIconName(kind) {
    const value = normalizedKind(kind)
    if (value === "workspace") return "folder-development"
    if (isFolderKind(value)) return "folder"
    return "text-x-generic"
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
        return hours + " h ago"
    }
    const days = Math.floor(diff / 86400)
    if (days === 1) return "yesterday"
    if (days < 30) return days + " days ago"
    return new Date(ts * 1000).toLocaleDateString()
}

function lastRefreshLabel(lastRefreshMs, nowMs) {
    if (!lastRefreshMs || lastRefreshMs <= 0) return ""
    const seconds = Math.max(0, Math.floor((nowMs - lastRefreshMs) / 1000))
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

function fuzzyMatch(query, target) {
    query = String(query || "").toLowerCase()
    target = String(target || "").toLowerCase()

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
    for (let i = 0; i < items.length; ++i) {
        let item = items[i]
        let nameMatch = fuzzyMatch(query, item.name)
        let pathMatch = fuzzyMatch(query, item.path)

        if (nameMatch.match || pathMatch.match) {
            let finalScore = nameMatch.match
                ? nameMatch.score * 1.5
                : pathMatch.score
            results.push({ item: item, score: finalScore })
        }
    }

    results.sort(function(a, b) { return b.score - a.score })
    return results.map(function(entry) { return entry.item })
}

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
