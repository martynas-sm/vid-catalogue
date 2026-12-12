import re
from typing import Any
from urllib.parse import parse_qs, urlparse

from youtube_transcript_api import NoTranscriptFound, YouTubeTranscriptApi

_YT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")

# Matches timestamps like 01:23, 1:23:45, 01:23.450, 01:23,450
_TS_PATTERN = r"(?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?"

# Matches VTT/SRT cue range: 00:01:23.000 --> 00:01:26.500
_CUE_RANGE_RE = re.compile(
    rf"^\s*({_TS_PATTERN})\s*-->\s*({_TS_PATTERN})(?:\s+.*)?$"
)

# Matches timestamped line: [01:23] text, 01:23 - 01:45 text, [01:23 - 01:45] text, 01:23 text
_LINE_TS_RE = re.compile(
    rf"^\s*\[?\s*({_TS_PATTERN})(?:\s*[-–]\s*({_TS_PATTERN}))?\s*\]?\s*(?:[-–|:]\s*)?(.*\S)\s*$"
)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def _parse_ts_seconds(ts: str) -> float:
    cleaned = ts.strip().replace(",", ".")
    parts = cleaned.split(":")
    if len(parts) == 2:
        minutes, seconds = parts
        return int(minutes) * 60 + float(seconds)
    if len(parts) == 3:
        hours, minutes, seconds = parts
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    raise ValueError(f"Invalid timestamp format: {ts}")


def extract_youtube_video_id(url: str) -> str | None:
    if not url or not url.strip():
        return None
    parsed = urlparse(url.strip())
    host = (parsed.netloc or "").lower()
    if host.startswith("www."):
        host = host[4:]

    candidate: str | None = None
    path_parts = [p for p in parsed.path.split("/") if p]

    if host == "youtu.be" and path_parts:
        candidate = path_parts[0]
    elif host in {"youtube.com", "m.youtube.com", "music.youtube.com", "youtube-nocookie.com"}:
        if parsed.path == "/watch":
            qs = parse_qs(parsed.query)
            if "v" in qs and qs["v"]:
                candidate = qs["v"][0]
        elif len(path_parts) >= 2 and path_parts[0] in {"embed", "shorts", "live", "v"}:
            candidate = path_parts[1]

    if candidate and _YT_ID_RE.match(candidate):
        return candidate
    return None


def _parse_vtt_or_srt(lines: list[str]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i].strip()
        if not line or line.upper().startswith("WEBVTT") or line.isdigit():
            i += 1
            continue
        match = _CUE_RANGE_RE.match(line)
        if match:
            start = _parse_ts_seconds(match.group(1))
            end = max(start, _parse_ts_seconds(match.group(2)))
            i += 1
            cue_lines: list[str] = []
            while i < n and lines[i].strip():
                cue_lines.append(lines[i].strip())
                i += 1
            text = " ".join(cue_lines).strip()
            if text:
                chunks.append(
                    {"start_time": start, "end_time": end, "text": text}
                )
        else:
            i += 1
    return chunks


def _split_plain_text(raw_text: str, target_chars: int = 400) -> list[dict[str, Any]]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", raw_text.strip()) if p.strip()]
    segments: list[str] = []

    for para in paragraphs:
        normalized = " ".join(para.split())
        if len(normalized) <= target_chars:
            segments.append(normalized)
            continue
        sentences = _SENTENCE_SPLIT_RE.split(normalized)
        current = ""
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            if not current:
                current = sentence
            elif len(current) + 1 + len(sentence) <= target_chars:
                current = f"{current} {sentence}"
            else:
                segments.append(current)
                current = sentence
        if current:
            segments.append(current)

    chunks: list[dict[str, Any]] = []
    cursor = 0.0
    for seg in segments:
        est_duration = round(max(10.0, min(40.0, len(seg) / 14.0)), 1)
        chunks.append(
            {
                "start_time": cursor,
                "end_time": round(cursor + est_duration, 1),
                "text": seg,
            }
        )
        cursor = round(cursor + est_duration, 1)
    return chunks


