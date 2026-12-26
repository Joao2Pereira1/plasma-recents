.pragma library

const MONTH_SHORT_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
]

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
