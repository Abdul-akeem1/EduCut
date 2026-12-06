import { useCallback, useEffect, useState } from 'react'

interface LocalFile {
  file: File
  /** A temporary browser URL for previewing the file. */
  url: string
}

/**
 * The video the student has chosen, with a preview URL. The file never leaves
 * this computer until it is checked, and each URL is released once replaced.
 */
export function useLocalFile() {
  const [chosen, setChosen] = useState<LocalFile | null>(null)

  useEffect(() => {
    return () => {
      if (chosen) URL.revokeObjectURL(chosen.url)
    }
  }, [chosen])

  const choose = useCallback((file: File | null) => {
    setChosen(file ? { file, url: URL.createObjectURL(file) } : null)
  }, [])

  return { file: chosen?.file ?? null, previewUrl: chosen?.url ?? null, choose }
}
