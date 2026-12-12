const YOUTUBE_ID_RE = /^[A-Za-z0-9_-]{11}$/

export function isSafeHttpUrl(url: string): boolean {
  const trimmed = url.trim()
  if (!trimmed) return false
  try {
    const parsed = new URL(trimmed)
    return parsed.protocol === 'http:' || parsed.protocol === 'https:'
  } catch {
    return false
  }
}

export function extractYouTubeId(url: string): string | null {
  const trimmed = url.trim()
  if (!trimmed) return null

  try {
    const parsed = new URL(trimmed)
    const host = parsed.hostname.replace(/^www\./, '').toLowerCase()

    if (host === 'youtu.be') {
      const candidate = parsed.pathname.split('/').filter(Boolean)[0] ?? ''
      return YOUTUBE_ID_RE.test(candidate) ? candidate : null
    }

    if (
      host === 'youtube.com' ||
      host === 'm.youtube.com' ||
      host === 'youtube-nocookie.com'
    ) {
      const vParam = parsed.searchParams.get('v')
      if (vParam && YOUTUBE_ID_RE.test(vParam)) {
        return vParam
      }

      const parts = parsed.pathname.split('/').filter(Boolean)
      if (parts.length >= 2 && (parts[0] === 'embed' || parts[0] === 'shorts' || parts[0] === 'live')) {
        return YOUTUBE_ID_RE.test(parts[1]) ? parts[1] : null
      }
    }
  } catch {
    return null
  }

  return null
}

export function getYouTubeThumbnail(url: string): string | null {
  const id = extractYouTubeId(url)
  if (!id) return null
  return `https://i.ytimg.com/vi/${id}/hqdefault.jpg`
}

export function getYouTubeEmbedUrl(url: string, startSeconds?: number): string | null {
  const id = extractYouTubeId(url)
  if (!id) return null

  const params = new URLSearchParams({
    enablejsapi: '1',
    rel: '0',
  })

  if (typeof startSeconds === 'number' && Number.isFinite(startSeconds) && startSeconds > 0) {
    params.set('start', String(Math.floor(startSeconds)))
  }

  return `https://www.youtube.com/embed/${id}?${params.toString()}`
}

export function formatTimestamp(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '00:00'
  const total = Math.floor(seconds)
  const hrs = Math.floor(total / 3600)
  const mins = Math.floor((total % 3600) / 60)
  const secs = total % 60
  const pad = (n: number) => String(n).padStart(2, '0')

  if (hrs > 0) {
    return `${hrs}:${pad(mins)}:${pad(secs)}`
  }
  return `${pad(mins)}:${pad(secs)}`
}

export function parseTimestamp(input: string): number | null {
  const trimmed = input.trim()
  if (!trimmed) return null

  if (/^\d+(\.\d+)?$/.test(trimmed)) {
    const val = Number(trimmed)
    return Number.isFinite(val) && val >= 0 ? val : null
  }

  const parts = trimmed.split(':')
  if (parts.length === 2 || parts.length === 3) {
    const leadingValid = parts.slice(0, -1).every((p) => /^\d+$/.test(p))
    const lastValid = /^\d+(\.\d+)?$/.test(parts[parts.length - 1] ?? '')
    if (!leadingValid || !lastValid) {
      return null
    }
    const nums = parts.map((p) => Number(p))
    if (nums.some((n) => !Number.isFinite(n) || n < 0)) {
      return null
    }
    if (parts.length === 2) {
      const [m, s] = nums
      if (s >= 60) return null
      return m * 60 + s
    }
    const [h, m, s] = nums
    if (m >= 60 || s >= 60) return null
    return h * 3600 + m * 60 + s
  }

  return null
}
