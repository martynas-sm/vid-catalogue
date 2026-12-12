export type UserRole = 'viewer' | 'creator' | 'admin'

export interface PaginationMeta {
  limit: number
  offset: number
  total: number
}

export interface User {
  id: number
  username: string
  email: string
  role: UserRole
  is_totp_enabled?: boolean
  created_at: string
  updated_at: string
  links?: Record<string, string>
}

export interface UserUpdatePayload {
  username: string
  email: string
  role: UserRole
}

export interface UserListResponse {
  users: User[]
  pagination: PaginationMeta
  links: Record<string, string>
}

export interface RegisterPayload {
  username: string
  email: string
  password: string
}

export interface LoginPayload {
  username: string
  password: string
  totp_code?: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface TokenRefreshResponse {
  access_token: string
  token_type: string
}

export interface TOTPSetupResponse {
  secret: string
  otpauth_uri: string
}

export interface Catalog {
  id: number
  name: string
  description: string | null
  is_public: boolean
  user_id: number | null
  owner_username?: string | null
  video_count?: number
  annotation_count?: number
  created_at: string
  updated_at: string
  links?: Record<string, string>
}

export interface CatalogPayload {
  name: string
  description: string | null
  is_public: boolean
}

export interface CatalogListResponse {
  catalogs: Catalog[]
  pagination: PaginationMeta
  links: Record<string, string>
}

export interface CatalogDashboardVideoItem {
  id: number
  title: string
  duration: number
  annotation_count: number
  links: Record<string, string>
}

export interface CatalogDashboardResponse {
  catalog: Catalog
  stats: {
    total_videos: number
    total_annotations: number
  }
  recent_videos: CatalogDashboardVideoItem[]
  links: Record<string, string>
}

export interface Video {
  id: number
  catalog_id: number
  title: string
  url: string
  duration: number
  description: string | null
  created_at: string
  updated_at: string
  links?: Record<string, string>
}

export interface VideoPayload {
  title: string
  url: string
  duration: number
  description: string | null
}

export interface VideoListResponse {
  videos: Video[]
  pagination: PaginationMeta
  links: Record<string, string>
}

export interface Annotation {
  id: number
  video_id: number
  user_id: number | null
  author_username?: string | null
  text: string
  from_dur: number
  to_dur: number
  created_at: string
  updated_at: string
  links?: Record<string, string>
}

export interface AnnotationPayload {
  text: string
  from_dur: number
  to_dur: number
}

export interface AnnotationListResponse {
  annotations: Annotation[]
  pagination: PaginationMeta
  links: Record<string, string>
}

export interface TranscriptChunk {
  id: number
  video_id: number
  chunk_index: number
  start_time: number
  end_time: number
  text: string
  created_at?: string
  updated_at?: string
}

export interface TranscriptResponse {
  catalog_id: number
  video_id: number
  chunks: TranscriptChunk[]
  raw_text: string
  links?: Record<string, string>
}

export interface TranscriptUpdatePayload {
  raw_text?: string
  chunks?: Array<{
    start_time: number
    end_time: number
    text: string
  }>
}

export type SearchSourceFilter = 'all' | 'transcript' | 'annotation'

export interface SearchHit {
  source_type: 'transcript' | 'annotation'
  source_id: number
  video_id: number
  video_title: string
  start_time: number
  end_time: number
  snippet: string
  score: number
  links?: Record<string, string>
}

export interface SearchResponse {
  catalog_id: number
  query: string
  search_mode: 'vector' | 'keyword_fallback' | string
  results: SearchHit[]
}

export interface AdminVideoItem extends Video {
  catalog_name: string
  owner_username: string | null
  annotation_count: number
}

export interface AdminVideoListResponse {
  videos: AdminVideoItem[]
  pagination: PaginationMeta
  links: Record<string, string>
}

export interface AdminAnnotationItem extends Annotation {
  video_title: string
  catalog_id: number
  catalog_name: string
}

export interface AdminAnnotationListResponse {
  annotations: AdminAnnotationItem[]
  pagination: PaginationMeta
  links: Record<string, string>
}
