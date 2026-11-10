"""Render 3 branded vertical Shorts with Roman transliteration text."""
import json, subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
OUT=Path("output"); VIDEOS=OUT/"videos"; W,H=1080,1920
def font(n,b=False):
    p="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p,n)
def wrap(draw,text,f,maxw):
    lines=[]; cur=""
    for word in text.split():
        cand=(cur+" "+word).strip()
        if draw.textbbox((0,0),cand,font=f)[2] <= maxw: cur=cand
        else:
            if cur: lines.append(cur)
            cur=word
    if cur: lines.append(cur)
    return lines
def make_image(item,path):
    im=Image.new("RGB",(W,H),(11,61,59)); d=ImageDraw.Draw(im)
    for y in range(H):
        t=y/(H-1); c=tuple(int(a*(1-t)+b*t) for a,b in zip((11,61,59),(28,28,28)))
        d.line((0,y,W,y),fill=c)
    gold=(212,175,55); ivory=(248,235,214)
    d.rounded_rectangle((55,70,W-55,H-70),radius=36,outline=gold,width=4)
    d.text((W//2,180),"DEENIFY",font=font(68,True),fill=gold,anchor="mm")
    d.text((W//2,310),"A TIMELESS HADITH REMINDER",font=font(28,True),fill=ivory,anchor="mm")
    text=item["roman_hinglish_text"].replace("ﷺ","Sallallahu Alaihi Wasallam")
    fs=43
    while fs>=28:
        f=font(fs); lines=wrap(d,text,f,820)
        if len(lines)*int(fs*1.55)<900: break
        fs-=2
    y=850-(len(lines)*int(fs*1.55))//2
    for line in lines:
        d.text((W//2,y),line,font=f,fill=ivory,anchor="ma"); y+=int(fs*1.55)
    d.line((130,1510,W-130,1510),fill=gold,width=3)
    d.text((W//2,1580),item["reference"],font=font(30,True),fill=gold,anchor="mm")
    d.text((W//2,1670),"Every Hadith. A Timeless Reminder.",font=font(27),fill=ivory,anchor="mm")
    d.text((W//2,1760),"FOLLOW FOR MORE REMINDERS",font=font(25,True),fill=ivory,anchor="mm")
    im.save(path)
def main():
    items=json.loads((OUT/"daily_scripts.json").read_text(encoding="utf-8"))
    if len(items)!=3: raise RuntimeError(f"Expected 3 scripts, got {len(items)}")
    VIDEOS.mkdir(parents=True,exist_ok=True); manifest=[]
    for i,item in enumerate(items,1):
        ident=f"bukhari-{item['hadith_number']}"
        png=VIDEOS/f"{ident}.png"; mp4=VIDEOS/f"{ident}.mp4"
        make_image(item,png)
        subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-loop","1","-i",str(png),"-t","60","-vf","zoompan=z='min(zoom+0.0005,1.04)':d=1800:s=1080x1920:fps=30,format=yuv420p","-an","-c:v","libx264","-preset","ultrafast","-crf","25","-movflags","+faststart",str(mp4)],check=True)
        manifest.append({"content_id":item["content_id"],"video":str(mp4),"title":item["youtube_title"],"description":item["youtube_description"]})
    (OUT/"video_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Rendered 3 vertical Shorts.")
if __name__=="__main__": main()
