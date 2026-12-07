// Mirrors backend/app/schemas/workspaces.py. Keep the two in step.

export interface Workspace {
  id: string
  name: string
  slug: string
  is_active: boolean
  created_at: string
  updated_at: string
  user_count: number
  admin_count: number
  document_count: number
}

export interface NewWorkspace {
  name: string
  admin_name: string
  admin_email: string
  admin_password: string
}
