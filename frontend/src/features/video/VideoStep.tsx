import { useEffect, useRef, useState, type DragEvent } from 'react'
import { CircleAlert, LoaderCircle, Upload } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { describeRequirements } from '@/features/requirements/form'
import { formatDuration, formatFileSize } from '@/lib/format'
import type { Requirements } from '@/types/analysis'
import type { AnalysisState } from './useAnalysis'

interface Props {
  requirements: Requirements
  file: File | null
  previewUrl: string | null
  analysis: AnalysisState
  onFileChange: (file: File) => void
  onCheck: () => void
  onCancel: () => void
  onViewReport: () => void
  onChangeRequirements: () => void
}

export function VideoStep({
  requirements,
  file,
  previewUrl,
  analysis,
  onFileChange,
  onCheck,
  onCancel,
  onViewReport,
  onChangeRequirements,
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const running = analysis.status === 'running'
  const chooseFile = () => inputRef.current?.click()

  function drop(event: DragEvent) {
    event.preventDefault()
    setDragging(false)
    const dropped = event.dataTransfer.files[0]
    if (dropped && !running) onFileChange(dropped)
  }

  return (
    <div className="max-w-3xl space-y-6">
      <p className="text-sm text-muted-foreground">
        Checking against: {describeRequirements(requirements).join(' · ')}.{' '}
        <Button variant="link" className="h-auto p-0" onClick={onChangeRequirements} disabled={running}>
          Change requirements
        </Button>
      </p>

      <input
        ref={inputRef}
        type="file"
        accept="video/*"
        hidden
        aria-label="Video file"
        onChange={(event) => {
          const chosen = event.target.files?.[0]
          if (chosen) onFileChange(chosen)
          event.target.value = '' // so choosing the same file again still counts
        }}
      />

      <div
        onDragOver={(event) => {
          event.preventDefault()
          if (!running) setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={drop}
        className={`rounded-xl border-2 border-dashed p-6 transition-colors ${
          dragging ? 'border-primary bg-muted' : 'border-border'
        }`}
      >
        {file ? (
          <div className="grid gap-4 sm:grid-cols-2">
            {previewUrl && (
              <video
                src={previewUrl}
                controls
                preload="metadata"
                aria-label={`Preview of ${file.name}`}
                className="w-full rounded-lg bg-black"
              />
            )}
            <div className="space-y-3">
              <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                <dt className="text-muted-foreground">File</dt>
                <dd className="break-all font-medium">{file.name}</dd>
                <dt className="text-muted-foreground">Size</dt>
                <dd>{formatFileSize(file.size)}</dd>
                <dt className="text-muted-foreground">Type</dt>
                <dd>{file.type || 'Unknown'}</dd>
              </dl>
              <Button variant="outline" onClick={chooseFile} disabled={running}>
                Choose a different video
              </Button>
              <p className="text-xs text-muted-foreground">Or drag another video here.</p>
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-2 py-6 text-center">
            <Upload aria-hidden className="size-8 text-muted-foreground" />
            <p className="font-medium">Drag your video here</p>
            <p className="text-sm text-muted-foreground">or</p>
            <Button onClick={chooseFile}>Choose a video</Button>
          </div>
        )}
      </div>

      <p className="text-xs text-muted-foreground">
        Your video is checked on this computer and is never changed.
      </p>

      {file && (
        <AnalysisPanel
          state={analysis}
          onCheck={onCheck}
          onCancel={onCancel}
          onChooseAnother={chooseFile}
          onViewReport={onViewReport}
        />
      )}
    </div>
  )
}

interface AnalysisPanelProps {
  state: AnalysisState
  onCheck: () => void
  onCancel: () => void
  onChooseAnother: () => void
  onViewReport: () => void
}

function AnalysisPanel({ state, onCheck, onCancel, onChooseAnother, onViewReport }: AnalysisPanelProps) {
  const nextAction = useRef<HTMLButtonElement>(null)

  // The Cancel button disappears when a check stops, so keep keyboard focus nearby
  useEffect(() => {
    if (state.status === 'cancelled' || state.status === 'failed') nextAction.current?.focus()
  }, [state.status])

  switch (state.status) {
    case 'running':
      return (
        <div className="space-y-3 rounded-xl border p-4">
          <div className="flex items-center gap-2">
            <LoaderCircle aria-hidden className="size-5 animate-spin" />
            <p role="status" className="font-medium">
              Checking your video…
            </p>
            <Elapsed since={state.startedAt} />
          </div>
          <p className="text-sm text-muted-foreground">
            EduCut is reading the length and generating captions. A long video can take a few minutes.
          </p>
          <Button variant="outline" onClick={onCancel}>
            Cancel
          </Button>
        </div>
      )
    case 'failed':
      return (
        <div role="alert" className="space-y-3 rounded-xl border border-destructive/50 p-4">
          <p className="flex items-center gap-2 font-medium text-destructive">
            <CircleAlert aria-hidden className="size-5" />
            This video could not be checked
          </p>
          <p className="text-sm">{state.message}</p>
          <div className="flex flex-wrap gap-2">
            <Button ref={nextAction} onClick={onCheck}>
              Try again
            </Button>
            <Button variant="outline" onClick={onChooseAnother}>
              Choose a different video
            </Button>
          </div>
        </div>
      )
    case 'done':
      return (
        <div className="flex flex-wrap items-center gap-2">
          <p className="mr-2 text-sm">This video has been checked.</p>
          <Button onClick={onViewReport}>View the report</Button>
          <Button variant="outline" onClick={onCheck}>
            Check again
          </Button>
        </div>
      )
    default:
      return (
        <div className="flex flex-wrap items-center gap-3">
          <Button ref={nextAction} size="lg" onClick={onCheck}>
            Check my video
          </Button>
          {state.status === 'cancelled' && (
            <p role="status" className="text-sm text-muted-foreground">
              Check cancelled.
            </p>
          )}
        </div>
      )
  }
}

/** Seconds since the check started, so a long wait doesn't look frozen. */
function Elapsed({ since }: { since: number }) {
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])

  return (
    <span className="text-sm text-muted-foreground tabular-nums">
      {formatDuration(Math.floor((now - since) / 1000))}
    </span>
  )
}
