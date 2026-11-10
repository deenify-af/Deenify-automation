"""Create Hindi Piper narration for each daily Short and mux with video."""
import json, subprocess
from pathlib import Path
ROOT=Path("."); MODEL=ROOT/"models/piper/hi_IN-rohan-medium.onnx"; CONFIG=ROOT/"models/piper/hi_IN-rohan-medium.onnx.json"
OUT=ROOT/"output"; AUDIO=OUT/"audio"; FINAL=OUT/"final_videos"
def run(args,**kw): subprocess.run(args,check=True,**kw)
def main():
    items=json.loads((OUT/"daily_scripts.json").read_text(encoding="utf-8"))
    AUDIO.mkdir(parents=True,exist_ok=True); FINAL.mkdir(parents=True,exist_ok=True)
    for item in items:
        ident=item["content_id"]; video=OUT/"videos"/f"{ident}.mp4"
        wav=AUDIO/f"{ident}.wav"; final=FINAL/f"{ident}.mp4"
        run(["piper","--model",str(MODEL),"--config",str(CONFIG),"--output_file",str(wav)],input=item["hindi_devanagari"],text=True)
        run(["ffmpeg","-y","-hide_banner","-loglevel","error","-stream_loop","-1","-i",str(video),"-i",str(wav),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",str(final)])
        item["final_video"]=str(final)
    (OUT/"daily_scripts.json").write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Generated narration and assembled 3 Shorts.")
if __name__=="__main__": main()
