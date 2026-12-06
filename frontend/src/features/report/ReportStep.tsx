import { useRef, useState } from 'react'
import { Download, Printer } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { describeRequirements } from '@/features/requirements/form'
import { exportCaptions } from '@/lib/api'
import { saveFile } from '@/lib/download'
import { fileBaseName, formatDuration, plural } from '@/lib/format'
import type { AnalysisResult, CaptionFormat, CaptionSegment, Requirements } from '@/types/analysis'
import { CheckCard } from './CheckCard'
import { STATUS_STYLES } from './status'
import { summarise, type Summary } from './summary'

const CAPTION_FORMATS: CaptionFormat[] = ['srt', 'vtt']

interface Props {
  result: AnalysisResult
  finishedAt: number
  file: File
  previewUrl: string | null
  requirements: Requirements
  onCheckAnother: () => void
  onChangeRequirements: () => void
}

export function ReportStep({
  result,
  finishedAt,
  file,
  previewUrl,
  requirements,
  onCheckAnother,
  onChangeRequirements,
}: Props) {
  const player = useRef<HTMLVideoElement>(null)
  const checkedAt = new Date(finishedAt).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })

  function jumpTo(seconds: number) {
    const video = player.current
    if (!video) return
    video.currentTime = seconds
    video.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' })
    video.focus()
  }

  return (
    <div className="space-y-6">
      <OverallResult summary={summarise(result.checks)} />

      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        <dt className="text-muted-foreground">Video</dt>
        <dd className="break-all">{file.name}</dd>
        <dt className="text-muted-foreground">Length</dt>
        <dd>{formatDuration(result.durationSeconds)}</dd>
        <dt className="text-muted-foreground">Checked against</dt>
        <dd>{describeRequirements(requirements).join(' · ')}</dd>
        <dt className="text-muted-foreground">Checked</dt>
        <dd>{checkedAt}</dd>
      </dl>

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,24rem)]">
        <div className="space-y-8">
          <section aria-labelledby="checks-heading">
            <h2 id="checks-heading" className="text-lg font-semibold">
              Requirements
            </h2>
            <ul className="mt-3 space-y-3">
              {result.checks.map((check) => (
                <li key={check.id}>
                  <CheckCard check={check} onJump={previewUrl ? jumpTo : undefined} />
                </li>
              ))}
            </ul>
          </section>
          <CaptionsPanel captions={result.captions} videoName={file.name} />
        </div>

        {previewUrl && (
          <video
            ref={player}
            src={previewUrl}
            controls
            tabIndex={0} // so "Go to" can move keyboard focus here in every browser
            preload="metadata"
            aria-label={`Preview of ${file.name}`}
            className="w-full rounded-lg bg-black lg:sticky lg:top-4 print:hidden"
          />
        )}
      </div>

      <div className="space-y-2 border-t pt-4 print:hidden">
        <div className="flex flex-wrap gap-2">
          <Button onClick={() => window.print()}>
            <Printer aria-hidden />
            Save report as PDF
          </Button>
          <Button variant="outline" onClick={onCheckAnother}>
            Check another video
          </Button>
          <Button variant="outline" onClick={onChangeRequirements}>
            Change requirements
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">To save a PDF, choose “Save as PDF” as the printer.</p>
      </div>
    </div>
  )
}

function OverallResult({ summary }: { summary: Summary }) {
  const style = summary.status ? STATUS_STYLES[summary.status] : null
  const Icon = style?.Icon

  return (
    <section aria-labelledby="overall-heading" className={`rounded-xl border border-l-4 p-4 ${style?.border ?? ''}`}>
      <h2 id="overall-heading" className="flex items-center gap-2 text-xl font-semibold">
        {Icon && <Icon aria-hidden className="size-6 shrink-0" />}
        {summary.title}
      </h2>
      <p className="mt-1 text-muted-foreground">{summary.detail}</p>
    </section>
  )
}

function CaptionsPanel({ captions, videoName }: { captions: CaptionSegment[]; videoName: string }) {
  const [saving, setSaving] = useState<CaptionFormat | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function download(format: CaptionFormat) {
    setSaving(format)
    setError(null)
    try {
      saveFile(await exportCaptions(captions, format), `${fileBaseName(videoName)}.${format}`)
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : String(failure))
    } finally {
      setSaving(null)
    }
  }

  return (
    <section aria-labelledby="captions-heading" className="space-y-3">
      <h2 id="captions-heading" className="text-lg font-semibold">
        Captions
      </h2>
      {captions.length === 0 ? (
        <p className="text-sm">No speech was found, so there are no captions to download.</p>
      ) : (
        <>
          <p className="text-sm text-muted-foreground">
            {plural(captions.length, 'caption')} generated automatically. They can contain errors, so open “Show the
            captions” and read them through while you watch the video.
          </p>
          <div className="flex flex-wrap gap-2 print:hidden">
            {CAPTION_FORMATS.map((format) => (
              <Button key={format} variant="outline" onClick={() => download(format)} disabled={saving !== null}>
                <Download aria-hidden />
                Download {format.toUpperCase()}
              </Button>
            ))}
          </div>
          {error && (
            <p role="alert" className="text-sm font-medium text-destructive">
              {error}
            </p>
          )}
          <details className="rounded-lg border p-3 print:hidden">
            <summary className="cursor-pointer text-sm font-medium">Show the captions</summary>
            <ol className="mt-3 space-y-2 text-sm">
              {captions.map((caption, index) => (
                <li key={index} className="flex gap-3">
                  <span className="w-14 shrink-0 text-muted-foreground tabular-nums">
                    {formatDuration(caption.start)}
                  </span>
                  <span>{caption.text}</span>
                </li>
              ))}
            </ol>
          </details>
        </>
      )}
    </section>
  )
}
