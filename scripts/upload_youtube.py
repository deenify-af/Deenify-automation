"""Upload the three completed Shorts using a private Google OAuth token JSON secret."""
import json, os
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
def main():
    raw=os.environ.get("DEENIFY_YOUTUBE_TOKEN_JSON","").strip()
    if not raw: raise RuntimeError("Missing GitHub secret DEENIFY_YOUTUBE_TOKEN_JSON. Add the contents of your private token.json.")
    info=json.loads(raw)
    creds=Credentials.from_authorized_user_info(info,scopes=["https://www.googleapis.com/auth/youtube.upload"])
    youtube=build("youtube","v3",credentials=creds)
    items=json.loads(Path("output/daily_scripts.json").read_text(encoding="utf-8"))
    if len(items)!=3: raise RuntimeError("Upload blocked: expected exactly 3 completed Shorts.")
    for item in items:
        media=MediaFileUpload(item["final_video"],mimetype="video/mp4",resumable=True)
        body={"snippet":{"title":item["youtube_title"][:100],"description":item["youtube_description"],"tags":["Hadith","Sahih al-Bukhari","Islamic Reminder","DEENIFY"],"categoryId":"27"},"status":{"privacyStatus":"public","selfDeclaredMadeForKids":False}}
        result=youtube.videos().insert(part="snippet,status",body=body,media_body=media).execute()
        print(f"Published {item['content_id']}: https://www.youtube.com/watch?v={result['id']}")
if __name__=="__main__": main()
