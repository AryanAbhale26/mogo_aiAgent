import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from 'react'

export const MAX_QUESTION_CHARS = 2000

interface Props {
  onSubmit: (question: string) => void
  disabled: boolean
}

export function Composer({ onSubmit, disabled }: Props) {
  const [value, setValue] = useState('')
  const ref = useRef<HTMLTextAreaElement>(null)
  const trimmed = value.trim()
  const tooLong = value.length > MAX_QUESTION_CHARS
  const canSend = !disabled && trimmed.length > 0 && !tooLong

  // Grow with the text, up to a limit.
  useEffect(() => {
    const el = ref.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`
  }, [value])

  function send(e?: FormEvent) {
    e?.preventDefault()
    if (!canSend) return
    onSubmit(trimmed)
    setValue('')
  }

  function onKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      send()
    }
  }

  return (
    <form onSubmit={send} className="rounded-lg border border-rule bg-panel p-2 focus-within:border-graphite">
      <label htmlFor="question" className="sr-only">
        Your question
      </label>
      <textarea
        id="question"
        ref={ref}
        rows={1}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={onKeyDown}
        placeholder="Describe the problem, for example: Outlook keeps asking for my password"
        className="block max-h-[200px] w-full resize-none bg-transparent px-2 py-2 text-[1rem] leading-relaxed text-ink outline-none placeholder:text-graphite/80"
        aria-invalid={tooLong}
        aria-describedby="question-help"
      />
      <div className="flex items-center justify-between gap-3 px-2 pt-1">
        <p id="question-help" className={`text-xs ${tooLong ? 'font-semibold text-signal' : 'text-graphite'}`}>
          {tooLong
            ? `Shorten your question to ${MAX_QUESTION_CHARS} characters (now ${value.length}).`
            : 'Enter to send, Shift + Enter for a new line'}
        </p>
        <button
          type="submit"
          disabled={!canSend}
          className="rounded-md bg-ink px-4 py-1.5 text-sm font-bold text-paper transition-colors hover:bg-pine disabled:cursor-not-allowed disabled:bg-rule disabled:text-graphite"
        >
          Ask
        </button>
      </div>
    </form>
  )
}
