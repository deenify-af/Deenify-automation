"""Upload exactly one completed Short.

Requested privacy comes from DEENIFY_PRIVACY (public | unlisted | private, default private).
A machine translation that FAILED the quality check is never posted publicly: a requested
public post becomes Private and is marked "held for review".
The result is written to output/upload_result.json for record_upload.py.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deenify_queue import AUTO_FAILED, AUTO_PASSED, PUBLIC_STATUSES, is_publishable, load_approved, load_state  # noqa: E402

from google.oauth2.credentials import Credentials  # noqa: E402
from googleapiclient.discovery import build  # noqa: E402
from googleapiclient.http import MediaFileUpload  # noqa: E402

OUT = Path("output")


def main():
    privacy = os.environ.get("DEENIFY_PRIVACY", "private").strip().lower()
    if privacy not in {"public", "unlisted", "private"}:
        raise RuntimeError(f"Unknown privacy setting: {privacy}")
    items = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))
    if len(items) != 1:
        raise RuntimeError(f"Upload blocked: expected exactly 1 completed Short, got {len(items)}.")
    item = items[0]
    cid = item["content_id"]

    status = item.get("translation_status")
    held = False
    if status in PUBLIC_STATUSES:
        # Re-check owner approval at upload time, from the repository file.
        if not is_publishable(load_approved().get(cid)):
            raise RuntimeError(f"Upload blocked: {cid} claims owner approval but is not approved in the repo.")
    elif status == AUTO_FAILED:
        if privacy == "public":
            privacy, held = "private", True
            print(f"::warning title=Held for review::{cid} failed the translation quality check; uploading as Private.")
    elif status != AUTO_PASSED:
        raise RuntimeError(f"Upload blocked: unknown translation status {status!r} for {cid}.")
    if privacy == "public" and any(p["content_id"] == cid for p in load_state()["published"]):
        raise RuntimeError(f"Upload blocked: {cid} is already recorded as published.")

    video_path = Path(item["final_video"])
    if not video_path.is_file():
        raise FileNotFoundError(f"Completed video not found: {video_path}")

    raw = os.environ.get("DEENIFY_YOUTUBE_TOKEN_JSON", "").strip()
    if not raw:
        raise RuntimeError("Missing GitHub secret DEENIFY_YOUTUBE_TOKEN_JSON.")
    creds = Credentials.from_authorized_user_info(json.loads(raw), scopes=["https://www.googleapis.com/auth/youtube.upload"])
    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": item["youtube_title"][:100],
            "description": item["youtube_description"],
            "tags": ["Hadith", "Sahih al-Bukhari", "Islamic Reminder", "DEENIFY"],
            "categoryId": "27",
        },
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True)
    result = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()

    video_id = result.get("id")
    got_privacy = (result.get("status") or {}).get("privacyStatus")
    if not video_id:
        raise RuntimeError("YouTube did not return a video id; upload not confirmed.")
    url = f"https://www.youtube.com/watch?v={video_id}"
    (OUT / "upload_result.json").write_text(json.dumps({
        "content_id": cid, "hadith_number": item["hadith_number"], "episode": item["episode"],
        "total_episodes": item["total_episodes"], "video_id": video_id, "url": url,
        "privacy": got_privacy, "held_for_review": held, "translation_status": status, "slot": item.get("slot"),
        "skipped_no_text": item.get("skipped_no_text", []),
    }, indent=2), encoding="utf-8")
    print(f"Uploaded {cid} as {got_privacy}{' (held for review)' if held else ''}: {url}")


if __name__ == "__main__":
    main()
