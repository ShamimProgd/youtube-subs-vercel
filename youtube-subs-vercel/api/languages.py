from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound, VideoUnavailable
import json, re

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

def handler(request):
    try:
        url = request.args.get("url", "")
    except Exception:
        # Vercel's python runtime passes a dict-like 'request' in some versions; try fallback
        url = ""

    vid = extract_video_id(url)
    headers = {"content-type": "application/json; charset=utf-8"}
    if not vid:
        return (json.dumps({"error": "Invalid or missing video id/url"}), 400, headers)
    try:
        transcripts = YouTubeTranscriptApi.list_transcripts(vid)
        langs = []
        for tr in transcripts.transcripts:
            langs.append({
                "language": tr.language,
                "language_code": tr.language_code,
                "is_generated": tr.is_generated
            })
        return (json.dumps({"video_id": vid, "languages": langs}), 200, headers)
    except TranscriptsDisabled:
        return (json.dumps({"error": "Transcripts are disabled for this video"}), 403, headers)
    except NoTranscriptFound:
        return (json.dumps({"error": "No transcripts found for this video"}), 404, headers)
    except VideoUnavailable:
        return (json.dumps({"error": "Video unavailable"}), 404, headers)
    except Exception as e:
        return (json.dumps({"error": str(e)}), 500, headers)

# Vercel entrypoint
def main(request):
    return handler(request)
