"""Upload exactly one completed Short.

Privacy comes from DEENIFY_PRIVACY (public | unlisted | private | scheduled, default private).
"scheduled" uploads as private with YouTube's publishAt set to the item's publish_at, so the video
goes public by itself at that moment (used for the Friday full-surah videos).
The wording is re-checked against the repository before upload. The result is written to
output/upload_result.json for record_upload.py.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deenify_queue import POSTABLE_PUBLICLY, load_state, wording_for  # noqa: E402
import quran_queue  # noqa: E402

from google.oauth2.credentials import Credentials  # noqa: E402
from googleapiclient.discovery import build  # noqa: E402
from googleapiclient.http import MediaFileUpload  # noqa: E402

OUT = Path("output")


def main():
    privacy = os.environ.get("DEENIFY_PRIVACY", "private").strip().lower()
    if privacy not in {"public", "unlisted", "private", "scheduled"}:
        raise RuntimeError(f"Unknown privacy setting: {privacy}")
    items = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))
    if len(items) != 1:
        raise RuntimeError(f"Upload blocked: expected exactly 1 completed Short, got {len(items)}.")
    item = items[0]
    cid = item["content_id"]

    status = item.get("translation_status")
    surah = item.get("series") == "quran-surah"
    if surah:
        if status != quran_queue.TRANSLATION_STATUS or not quran_queue.matches_repository(item):
            raise RuntimeError(f"Upload blocked: {cid} Arabic/translation does not match data/quran ({status!r}).")
        published = quran_queue.load_state()["published"]
    else:
        if privacy == "scheduled":
            raise RuntimeError("Scheduled uploads are only used for the full-surah videos.")
        stored = wording_for(cid)
        if status not in POSTABLE_PUBLICLY or stored is None or stored[2] != status \
                or stored[0] != item["hindi_devanagari"]:
            raise RuntimeError(f"Upload blocked: {cid} wording does not match the repository ({status!r}).")
        published = load_state()["published"]
    held = False
    if privacy in ("public", "scheduled") and any(p["content_id"] == cid for p in published):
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
            "tags": item.get("youtube_tags") or ["Hadith", "Sahih al-Bukhari", "Islamic Reminder", "DEENIFY"],
            "categoryId": "27",
        },
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    publish_at = None
    if privacy == "scheduled":
        from datetime import datetime, timezone
        when = datetime.fromisoformat(item["publish_at"]).astimezone(timezone.utc)
        if when <= datetime.now(timezone.utc):
            raise RuntimeError(f"Upload blocked: publish time {item['publish_at']} is already past.")
        publish_at = when.strftime("%Y-%m-%dT%H:%M:%SZ")
        body["status"] = {"privacyStatus": "private", "publishAt": publish_at, "selfDeclaredMadeForKids": False}
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True, chunksize=64 * 1024 * 1024)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    result, last = None, -1
    while result is None:                     # chunked, so a multi-GB surah video survives a hiccup
        prog, result = request.next_chunk(num_retries=5)
        if prog and int(prog.progress() * 10) != last:
            last = int(prog.progress() * 10)
            print(f"Uploading... {prog.progress():.0%}")

    video_id = result.get("id")
    got_privacy = (result.get("status") or {}).get("privacyStatus")
    if not video_id:
        raise RuntimeError("YouTube did not return a video id; upload not confirmed.")
    if publish_at:
        got_at = (result.get("status") or {}).get("publishAt")
        if not got_at:
            raise RuntimeError(f"YouTube accepted {video_id} but did not confirm the publish time; check it in Studio.")
        got_privacy = "scheduled"
        print(f"Scheduled to go public at {got_at}.")
    url = f"https://www.youtube.com/watch?v={video_id}"
    if item.get("thumbnail") and Path(item["thumbnail"]).is_file():
        try:
            youtube.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(item["thumbnail"], mimetype="image/jpeg")).execute()
            print("Custom thumbnail set.")
        except Exception as exc:   # needs a verified channel; the video itself is fine without it
            print(f"::warning title=Thumbnail not set::{exc}")
    position = ({"series": "quran-surah", "surah": item["surah"], "publish_at": publish_at} if surah else
                {"series": "hadith", "hadith_number": item["hadith_number"], "episode": item["episode"],
                 "total_episodes": item["total_episodes"]})
    (OUT / "upload_result.json").write_text(json.dumps({
        "content_id": cid, **position, "video_id": video_id, "url": url,
        "privacy": got_privacy, "held_for_review": held, "translation_status": status, "slot": item.get("slot"),
        "skipped_no_text": item.get("skipped_no_text", []),
    }, indent=2), encoding="utf-8")
    print(f"Uploaded {cid} as {got_privacy}{' (held for review)' if held else ''}: {url}")


if __name__ == "__main__":
    main()
