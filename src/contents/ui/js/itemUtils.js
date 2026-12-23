.pragma library

const IMAGE_EXTS = {
    png: true, jpg: true, jpeg: true, webp: true, gif: true,
    svg: true, bmp: true, ico: true, tif: true, tiff: true, avif: true
}
const CODE_EXTS = {
    py: true, js: true, mjs: true, cjs: true, ts: true, tsx: true, jsx: true,
    qml: true, c: true, h: true, cpp: true, hpp: true, cc: true, rs: true,
    go: true, java: true, kt: true, cs: true, rb: true, php: true, sh: true,
    bash: true, zsh: true, fish: true, sql: true, html: true, css: true,
    scss: true, json: true, yaml: true, yml: true, toml: true, xml: true,
    ini: true, conf: true, cmake: true, lua: true, dart: true, swift: true
}
const DOCUMENT_EXTS = {
    md: true, markdown: true, txt: true, rst: true, rtf: true, odt: true,
    ods: true, odp: true, doc: true, docx: true, xls: true, xlsx: true,
    ppt: true, pptx: true, csv: true, tex: true, epub: true, org: true
}
const VIDEO_EXTS = {
    mp4: true, mkv: true, webm: true, avi: true, mov: true, flv: true,
    wmv: true, m4v: true
}
const AUDIO_EXTS = {
    mp3: true, wav: true, flac: true, ogg: true, opus: true, m4a: true,
    aac: true, wma: true
}
const ARCHIVE_EXTS = {
    zip: true, tar: true, gz: true, tgz: true, bz2: true, xz: true,
    "7z": true, rar: true, zst: true, deb: true, rpm: true
}
const PROJECT_PALETTE = [
    "#3daee9",
    "#2ecc71",
    "#e67e22",
    "#9b59b6",
    "#e74c3c",
    "#1abc9c",
    "#f39c12",
    "#5c7cfa"
]
const MONTH_SHORT_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
]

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

function stripDiacritics(value) {
    return String(value || "")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
}

function fileExtension(path) {
    const clean = String(path || "").trim()
    const slashIdx = clean.lastIndexOf("/")
    const base = slashIdx >= 0 ? clean.slice(slashIdx + 1) : clean
    const dotIdx = base.lastIndexOf(".")
    if (dotIdx <= 0 || dotIdx === base.length - 1) return ""
    return base.slice(dotIdx + 1).toLowerCase()
}

function fileCategory(path, kind) {
    const value = normalizedKind(kind)
    if (value === "workspace") return "workspace"
    if (isFolderKind(value)) return "folder"

    const ext = fileExtension(path)
    if (ext === "pdf") return "pdf"
    if (IMAGE_EXTS[ext]) return "image"
    if (CODE_EXTS[ext]) return "code"
    if (DOCUMENT_EXTS[ext]) return "document"
    if (VIDEO_EXTS[ext]) return "video"
    if (AUDIO_EXTS[ext]) return "audio"
    if (ARCHIVE_EXTS[ext]) return "archive"
    return "file"
}

