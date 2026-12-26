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
