// Mirrors backend/app/schemas/admin.py and documents.py. Keep them in step.
import type { User } from './auth'

export type DocumentStatus =
  | 'UPLOADED'
  | 'VALIDATING'
  | 'PROCESSING'
  | 'EXTRACTING_TEXT'
  | 'CHUNKING'
  | 'GENERATING_EMBEDDINGS'
  | 'INDEXING'
  | 'INDEXED'
  | 'FAILED'
  | 'RETRYING'
  | 'DELETING'

export interface UserRef {
  id: string
  name: string | null
  email: string | null
}

export interface DocumentItem {
  id: string
  /** The name the admin gave it (falls back to the file name). Shown in the chat and in sources. */
  title: string
  original_filename: string
  mime_type: string
  file_size: number
  checksum: string
  status: DocumentStatus
  current_version: number
  indexed_version: number | null
  chunk_count: number | null
  page_count: number | null
  last_error: string | null
  uploaded_by: UserRef
  created_at: string
  updated_at: string
}

export interface VersionItem {
  version_number: number
  original_filename: string
  file_size: number
  checksum: string
  created_at: string
  created_by: UserRef
}

export interface JobItem {
  id: string
  document_id: string
  original_filename: string
  version_number: number
  status: DocumentStatus
  retry_count: number
  error_message: string | null
  chunk_count: number | null
  created_at: string
  started_at: string | null
  completed_at: string | null
}

export interface DocumentDetail extends DocumentItem {
  versions: VersionItem[]
  jobs: JobItem[]
}

export interface UploadResult {
  filename: string
  document: DocumentItem | null
  error: string | null
}

export interface AuditLog {
  id: string
  actor_id: string | null
  actor_email: string | null
  action: string
  resource_type: string
  resource_id: string | null
  timestamp: string
  metadata: Record<string, unknown>
}

export interface Dashboard {
  documents: { total: number; indexed: number; processing: number; failed: number }
  ingestion: { succeeded: number; failed: number }
  total_users: number
  total_employees: number
  total_admins: number
  active_users: number
  recent_documents: { id: string; original_filename: string; status: DocumentStatus; created_at: string }[]
  recent_activity: AuditLog[]
}

export interface AdminSettings {
  app_env: string
  gemini_model: string
  gemini_embedding_model: string
  embedding_dimensions: number
  pinecone_index_name: string
  pinecone_namespace: string
  retrieval_top_k: number
  chunk_size: number
  chunk_overlap: number
  max_upload_mb: number
  max_files_per_upload: number
  max_rewrites: number
  web_search_enabled: boolean
  knowledge_base_ready: boolean
  knowledge_base_error: string | null
}

export interface NewUser {
  name: string
  email: string
  password: string
  role: User['role']
}
