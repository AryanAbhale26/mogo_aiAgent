import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from 'react'

export const MAX_QUESTION_CHARS = 2000

interface Props {
  onSubmit: (question: string) => void
  /** Can't send right now (an answer is on its way); typing is still allowed. */
  disabled: boolean
  /** No more questions at all (a used-up demo account): typing is blocked too. */
  locked?: boolean
}

export function Composer({ onSubmit, disabled, locked = false }: Props) {
  const [value, setValue] = useState('')
  const ref = useRef<HTMLTextAreaElement>(null)
  const trimmed = value.trim()
  const tooLong = value.length > MAX_QUESTION_CHARS
  const canSend = !disabled && !locked && trimmed.length > 0 && !tooLong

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
    <>
    <form onSubmit={send} className="flex items-end gap-2 rounded-3xl border border-rule bg-panel py-2 pr-2 pl-4 focus-within:border-graphite">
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
        placeholder={locked ? 'No demo questions left' : 'Message Mogo'}
        disabled={locked}
        className="block max-h-[200px] w-full resize-none bg-transparent py-1.5 text-[0.97rem] leading-relaxed text-ink outline-none placeholder:text-graphite/80"
        aria-invalid={tooLong}
        aria-describedby="question-help"
      />
      <p id="question-help" className="sr-only">
        {tooLong
          ? `Shorten your question to ${MAX_QUESTION_CHARS} characters (now ${value.length}).`
          : 'Enter to send, Shift + Enter for a new line'}
      </p>
      <button
        type="submit"
        disabled={!canSend}
        aria-label="Send"
        className="grid size-9 shrink-0 place-items-center rounded-full bg-ink text-paper transition-opacity hover:opacity-85 disabled:cursor-not-allowed disabled:bg-rule disabled:text-graphite"
      >
        <svg viewBox="0 0 20 20" className="size-4" aria-hidden>
          <path d="M10 15V5M5 10l5-5 5 5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
    </form>
    {tooLong && (
      <p role="alert" className="mt-2 px-4 text-xs font-medium text-signal">
        Shorten your question to {MAX_QUESTION_CHARS} characters (now {value.length}).
      </p>
    )}
    </>
  )
}
