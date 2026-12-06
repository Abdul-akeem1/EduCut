/** Formats seconds as m:ss (or h:mm:ss for long videos). */
export function formatDuration(totalSeconds: number): string {
  const s = Math.max(0, Math.round(totalSeconds))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = String(s % 60).padStart(2, '0')
  return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${sec}` : `${m}:${sec}`
}

const FILE_SIZE_UNITS = ['bytes', 'KB', 'MB', 'GB'] as const

/** Formats a file size the way Windows Explorer does, e.g. "48.3 MB". */
export function formatFileSize(bytes: number): string {
  let size = Math.max(0, bytes)
  let unit = 0
  while (size >= 1024 && unit < FILE_SIZE_UNITS.length - 1) {
    size /= 1024
    unit += 1
  }
  const shown = unit === 0 ? String(size) : size.toFixed(1)
  return `${shown} ${FILE_SIZE_UNITS[unit]}`
}

/** A file name without its extension, e.g. "my talk.final" from "my talk.final.mp4". */
export function fileBaseName(name: string): string {
  const dot = name.lastIndexOf('.')
  return dot > 0 ? name.slice(0, dot) : name
}

/** "1 caption" or "2 captions". */
export function plural(count: number, singular: string, pluralForm = `${singular}s`): string {
  return `${count} ${count === 1 ? singular : pluralForm}`
}
