import { apiRequest } from '@/api/client'
import type {
  AdminAnnotationListResponse,
  AdminVideoListResponse,
  Annotation,
  AnnotationListResponse,
  AnnotationPayload,
  Catalog,
  CatalogDashboardResponse,
  CatalogListResponse,
  CatalogPayload,
  LoginPayload,
  RegisterPayload,
  SearchResponse,
  SearchSourceFilter,
  TokenRefreshResponse,
  TokenResponse,
  TOTPSetupResponse,
  TranscriptResponse,
  TranscriptUpdatePayload,
  User,
  UserListResponse,
  UserUpdatePayload,
  Video,
  VideoListResponse,
  VideoPayload,
} from '@/types/api'

export const authApi = {
  register: (payload: RegisterPayload) =>
    apiRequest<User>('/auth/register', { method: 'POST', body: payload, auth: false }),

  login: (payload: LoginPayload) =>
    apiRequest<TokenResponse>('/auth/login', {
      method: 'POST',
      body: {
        username: payload.username,
        password: payload.password,
        ...(payload.totp_code ? { totp_code: payload.totp_code } : {}),
      },
      auth: false,
    }),

  refresh: (refreshToken: string) =>
    apiRequest<TokenRefreshResponse>('/auth/refresh', {
      method: 'POST',
      body: { refresh_token: refreshToken },
      auth: false,
    }),

  logout: (refreshToken: string | null) =>
    apiRequest<{ message: string }>('/auth/logout', {
      method: 'POST',
      body: refreshToken ? { refresh_token: refreshToken } : undefined,
      auth: true,
      skipRefreshRetry: true,
    }),

  me: () => apiRequest<User>('/auth/me'),

  setup2FA: () =>
    apiRequest<TOTPSetupResponse>('/auth/2fa/setup', { method: 'POST' }),

  verify2FA: (code: string) =>
    apiRequest<{ message: string }>('/auth/2fa/verify', {
      method: 'POST',
      body: { code },
    }),
}

export const catalogsApi = {
  list: (params: { limit?: number; offset?: number; name?: string; mine?: boolean } = {}) =>
    apiRequest<CatalogListResponse>('/catalogs', {
      query: {
        limit: params.limit ?? 12,
        offset: params.offset ?? 0,
        name: params.name,
        mine: params.mine ? true : undefined,
      },
    }),

  get: (catalogId: number) => apiRequest<Catalog>(`/catalogs/${catalogId}`),

  dashboard: (catalogId: number) =>
    apiRequest<CatalogDashboardResponse>(`/catalogs/${catalogId}/dashboard`),

  create: (payload: CatalogPayload) =>
    apiRequest<Catalog>('/catalogs', { method: 'POST', body: payload }),

  update: (catalogId: number, payload: CatalogPayload) =>
    apiRequest<Catalog>(`/catalogs/${catalogId}`, { method: 'PUT', body: payload }),

  remove: (catalogId: number) =>
    apiRequest<void>(`/catalogs/${catalogId}`, { method: 'DELETE' }),
}

export const videosApi = {
  list: (
    catalogId: number,
    params: { limit?: number; offset?: number; title?: string } = {},
  ) =>
    apiRequest<VideoListResponse>(`/catalogs/${catalogId}/videos`, {
      query: {
        limit: params.limit ?? 50,
        offset: params.offset ?? 0,
        title: params.title,
      },
    }),

  get: (catalogId: number, videoId: number) =>
    apiRequest<Video>(`/catalogs/${catalogId}/videos/${videoId}`),

  create: (catalogId: number, payload: VideoPayload) =>
    apiRequest<Video>(`/catalogs/${catalogId}/videos`, {
      method: 'POST',
      body: payload,
    }),

  update: (catalogId: number, videoId: number, payload: VideoPayload) =>
    apiRequest<Video>(`/catalogs/${catalogId}/videos/${videoId}`, {
      method: 'PUT',
      body: payload,
    }),

  remove: (catalogId: number, videoId: number) =>
    apiRequest<void>(`/catalogs/${catalogId}/videos/${videoId}`, {
      method: 'DELETE',
    }),
}