def parse_transcript_text(raw_text: str) -> list[dict[str, Any]]:
    stripped = (raw_text or "").strip()
    if not stripped:
        return []

    lines = stripped.splitlines()

    # 1. Detect VTT / SRT cue ranges
    if any(_CUE_RANGE_RE.match(line) for line in lines):
        vtt_chunks = _parse_vtt_or_srt(lines)
        if vtt_chunks:
            return vtt_chunks

    # 2. Detect timestamped lines ([MM:SS] ..., MM:SS - MM:SS ..., MM:SS ...)
    ts_entries: list[tuple[float, float | None, str]] = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        m = _LINE_TS_RE.match(s)
        if m:
            start = _parse_ts_seconds(m.group(1))
            end = _parse_ts_seconds(m.group(2)) if m.group(2) else None
            text = " ".join(m.group(3).split())
            if text:
                ts_entries.append((start, end, text))

    if ts_entries and len(ts_entries) >= max(1, len([ln for ln in lines if ln.strip()]) // 2):
        chunks: list[dict[str, Any]] = []
        for idx, (start, explicit_end, text) in enumerate(ts_entries):
            if explicit_end is not None:
                end = max(start, explicit_end)
            elif idx + 1 < len(ts_entries) and ts_entries[idx + 1][0] >= start:
                end = ts_entries[idx + 1][0]
            else:
                end = round(start + max(5.0, len(text) / 14.0), 1)
            chunks.append(
                {
                    "start_time": round(start, 2),
                    "end_time": round(end, 2),
                    "text": text,
                }
            )
        return chunks

    # 3. Fallback: plain text split into ~400-char chunks
    return _split_plain_text(stripped)


def fetch_youtube_transcript(url: str) -> list[dict[str, Any]]:
    video_id = extract_youtube_video_id(url)
    if not video_id:
        raise ValueError(
            "Invalid YouTube URL; could not extract a valid YouTube video ID."
        )

    try:
        api = YouTubeTranscriptApi()
        try:
            fetched = api.fetch(video_id, languages=["en", "en-US", "en-GB"])
        except NoTranscriptFound:
            transcript_list = api.list(video_id)
            first_transcript = next(iter(transcript_list), None)
            if first_transcript is None:
                raise ValueError(
                    "No transcript captions were found for this video. "
                    "Please paste the transcript manually."
                )
            fetched = first_transcript.fetch()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(
            f"Could not fetch YouTube captions automatically ({exc}). "
            "Please paste or edit the transcript manually."
        ) from exc

    snippets = list(fetched)
    if not snippets:
        raise ValueError(
            "No transcript captions were found for this video. "
            "Please paste the transcript manually."
        )

    grouped: list[dict[str, Any]] = []
    buf_texts: list[str] = []
    buf_start: float | None = None
    buf_end: float = 0.0

    for snippet in snippets:
        text = " ".join(str(snippet.text).split())
        if not text:
            continue
        start = float(snippet.start)
        duration = float(snippet.duration)
        end = start + max(0.0, duration)

        if buf_start is None:
            buf_start = start
            buf_end = end
            buf_texts = [text]
            continue

        candidate_len = sum(len(t) for t in buf_texts) + len(buf_texts) + len(text)
        if (end - buf_start) <= 20.0 and candidate_len <= 450:
            buf_texts.append(text)
            buf_end = max(buf_end, end)
        else:
            grouped.append(
                {
                    "start_time": round(buf_start, 2),
                    "end_time": round(max(buf_start, buf_end), 2),
                    "text": " ".join(buf_texts),
                }
            )
            buf_start = start
            buf_end = end
            buf_texts = [text]

    if buf_start is not None and buf_texts:
        grouped.append(
            {
                "start_time": round(buf_start, 2),
                "end_time": round(max(buf_start, buf_end), 2),
                "text": " ".join(buf_texts),
            }
        )

    if not grouped:
        raise ValueError(
            "Fetched transcript contained no usable text. "
            "Please paste the transcript manually."
        )

    return grouped
