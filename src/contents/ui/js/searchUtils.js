.pragma library
.import "itemUtils.js" as ItemUtils

// Extensible synonym tables (PT + EN) for structured search filters.
const TYPE_FILTER_ALIASES = {
    pdf: "pdf",
    image: "image",
    images: "image",
    img: "image",
    imagem: "image",
    imagens: "image",
    code: "code",
    codigo: "code",
    dev: "code",
    document: "document",
    documents: "document",
    doc: "document",
    docs: "document",
    documento: "document",
    documentos: "document",
    video: "video",
    videos: "video",
    audio: "audio",
    musica: "audio",
    music: "audio",
    archive: "archive",
    archives: "archive",
    arquivo: "archive",
    arquivos: "archive",
    zip: "archive",
    folder: "folder",
    folders: "folder",
    dir: "folder",
    pasta: "folder",
    pastas: "folder",
    workspace: "workspace",
    file: "file",
    ficheiro: "file"
}

const TIME_FILTER_ALIASES = {
    "1h": "1h",
    hour: "1h",
    hora: "1h",
    today: "today",
    hoje: "today",
    "24h": "today",
    yesterday: "yesterday",
    ontem: "yesterday",
    week: "7d",
    semana: "7d",
    "7d": "7d",
    month: "30d",
    mes: "30d",
    "30d": "30d"
}

function stripDiacritics(value) {
    return String(value || "")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
}

function parseSearchQuery(rawQuery) {
    const parsed = {
        extensions: [],
        types: [],
        timeFilter: "",
        projects: [],
        excludes: [],
        hasNote: false,
        hasDue: false,
        fuzzyTerms: []
    }
    const tokens = String(rawQuery || "").trim().split(/\s+/)
    for (let i = 0; i < tokens.length; ++i) {
        const token = tokens[i]
        if (!token) continue

        if (token.length > 1 && token[0] === "-") {
            parsed.excludes.push(stripDiacritics(token.slice(1)))
            continue
        }

        const colonIdx = token.indexOf(":")
        if (colonIdx > 0 && colonIdx < token.length - 1) {
            const key = stripDiacritics(token.slice(0, colonIdx))
            const val = stripDiacritics(token.slice(colonIdx + 1))

            if (key === "ext") {
                const cleanExt = val.replace(/^\./, "")
                if (cleanExt) parsed.extensions.push(cleanExt)
                continue
            }
            if (key === "tipo" || key === "type") {
                const mappedType = TYPE_FILTER_ALIASES[val] || val
                if (mappedType) parsed.types.push(mappedType)
                continue
            }
            if (key === "modificado" || key === "modified" || key === "time") {
                const mappedTime = TIME_FILTER_ALIASES[val] || ""
                if (mappedTime) parsed.timeFilter = mappedTime
                continue
            }
            if (key === "projeto" || key === "project") {
                if (val) parsed.projects.push(val)
                continue
            }
            if (key === "has" || key === "tem") {
                if (val === "note" || val === "notes"
                        || val === "nota" || val === "notas") {
                    parsed.hasNote = true
                    continue
                }
                if (val === "due" || val === "deadline" || val === "prazo") {
                    parsed.hasDue = true
                    continue
                }
            }
        }

        parsed.fuzzyTerms.push(token)
    }
    return parsed
}

