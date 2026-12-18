"""Post the finished Short to Instagram as a Reel (Instagram API with Facebook Login, resumable upload).

Needs the GitHub secret DEENIFY_INSTAGRAM_TOKEN: a Meta system-user token ("never expires") with
instagram_basic, instagram_content_publish, pages_show_list, pages_read_engagement, business_management.
The Instagram account id is found automatically from the token (Page -> instagram_business_account),
or can be pinned with the variable DEENIFY_INSTAGRAM_USER_ID.

Skips quietly if the secret is not set. Never fails the YouTube post: the workflow runs this step
with continue-on-error, and the result is recorded in output/instagram_result.json.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

# Unversioned calls use the app's default API version, so the script keeps working as Meta retires versions.
GRAPH = "https://graph.facebook.com"
OUT = Path("output")


def call(method, url, params=None, data=None, headers=None):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        raise RuntimeError(f"Meta API {e.code}: {body[:500]}") from None


def find_ig_user(token):
    pinned = os.environ.get("DEENIFY_INSTAGRAM_USER_ID", "").strip()
    if pinned:
        return pinned
    pages = call("GET", f"{GRAPH}/me/accounts", {"fields": "name,instagram_business_account", "access_token": token})
    for p in pages.get("data", []):
        ig = (p.get("instagram_business_account") or {}).get("id")
        if ig:
            print(f"Instagram account found via Page '{p.get('name')}'.")
            return ig
    raise RuntimeError("No Instagram business account found for this token. Check the system user's assigned assets.")


def caption(item):
    total = item.get("total_episodes", 1)
    part = f" · Hissa {item['episode']}/{total}" if total > 1 else ""
    lines = [
        f"Sahih al-Bukhari · Hadith {item['hadith_number']}{part}",
        "",
        item["roman_hinglish_text"][:1200],
        "",
        f"Source: {item['source']}",
    ]
    if item.get("screen_note"):
        lines.append("Translation: AI translation, not scholar-verified.")
    if total > 1 and item["episode"] < total:
        lines.append("Agla hissa agli video mein, follow kijiye.")
    lines += ["", "DEENIFY — Every Hadith. A Timeless Reminder.",
              "#hadith #sahihbukhari #islamicreminder #islam #deen #muslim #reels"]
    return "\n".join(lines)[:2150]


def check(token):
    """Read-only: confirm the token reaches the Instagram account and may publish. Posts nothing."""
    ig = find_ig_user(token)
    acct = call("GET", f"{GRAPH}/{ig}", {"fields": "username,name", "access_token": token})
    lim = call("GET", f"{GRAPH}/{ig}/content_publishing_limit", {"fields": "quota_usage,config", "access_token": token})
    print(f"Instagram connection OK: @{acct.get('username')} (id {ig}). Publishing quota: {json.dumps(lim.get('data'))}")


def main():
    token = os.environ.get("DEENIFY_INSTAGRAM_TOKEN", "").strip()
    if not token:
        print("Instagram not set up yet (no DEENIFY_INSTAGRAM_TOKEN); skipping.")
        return
    if "--check" in sys.argv:
        check(token)
        return
    item = json.loads((OUT / "daily_scripts.json").read_text(encoding="utf-8"))[0]
    yt = OUT / "upload_result.json"
    if yt.exists() and json.loads(yt.read_text()).get("privacy") != "public":
        print("YouTube upload was not public (test run); not posting to Instagram.")
        return
    video = Path(item["final_video"])
    ig = find_ig_user(token)

    # 1. Create a Reels container for a resumable upload
    c = call("POST", f"{GRAPH}/{ig}/media", {"media_type": "REELS", "upload_type": "resumable",
                                             "caption": caption(item), "share_to_feed": "true",
                                             "access_token": token})
    cid = c["id"]
    # 2. Upload the file bytes
    data = video.read_bytes()
    up = call("POST", f"https://rupload.facebook.com/ig-api-upload/{cid}", data=data,
              headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data)),
                       "Content-Type": "application/octet-stream"})
    if not up.get("success", True):
        raise RuntimeError(f"Instagram upload failed: {up}")
    # 3. Wait until Instagram has processed the video
    for _ in range(60):
        st = call("GET", f"{GRAPH}/{cid}", {"fields": "status_code,status", "access_token": token})
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing failed: {st}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram processing timed out.")
    # 4. Publish
    pub = call("POST", f"{GRAPH}/{ig}/media_publish", {"creation_id": cid, "access_token": token})
    media_id = pub["id"]
    link = call("GET", f"{GRAPH}/{media_id}", {"fields": "permalink", "access_token": token}).get("permalink", "")
    (OUT / "instagram_result.json").write_text(json.dumps({"content_id": item["content_id"], "media_id": media_id,
                                                           "permalink": link}, indent=2), encoding="utf-8")
    print(f"Posted {item['content_id']} to Instagram: {link}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # report clearly; the workflow marks this step continue-on-error
        action = "Instagram connection check failed" if "--check" in sys.argv else "Instagram post failed"
        print(f"::error title={action}::{exc}")
        sys.exit(1)
