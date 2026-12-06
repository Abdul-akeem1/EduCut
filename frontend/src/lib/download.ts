// Long enough for the browser to start the download before the URL is released
const RELEASE_AFTER_MS = 10_000

/** Saves a file to the student's Downloads folder. Nothing is uploaded. */
export function saveFile(file: Blob, fileName: string): void {
  const url = URL.createObjectURL(file)
  const link = document.createElement('a')
  link.href = url
  link.download = fileName
  document.body.append(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), RELEASE_AFTER_MS)
}
