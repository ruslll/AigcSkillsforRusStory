#!/usr/bin/env python3
"""Fix s2_shot2_meat: remove contact physics, describe state change instead."""
import json, time, os, subprocess, urllib.request, urllib.error, urllib.parse

COMFY = "/home/rusliu/aigc_agent/comfyui"
URL = "http://localhost:8188"
OUT = "/home/rusliu/xianyu_samples/02_video_clips"
INP = "/home/rusliu/xianyu_samples/01_base_images"

UNET = "wan2.1-i2v-14b-480p-Q8_0.gguf"
CLIP = "umt5_xxl_fp16.safetensors"
VAE = "wan_2.1_vae.safetensors"

COMMON_NEG = (
    "low quality, blurry, distorted, ugly, watermark, text, letters, characters, "
    "static, still image, jpeg artifacts, oversaturated, cartoon, painting, "
    "jump cut, abrupt transition, camera shake, teleporting objects"
)

def start():
    subprocess.run(["pkill", "-f", "main.py.*--listen"], capture_output=True)
    time.sleep(3)
    p = subprocess.Popen(
        [os.path.join(COMFY, "venv/bin/python"), "-u", "main.py",
         "--listen", "0.0.0.0", "--port", "8188"],
        cwd=COMFY, stdout=open("/tmp/comfyui_fix.log","w"), stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            if urllib.request.urlopen(f"{URL}/system_stats", timeout=3).status == 200:
                return p
        except: pass
        time.sleep(1)
    raise RuntimeError("no start")

def stop(p):
    p.terminate()
    try: p.wait(timeout=10)
    except: p.kill()
    time.sleep(3)

def upload(name):
    subprocess.run(["curl","-s","-F",f"image=@{INP}/{name}.png","-F","overwrite=true",
                    f"{URL}/upload/image"], capture_output=True)

def q(wf):
    d = json.dumps({"prompt": wf}).encode()
    with urllib.request.urlopen(urllib.request.Request(f"{URL}/prompt", data=d)) as r:
        return json.loads(r.read())["prompt_id"]

def wait(pid, fp, to=2400):
    t0 = time.time()
    while time.time()-t0 < to:
        try:
            r = urllib.request.Request(f"{URL}/history/{pid}")
            with urllib.request.urlopen(r) as resp:
                h = json.loads(resp.read())
            if pid in h:
                for no in h[pid]["outputs"].values():
                    for k in ("gifs","images"):
                        for img in no.get(k,[]):
                            params = urllib.parse.urlencode(
                                {"filename":img["filename"],
                                 "subfolder":img.get("subfolder",""),"type":"output"})
                            d = urllib.request.urlopen(f"{URL}/view?{params}").read()
                            os.makedirs(os.path.dirname(fp), exist_ok=True)
                            with open(fp,"wb") as f: f.write(d)
                            return True
                return False
        except: pass
        time.sleep(5)
    return None

def wf(img, prompt, neg, prefix, L=81, steps=15, cfg=6.0, seed=42):
    return {
        "1":{"inputs":{"unet_name":UNET},"class_type":"UnetLoaderGGUF"},
        "2":{"inputs":{"clip_name":CLIP,"type":"wan"},"class_type":"CLIPLoader"},
        "4":{"inputs":{"image":img},"class_type":"LoadImage"},
        "6":{"inputs":{"text":prompt,"clip":["2",0]},"class_type":"CLIPTextEncode"},
        "7":{"inputs":{"text":neg,"clip":["2",0]},"class_type":"CLIPTextEncode"},
        "8":{"inputs":{"model":["1",0],"shift":8.0},"class_type":"ModelSamplingSD3"},
        "9":{"inputs":{"positive":["6",0],"negative":["7",0],"vae":["13",0],
            "width":832,"height":480,"length":L,"batch_size":1,
            "start_image":["4",0]},"class_type":"WanImageToVideo"},
        "10":{"inputs":{"model":["8",0],"positive":["9",0],"negative":["9",1],
            "latent_image":["9",2],"seed":seed,"steps":steps,"cfg":cfg,
            "sampler_name":"euler","scheduler":"simple","denoise":1.0},
            "class_type":"KSampler"},
        "13":{"inputs":{"vae_name":VAE},"class_type":"VAELoader"},
        "11":{"inputs":{"samples":["10",0],"vae":["13",0]},"class_type":"VAEDecode"},
        "12":{"inputs":{"images":["11",0],"frame_rate":16.0,"loop_count":0,
            "filename_prefix":prefix,"format":"video/h264-mp4","pix_fmt":"yuv420p",
            "crf":19,"save_metadata":True,"trim_to_audio":False,"pingpong":False,
            "save_output":True},"class_type":"VHS_VideoCombine"},
    }

# FIXED PROMPT: no chopsticks contact, meat already IN the broth changing state
PROMPT = (
    "Close-up top-down view of thin marbled beef slices already submerged "
    "in bubbling red chili oil hotpot broth, "
    "the meat slowly changing color from bright red to cooked brown, "
    "the surface of the broth gently bubbling around the meat, "
    "golden chili oil shimmering with warm appetizing highlights, "
    "thin elegant steam wisps rising slowly, "
    "slow motion food cinematography, warm golden lighting, "
    "single continuous shot, 4K"
)

NEG_EXTRA = (
    "chopsticks, utensils, hands, people, raw frozen meat, "
    "overcooked grey meat, dark lighting, cold blue tones, "
    "objects appearing or disappearing, fast motion, camera shake"
)

print("Fix s2_shot2_meat — no contact, state-change prompt")
proc = start()
print(f"ComfyUI PID {proc.pid}")

# Need the original s2_shot2_meat base image uploaded
upload("s2_shot2_meat")

wf_json = wf("s2_shot2_meat.png", PROMPT, NEG_EXTRA + ", " + COMMON_NEG,
             "s2_shot2_meat", L=81, steps=15, cfg=6.0, seed=77)
pid = q(wf_json)
print(f"prompt_id: {pid}")

ok = wait(pid, os.path.join(OUT, "s2_shot2_meat.mp4"), 2400)
stop(proc)

if ok:
    mb = os.path.getsize(os.path.join(OUT, "s2_shot2_meat.mp4")) / (1024*1024)
    print(f"DONE ({mb:.1f}MB)")
else:
    print("FAILED")