function categoryLabel(path, kind) {
    const cat = fileCategory(path, kind)
    if (cat === "workspace") return "WORKSPACE"
    if (cat === "folder") return "FOLDER"
    if (cat === "pdf") return "PDF"
    if (cat === "image") return "IMAGE"
    if (cat === "code") return "CODE"
    if (cat === "document") return "DOC"
    if (cat === "video") return "VIDEO"
    if (cat === "audio") return "AUDIO"
    if (cat === "archive") return "ARCHIVE"
    return "FILE"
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

function itemIconName(path, kind, isGit) {
    const value = normalizedKind(kind)
    if (value === "workspace") return "folder-development"
    if (isFolderKind(value)) return isGit ? "folder-git" : "folder"

    const ext = fileExtension(path)
    if (ext === "pdf") return "application-pdf"
    if (ext === "md" || ext === "markdown") return "text-markdown"
    if (ext === "py") return "text-x-python"
    if (ext === "js" || ext === "mjs" || ext === "ts" || ext === "tsx") {
        return "application-javascript"
    }
    if (ext === "json" || ext === "yaml" || ext === "yml" || ext === "toml") {
        return "application-json"
    }
    if (ext === "sh" || ext === "bash" || ext === "zsh") {
        return "text-x-script"
    }
    if (ext === "html" || ext === "xml" || ext === "css" || ext === "qml") {
        return "text-html"
    }
    if (IMAGE_EXTS[ext]) return "image-x-generic"
    if (CODE_EXTS[ext]) return "text-x-script"
    if (DOCUMENT_EXTS[ext]) return "x-office-document"
    if (VIDEO_EXTS[ext]) return "video-x-generic"
    if (AUDIO_EXTS[ext]) return "audio-x-generic"
    if (ARCHIVE_EXTS[ext]) return "package-x-generic"
    return "text-x-generic"
}

function projectAccentColor(path) {
    const text = String(path || "")
    let hash = 2166136261
    for (let i = 0; i < text.length; ++i) {
        hash ^= text.charCodeAt(i)
        hash = (hash * 16777619) >>> 0
    }
    return PROJECT_PALETTE[hash % PROJECT_PALETTE.length]
}

function isValidCalendarDate(year, month, day) {
    if (year < 1970 || year > 2199) return false
    if (month < 1 || month > 12 || day < 1 || day > 31) return false
    const check = new Date(Date.UTC(year, month - 1, day))
    return check.getUTCFullYear() === year
        && (check.getUTCMonth() + 1) === month
        && check.getUTCDate() === day
}

function padTwoDigits(num) {
    return num < 10 ? "0" + String(num) : String(num)
}

function formatIsoDate(year, month, day) {
    return String(year) + "-" + padTwoDigits(month) + "-" + padTwoDigits(day)
}

function relativeIsoDate(offsetDays, nowDate) {
    const base = nowDate ? new Date(nowDate.getTime()) : new Date()
    const targetUtc = new Date(
        Date.UTC(
            base.getFullYear(),
            base.getMonth(),
            base.getDate() + Number(offsetDays || 0)
        )
    )
    return formatIsoDate(
        targetUtc.getUTCFullYear(),
        targetUtc.getUTCMonth() + 1,
        targetUtc.getUTCDate()
    )
}

function dueDateBadge(dueDateStr, nowDate) {
    const clean = String(dueDateStr || "").trim()
    if (!/^\d{4}-\d{2}-\d{2}$/.test(clean)) {
        return {
            visible: false,
            label: "",
            shortDate: "",
            countdown: "",
            urgency: "normal",
            tooltip: ""
        }
    }
    const parts = clean.split("-")
    const year = Number(parts[0])
    const month = Number(parts[1])
    const day = Number(parts[2])
    if (!isValidCalendarDate(year, month, day)) {
        return {
            visible: false,
            label: "",
            shortDate: "",
            countdown: "",
            urgency: "normal",
            tooltip: ""
        }
    }
    const dueUtc = Date.UTC(year, month - 1, day)
    const now = nowDate || new Date()
    const todayUtc = Date.UTC(
        now.getFullYear(),
        now.getMonth(),
        now.getDate()
    )
    const days = Math.round((dueUtc - todayUtc) / 86400000)
    const shortDate = String(day) + " " + MONTH_SHORT_NAMES[month - 1]

    if (days < 0) {
        const overdueText = "Overdue " + Math.abs(days) + "d"
        return {
            visible: true,
            label: shortDate + " - " + overdueText,
            shortDate: shortDate,
            countdown: overdueText,
            urgency: "overdue",
            tooltip: "Overdue by " + Math.abs(days) + "d (" + clean + ")"
        }
    }
    if (days === 0) {
        return {
            visible: true,
            label: shortDate + " - Today",
            shortDate: shortDate,
            countdown: "Today",
            urgency: "soon",
            tooltip: "Due today (" + clean + ")"
        }
    }
    if (days === 1) {
        return {
            visible: true,
            label: shortDate + " - 1d",
            shortDate: shortDate,
            countdown: "1d",
            urgency: "soon",
            tooltip: "Due tomorrow (" + clean + ")"
        }
    }
    const countdownText = days + "d"
    return {
        visible: true,
        label: shortDate + " - " + countdownText,
        shortDate: shortDate,
        countdown: countdownText,
        urgency: days <= 3 ? "soon" : "normal",
        tooltip: "Due in " + days + " days (" + clean + ")"
    }
}

function parseFlexibleDateInput(rawInput, nowDate) {
    const clean = String(rawInput || "").trim()
    if (!clean) {
        return { valid: true, iso: "", preview: "", error: "" }
    }

    const now = nowDate || new Date()
    const todayYear = now.getFullYear()
    const todayMonth = now.getMonth() + 1
    const todayDay = now.getDate()
    const todayUtc = Date.UTC(todayYear, todayMonth - 1, todayDay)

    let year = 0
    let month = 0
    let day = 0

    const isoMatch = /^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$/.exec(clean)
    const dayMonthMatch = /^(\d{1,2})[-/](\d{1,2})$/.exec(clean)
    const dayOnlyMatch = /^(\d{1,2})$/.exec(clean)

    if (isoMatch) {
        year = Number(isoMatch[1])
        month = Number(isoMatch[2])
        day = Number(isoMatch[3])
    } else if (dayMonthMatch) {
        day = Number(dayMonthMatch[1])
        month = Number(dayMonthMatch[2])
        year = todayYear
        if (isValidCalendarDate(year, month, day)) {
            if (Date.UTC(year, month - 1, day) < todayUtc) {
                year += 1
            }
        }
    } else if (dayOnlyMatch) {
        day = Number(dayOnlyMatch[1])
        year = todayYear
        month = todayMonth
        if (day < todayDay) {
            month += 1
            if (month > 12) {
                month = 1
                year += 1
            }
        }
    } else {
        return {
            valid: false,
            iso: "",
            preview: "",
            error: "Use YYYY-MM-DD, DD/MM, or day number (e.g. 20)"
        }
    }

    if (!isValidCalendarDate(year, month, day)) {
        return {
            valid: false,
            iso: "",
            preview: "",
            error: "Invalid calendar date."
        }
    }

    const iso = formatIsoDate(year, month, day)
    const info = dueDateBadge(iso, now)
    const preview = "→ " + String(day) + " " + MONTH_SHORT_NAMES[month - 1]
        + " " + String(year) + " - " + info.countdown
    return { valid: true, iso: iso, preview: preview, error: "" }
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
                if (val === "note" || val === "notes" || val === "nota" || val === "notas") {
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
    let results = []

    for (let i = 0; i < items.length; ++i) {
        let item = items[i]
        const itemCat = fileCategory(item.path, item.kind)
        const itemExt = fileExtension(item.path)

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

        if (effectiveTime && !matchesTimeWindow(item.timestamp, effectiveTime, nowMs)) {
            continue
        }

        if (parsed.hasNote && !String(item.note || "").trim()) {
            continue
        }

        if (parsed.hasDue && !String(item.due_date || "").trim()) {
            continue
        }

        const haystack = stripDiacritics(
            item.name + " " + (item.original_name || "") + " " + item.path + " " + (item.note || "")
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

        let nameMatch = fuzzyMatch(fuzzyQuery, item.name)
        let origMatch = item.original_name
            ? fuzzyMatch(fuzzyQuery, item.original_name)
            : { match: false, score: -1 }
        let pathMatch = fuzzyMatch(fuzzyQuery, item.path)
        let noteMatch = item.note
            ? fuzzyMatch(fuzzyQuery, item.note)
            : { match: false, score: -1 }

        if (nameMatch.match || origMatch.match || pathMatch.match || noteMatch.match) {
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

function applyPinnedMetaToItems(items, targetPath, noteText, dueDateText) {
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

function normalizeItemList(rawList, defaultKind) {
    let out = []
    if (!rawList) return out
    for (let i = 0; i < rawList.length; ++i) {
        let item = rawList[i]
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
