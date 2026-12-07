const EXAMPLES = [
  'My VPN connects but no internal sites load',
  'How do I reset my company password?',
  'In Agentic RAG, what happens when retrieved documents are not relevant?',
]

export function EmptyState({ onPick, disabled }: { onPick: (q: string) => void; disabled: boolean }) {
  return (
    <div className="max-w-[60ch] pt-[12vh]">
      <h1 className="text-[2.4rem] leading-[1.05] font-extrabold tracking-[-0.02em] text-ink sm:text-5xl">
        What's not working?
      </h1>
      <p className="mt-4 text-lg leading-relaxed text-graphite">
        Ask about VPN, passwords, devices or company IT policy. Each answer shows the route it took, from company
        docs to the web, and the sources behind it.
      </p>
      <ul className="mt-8 space-y-2">
        {EXAMPLES.map((q) => (
          <li key={q}>
            <button
              type="button"
              disabled={disabled}
              onClick={() => onPick(q)}
              className="w-full rounded-md border border-rule px-4 py-3 text-left text-[0.95rem] text-ink hover:border-pine hover:bg-pine-soft/50 disabled:opacity-50"
            >
              {q}
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}