function matchesTimeWindow(timestampSec, timeFilter, nowMs) {
    if (!timeFilter) return true
    const ts = Number(timestampSec || 0)
    if (ts <= 0) return false

    const nowSec = Math.floor((nowMs || Date.now()) / 1000)
    const diff = nowSec - ts
    if (diff < 0) return true

    if (timeFilter === "1h") return diff <= 3600
    if (timeFilter === "today") {
        const now = new Date(nowMs || Date.now())
        const startOfTodaySec = Math.floor(
            new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()
                / 1000
        )
        return ts >= startOfTodaySec
    }
    if (timeFilter === "yesterday") {
        const now = new Date(nowMs || Date.now())
        const startOfTodaySec = Math.floor(
            new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()
                / 1000
        )
        return ts >= startOfTodaySec - 86400 && ts < startOfTodaySec
    }
    if (timeFilter === "7d") return diff <= 7 * 86400
    if (timeFilter === "30d") return diff <= 30 * 86400
    return true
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

function searchItems(query, items, activeTypeFilter, activeTimeFilter) {
    const typeChip = String(activeTypeFilter || "").trim().toLowerCase()
    const timeChip = String(activeTimeFilter || "").trim().toLowerCase()
    const rawQuery = String(query || "").trim()

    if (!rawQuery && !typeChip && !timeChip) return items

    const parsed = parseSearchQuery(rawQuery)
    const fuzzyQuery = parsed.fuzzyTerms.join(" ")
    const effectiveTime = parsed.timeFilter || timeChip
    const nowMs = Date.now()
    const results = []

    for (let i = 0; i < items.length; ++i) {
        const item = items[i]
        const itemCat = ItemUtils.fileCategory(item.path, item.kind)
        const itemExt = ItemUtils.fileExtension(item.path)

        if (typeChip && itemCat !== typeChip) continue

        if (parsed.types.length > 0) {
            let typeOk = true
            for (let t = 0; t < parsed.types.length; ++t) {
                if (itemCat !== parsed.types[t]) {
                    typeOk = false
                    break
                }
            }
            if (!typeOk) continue
        }

        if (parsed.extensions.length > 0) {
            let extOk = false
            for (let e = 0; e < parsed.extensions.length; ++e) {
                if (itemExt === parsed.extensions[e]) {
                    extOk = true
                    break
                }
            }
            if (!extOk) continue
        }

        if (effectiveTime
                && !matchesTimeWindow(item.timestamp, effectiveTime, nowMs)) {
            continue
        }

        if (parsed.hasNote && !String(item.note || "").trim()) {
            continue
        }

        if (parsed.hasDue && !String(item.due_date || "").trim()) {
            continue
        }

        const haystack = stripDiacritics(
            item.name + " " + (item.original_name || "")
            + " " + item.path + " " + (item.note || "")
        )

        if (parsed.projects.length > 0) {
            const segments = stripDiacritics(item.path).split("/")
            let projOk = true
            for (let p = 0; p < parsed.projects.length; ++p) {
                const needle = parsed.projects[p]
                let foundSeg = false
                for (let s = 0; s < segments.length; ++s) {
                    if (segments[s].indexOf(needle) !== -1) {
                        foundSeg = true
                        break
                    }
                }
                if (!foundSeg) {
                    projOk = false
                    break
                }
            }
            if (!projOk) continue
        }

        if (parsed.excludes.length > 0) {
            let excluded = false
            for (let x = 0; x < parsed.excludes.length; ++x) {
                if (haystack.indexOf(parsed.excludes[x]) !== -1) {
                    excluded = true
                    break
                }
            }
            if (excluded) continue
        }

        if (!fuzzyQuery) {
            results.push({ item: item, score: 0, order: i })
            continue
        }

        const nameMatch = fuzzyMatch(fuzzyQuery, item.name)
        const origMatch = item.original_name
            ? fuzzyMatch(fuzzyQuery, item.original_name)
            : { match: false, score: -1 }
        const pathMatch = fuzzyMatch(fuzzyQuery, item.path)
        const noteMatch = item.note
            ? fuzzyMatch(fuzzyQuery, item.note)
            : { match: false, score: -1 }

        if (nameMatch.match || origMatch.match
                || pathMatch.match || noteMatch.match) {
            let best = -1e9
            if (nameMatch.match) best = Math.max(best, nameMatch.score * 1.5)
            if (origMatch.match) best = Math.max(best, origMatch.score * 1.3)
            if (noteMatch.match) best = Math.max(best, noteMatch.score * 1.2)
            if (pathMatch.match) best = Math.max(best, pathMatch.score)
            results.push({ item: item, score: best, order: i })
        }
    }

    if (fuzzyQuery) {
        results.sort(function(a, b) { return b.score - a.score })
    }
    return results.map(function(entry) { return entry.item })
}

function findMatchesInOtherTabs(
    query,
    tabEntries,
    currentTabIndex,
    activeTypeFilter,
    activeTimeFilter
) {
    const rawQuery = String(query || "").trim()
    const typeChip = String(activeTypeFilter || "").trim()
    const timeChip = String(activeTimeFilter || "").trim()
    if (!rawQuery && !typeChip && !timeChip) return []

    const matches = []
    if (!Array.isArray(tabEntries)) return matches

    for (let i = 0; i < tabEntries.length; ++i) {
        const tab = tabEntries[i]
        if (!tab || !tab.visible || tab.tabIndex === currentTabIndex) continue
        const items = Array.isArray(tab.items) ? tab.items : []
        if (items.length === 0) continue
        const found = searchItems(
            rawQuery,
            items,
            activeTypeFilter,
            activeTimeFilter
        )
        if (found.length > 0) {
            matches.push({
                tabIndex: tab.tabIndex,
                label: tab.label,
                count: found.length
            })
        }
    }
    return matches
}