export const annotationsApi = {
  list: (
    catalogId: number,
    videoId: number,
    params: { limit?: number; offset?: number; text?: string } = {},
  ) =>
    apiRequest<AnnotationListResponse>(
      `/catalogs/${catalogId}/videos/${videoId}/annotations`,
      {
        query: {
          limit: params.limit ?? 50,
          offset: params.offset ?? 0,
          text: params.text,
        },
      },
    ),

  create: (catalogId: number, videoId: number, payload: AnnotationPayload) =>
    apiRequest<Annotation>(`/catalogs/${catalogId}/videos/${videoId}/annotations`, {
      method: 'POST',
      body: payload,
    }),

  update: (
    catalogId: number,
    videoId: number,
    annotationId: number,
    payload: AnnotationPayload,
  ) =>
    apiRequest<Annotation>(
      `/catalogs/${catalogId}/videos/${videoId}/annotations/${annotationId}`,
      {
        method: 'PUT',
        body: payload,
      },
    ),

  remove: (catalogId: number, videoId: number, annotationId: number) =>
    apiRequest<void>(
      `/catalogs/${catalogId}/videos/${videoId}/annotations/${annotationId}`,
      {
        method: 'DELETE',
      },
    ),
}

export const transcriptsApi = {
  get: (catalogId: number, videoId: number) =>
    apiRequest<TranscriptResponse>(
      `/catalogs/${catalogId}/videos/${videoId}/transcript`,
    ),

  update: (catalogId: number, videoId: number, payload: TranscriptUpdatePayload) =>
    apiRequest<TranscriptResponse>(
      `/catalogs/${catalogId}/videos/${videoId}/transcript`,
      {
        method: 'PUT',
        body: payload,
      },
    ),

  fetchFromYouTube: (catalogId: number, videoId: number) =>
    apiRequest<TranscriptResponse>(
      `/catalogs/${catalogId}/videos/${videoId}/transcript/fetch`,
      { method: 'POST' },
    ),

  remove: (catalogId: number, videoId: number) =>
    apiRequest<void>(`/catalogs/${catalogId}/videos/${videoId}/transcript`, {
      method: 'DELETE',
    }),
}

export const searchApi = {
  searchCatalog: (
    catalogId: number,
    params: { q: string; limit?: number; source?: SearchSourceFilter },
  ) =>
    apiRequest<SearchResponse>(`/catalogs/${catalogId}/search`, {
      query: {
        q: params.q,
        limit: params.limit ?? 12,
        source: params.source ?? 'all',
      },
    }),
}

export const usersApi = {
  list: (params: { limit?: number; offset?: number; username?: string } = {}) =>
    apiRequest<UserListResponse>('/users', {
      query: {
        limit: params.limit ?? 10,
        offset: params.offset ?? 0,
        username: params.username,
      },
    }),

  update: (userId: number, payload: UserUpdatePayload) =>
    apiRequest<User>(`/users/${userId}`, { method: 'PUT', body: payload }),

  remove: (userId: number) =>
    apiRequest<void>(`/users/${userId}`, { method: 'DELETE' }),
}

export const adminApi = {
  listVideos: (params: { limit?: number; offset?: number; q?: string } = {}) =>
    apiRequest<AdminVideoListResponse>('/admin/videos', {
      query: {
        limit: params.limit ?? 10,
        offset: params.offset ?? 0,
        q: params.q,
      },
    }),

  listAnnotations: (params: { limit?: number; offset?: number; q?: string } = {}) =>
    apiRequest<AdminAnnotationListResponse>('/admin/annotations', {
      query: {
        limit: params.limit ?? 10,
        offset: params.offset ?? 0,
        q: params.q,
      },
    }),
}
