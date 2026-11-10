"""Upload exactly one completed, approved Short using the private Google OAuth token JSON secret."""
import json
import os
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

APPROVED_STATUS = "APPROVED_BY_CHANNEL_OWNER_NOT_SCHOLAR_VERIFIED"

def main():
    raw = os.environ.get("DEENIFY_YOUTUBE_TOKEN_JSON", "").strip()
    if not raw:
        raise RuntimeError("Missing GitHub secret DEENIFY_YOUTUBE_TOKEN_JSON.")
    info = json.loads(raw)
    creds = Credentials.from_authorized_user_info(info, scopes=["https://www.googleapis.com/auth/youtube.upload"])
    youtube = build("youtube", "v3", credentials=creds)
    items = json.loads(Path("output/daily_scripts.json").read_text(encoding="utf-8"))
    if len(items) != 1:
        raise RuntimeError(f"Upload blocked: expected exactly 1 completed Short, got {len(items)}.")
    item = items[0]
    if item.get("translation_status") != APPROVED_STATUS:
        raise RuntimeError(
            f"Upload blocked for Hadith {item.get('hadith_number')}: translation is not channel-approved. "
            "Review the Hindi and Roman Hinglish first."
        )
    video_path = Path(item["final_video"])
    if not video_path.is_file():
        raise FileNotFoundError(f"Completed video not found: {video_path}")
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True)
    body = {
        "snippet": {
            "title": item["youtube_title"][:100],
            "description": item["youtube_description"],
            "tags": ["Hadith", "Sahih al-Bukhari", "Islamic Reminder", "DEENIFY"],
            "categoryId": "27"
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    }
    result = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    print(f"Published {item['content_id']}: https://www.youtube.com/watch?v={result['id']}")

if __name__ == "__main__":
    main()
