import { getSettings } from '../../services/adminApi'
import { Notice, PageHeader } from './ui'
import { useResource } from './utils'

// Module-level so useResource doesn't refetch on every render.
const load = () => getSettings()

export function SettingsPage() {
  const { data, error, loading } = useResource(load)

  const groups: [string, [string, string][]][] = data
    ? [
        [
          'Assistant',
          [
            ['Gemini model', data.gemini_model],
            ['Query rewrites before giving up', String(data.max_rewrites)],
            ['Chunks retrieved per question', String(data.retrieval_top_k)],
            ['Web search fallback (Tavily)', data.web_search_enabled ? 'On' : 'Off (no TAVILY_API_KEY)'],
          ],
        ],
        [
          'Knowledge base',
          [
            ['Status', data.knowledge_base_ready ? '✓ Ready' : `! Not ready: ${data.knowledge_base_error ?? 'unknown error'}`],
            ['Embedding model', data.gemini_embedding_model],
            ['Embedding dimensions', String(data.embedding_dimensions)],
            ['Pinecone index', data.pinecone_index_name],
            ['Pinecone namespace', data.pinecone_namespace],
          ],
        ],
        [
          'Document processing',
          [
            ['Chunk size (characters)', String(data.chunk_size)],
            ['Chunk overlap (characters)', String(data.chunk_overlap)],
            ['Largest upload', `${data.max_upload_mb} MB`],
            ['Files per upload', String(data.max_files_per_upload)],
            ['Environment', data.app_env],
          ],
        ],
      ]
    : []

  return (
    <>
      <PageHeader
        title="Settings"
        description="Current configuration, read from the server's environment variables. Change them in .env and restart the backend. Secrets are never shown."
      />
      {error && <Notice kind="error">{error}</Notice>}
      {loading && <p className="text-sm text-graphite">Loading…</p>}
      <div className="grid gap-4 lg:grid-cols-3">
        {groups.map(([title, rows]) => (
          <section key={title} className="rounded-2xl border border-rule bg-panel p-5">
            <h2 className="text-sm font-semibold">{title}</h2>
            <dl className="mt-3 space-y-3 text-sm">
              {rows.map(([label, value]) => (
                <div key={label}>
                  <dt className="text-xs text-graphite">{label}</dt>
                  <dd className={`mt-0.5 break-words ${value.startsWith('!') ? 'text-signal' : ''}`}>{value}</dd>
                </div>
              ))}
            </dl>
          </section>
        ))}
      </div>
    </>
  )
}
