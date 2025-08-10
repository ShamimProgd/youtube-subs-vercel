from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound, VideoUnavailable
import json, re, datetime

YOUTUBE_ID_RE = re.compile(r'(?:v=|/v/|youtu\.be/|/shorts/|/embed/)([A-Za-z0-9_\-]{11})')

def extract_video_id(url_or_id: str):
    if not url_or_id:
        return None
    if re.fullmatch(r'[A-Za-z0-9_\-]{11}', url_or_id):
        return url_or_id
    m = YOUTUBE_ID_RE.search(url_or_id)
    if m:
        return m.group(1)
    maybe = url_or_id.split("?")[0].split("/")[-1]
    if re.fullmatch(r'[A-Za-z0-9_\-]{11}', maybe):
        return maybe
    return None

def to_srt(transcript):
    def fmt_time(seconds):
        ms = int(round((seconds - int(seconds)) * 1000))
        base = str(datetime.timedelta(seconds=int(seconds)))
        if len(base.split(":")) == 2:
            base = "0:" + base
        return f"{base},{ms:03d}"
    lines = []
    for i, item in enumerate(transcript, 1):
        start = item.get("start", 0.0)
        duration = item.get("duration", 0.0)
        end = start + duration
        text = (item.get("text") or "").replace("\\n", " ").strip()
        lines.append(str(i))
        lines.append(f"{fmt_time(start)} --> {fmt_time(end)}")
        lines.append(text if text else "[...]")
        lines.append("")
    return "\\n".join(lines)

def to_vtt(transcript):
    def fmt_time(seconds):
        ms = int(round((seconds - int(seconds)) * 1000))
        base = str(datetime.timedelta(seconds=int(seconds)))
        if len(base.split(":")) == 2:
            base = "0:" + base
        return f"{base}.{ms:03d}"
    out = ["WEBVTT", ""]
    for item in transcript:
        start = item.get("start", 0.0)
        duration = item.get("duration", 0.0)
        end = start + duration
        text = (item.get("text") or "").replace("\\n", " ").strip()
        out.append(f"{fmt_time(start)} --> {fmt_time(end)}")
        out.append(text if text else "[...]")
        out.append("")
    return "\\n".join(out)

def to_txt(transcript):
    return "\\n".join((item.get("text") or "").replace("\\n", " ").strip() for item in transcript if item.get("text"))

def handler(request):
    try:
        args = request.args
        url = args.get("url", "")
        lang = args.get("lang", "en")
        fmt = (args.get("fmt", "srt") or "srt").lower()
    except Exception:
        # Fallback: parse from raw query if needed
        url = ""
        lang = "en"
        fmt = "srt"

    vid = extract_video_id(url)
    if not vid:
        return ("Invalid or missing video id/url", 400, {"content-type": "text/plain; charset=utf-8"})

    try:
        transcripts = YouTubeTranscriptApi.list_transcripts(vid)
        data = None
        try:
            tr = transcripts.find_transcript([lang])
            data = tr.fetch()
        except Exception:
            for t in transcripts:
                try:
                    data = t.translate(lang).fetch()
                    break
                except Exception:
                    continue
            if data is None:
                t0 = next(iter(transcripts))
                data = t0.fetch()

        if fmt == "srt":
            body = to_srt(data)
            mime = "application/x-subrip"
            ext = "srt"
        elif fmt == "vtt":
            body = to_vtt(data)
            mime = "text/vtt"
            ext = "vtt"
        elif fmt == "txt":
            body = to_txt(data)
            mime = "text/plain"
            ext = "txt"
        else:
            return ("Unsupported fmt. Use srt|vtt|txt", 400, {"content-type": "text/plain; charset=utf-8"})

        headers = {
            "content-type": f"{mime}; charset=utf-8",
            "content-disposition": f'attachment; filename="{vid}.{lang}.{ext}"'
        }
        return (body, 200, headers)

    except TranscriptsDisabled:
        return ("Transcripts are disabled for this video", 403, {"content-type": "text/plain; charset=utf-8"})
    except (NoTranscriptFound, StopIteration):
        return ("No transcripts found for this video", 404, {"content-type": "text/plain; charset=utf-8"})
    except VideoUnavailable:
        return ("Video unavailable", 404, {"content-type": "text/plain; charset=utf-8"})
    except Exception as e:
        return (str(e), 500, {"content-type": "text/plain; charset=utf-8"})

def main(request):
    return handler(request)
