"""Build shuffled hero sizzle loops from every portfolio video.
usage: python3 build.py <out_dir> <n_variants> <video>...
"""
import json, random, subprocess, sys, os, tempfile
out, n, srcs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
CLIP = 2.2
def probe(f):
    j = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height:format=duration","-of","json",f]))
    s = j["streams"][0]; return float(j["format"]["duration"]), s["width"] < s["height"]
info = {f: probe(f) for f in srcs}
os.makedirs(out, exist_ok=True)
for v in range(1, n+1):
    rnd = random.Random(v * 7919)
    order = srcs[:]; rnd.shuffle(order)
    tmp = tempfile.mkdtemp()
    parts = []
    for i, f in enumerate(order):
        dur, vert = info[f]
        lo, hi = dur*0.12, max(dur*0.12, dur*0.88 - CLIP)
        ss = rnd.uniform(lo, hi)
        if vert:
            vf = ("[0:v]split[a][b];[a]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,boxblur=24:2,eq=brightness=-0.12[bg];"
                  "[b]scale=-2:720[fg];[bg][fg]overlay=(W-w)/2:0,fps=24,setsar=1,format=yuv420p")
        else:
            vf = "[0:v]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,fps=24,setsar=1,format=yuv420p"
        p = f"{tmp}/{i:03d}.mp4"
        subprocess.check_call(["ffmpeg","-v","error","-y","-ss",f"{ss:.2f}","-t",str(CLIP),"-i",f,"-filter_complex",vf,"-an",
            "-c:v","libx264","-preset","slow","-crf","27","-g","48","-movflags","+faststart",p])
        parts.append(p)
    lst = f"{tmp}/list.txt"; open(lst,"w").write("".join(f"file '{p}'\n" for p in parts))
    dst = f"{out}/hero-{v}.mp4"
    subprocess.check_call(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-c","copy","-movflags","+faststart",dst])
    subprocess.check_call(["ffmpeg","-v","error","-y","-i",parts[0],"-frames:v","1","-q:v","4",f"{out}/hero-{v}-poster.jpg"])
    print(dst, os.path.getsize(dst)//1024, "KB", [os.path.basename(x) for x in order])
