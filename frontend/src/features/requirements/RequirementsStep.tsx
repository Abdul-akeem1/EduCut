import { useId, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import type { Requirements } from '@/types/analysis'
import { toRequirements, type DraftErrors, type RequirementsDraft } from './form'

interface Props {
  draft: RequirementsDraft
  onChange: (draft: RequirementsDraft) => void
  onContinue: (requirements: Requirements) => void
}

export function RequirementsStep({ draft, onChange, onContinue }: Props) {
  const [errors, setErrors] = useState<DraftErrors>({})

  function submit(event: FormEvent) {
    event.preventDefault()
    const result = toRequirements(draft)
    setErrors(result.errors ?? {})
    if (!result.errors) onContinue(result.requirements)
  }

  return (
    <form onSubmit={submit} noValidate className="max-w-xl space-y-6">
      <p className="text-muted-foreground">
        Enter what your assignment asks for. Leave a length empty if there is no limit.
      </p>

      <LengthField
        legend="Minimum length"
        minutes={draft.minMinutes}
        seconds={draft.minSeconds}
        error={errors.min}
        onChange={(minMinutes, minSeconds) => onChange({ ...draft, minMinutes, minSeconds })}
      />
      <LengthField
        legend="Maximum length"
        minutes={draft.maxMinutes}
        seconds={draft.maxSeconds}
        error={errors.max}
        onChange={(maxMinutes, maxSeconds) => onChange({ ...draft, maxMinutes, maxSeconds })}
      />

      <div className="flex items-start gap-2">
        <input
          id="captions-required"
          type="checkbox"
          checked={draft.captionsRequired}
          onChange={(event) => onChange({ ...draft, captionsRequired: event.target.checked })}
          aria-describedby="captions-required-hint"
          className="mt-1 size-4 accent-primary"
        />
        <div>
          <label htmlFor="captions-required" className="font-medium">
            Captions are required
          </label>
          <p id="captions-required-hint" className="text-sm text-muted-foreground">
            EduCut generates captions for you to review. It never changes what you said.
          </p>
        </div>
      </div>

      {errors.form && (
        <p role="alert" className="text-sm font-medium text-destructive">
          {errors.form}
        </p>
      )}

      <Button type="submit" size="lg">
        Continue
      </Button>
    </form>
  )
}

interface LengthFieldProps {
  legend: string
  minutes: string
  seconds: string
  error?: string
  onChange: (minutes: string, seconds: string) => void
}

function LengthField({ legend, minutes, seconds, error, onChange }: LengthFieldProps) {
  const id = useId()
  const errorId = `${id}-error`

  return (
    <fieldset className="space-y-2">
      <legend className="font-medium">{legend}</legend>
      <div className="flex gap-3">
        <label className="flex flex-col gap-1 text-sm">
          Minutes
          <Input
            inputMode="numeric"
            autoComplete="off"
            value={minutes}
            onChange={(event) => onChange(event.target.value, seconds)}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? errorId : undefined}
            className="w-24"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Seconds
          <Input
            inputMode="numeric"
            autoComplete="off"
            value={seconds}
            onChange={(event) => onChange(minutes, event.target.value)}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? errorId : undefined}
            className="w-24"
          />
        </label>
      </div>
      {error && (
        <p id={errorId} className="text-sm font-medium text-destructive">
          {error}
        </p>
      )}
    </fieldset>
  )
}
