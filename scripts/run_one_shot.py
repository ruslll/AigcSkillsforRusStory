#!/usr/bin/env python3
"""Robust I2V: restart ComfyUI before EACH sample to prevent VRAM fragmentation on V100."""
import json, time, os, sys, subprocess, urllib.request, urllib.error, urllib.parse

COMFY_DIR = "/home/rusliu/aigc_agent/comfyui"
COMFY_URL = "http://localhost:8188"
OUTPUT = "/home/rusliu/xianyu_samples/02_video_clips"
INPUT_DIR = "/home/rusliu/xianyu_samples/01_base_images"

UNET = "wan2.1-i2v-14b-480p-Q8_0.gguf"
CLIP = "umt5_xxl_fp16.safetensors"
VAE = "wan_2.1_vae.safetensors"

COMMON_NEGATIVE = (
    "low quality, blurry, distorted, ugly, watermark, text, letters, characters, "
    "static, still image, jpeg artifacts, oversaturated, cartoon, painting, "
    "jump cut, abrupt transition, camera shake, teleporting objects"
)

# Only remaining samples (s1 and s2 already done)
SAMPLES = {
    "s3_cyberpunk": {
        "positive": (
            "Slow cinematic dolly forward through a wet cyberpunk alley at night, "
            "pink and cyan neon lights reflecting in puddles on the ground, "
            "light rain drizzle creating ripples on water surface, "
            "holographic signs on distant buildings flickering gently, "
            "atmospheric mist floating at knee level, steam vents from street grates, "
            "smooth steady camera push-in, Blade Runner aesthetic, 4K"
        ),
        "negative_extra": (
            "camera shake, handheld jitter, people appearing suddenly, flying cars, "
            "daylight, natural sky, green plants, clean dry street, vehicles passing, "
            "sudden scene change, fast motion"
        ),
        "length": 81, "steps": 20, "cfg": 7.0,
    },
    "s4_vintage": {
        "positive": (
            "Gentle portrait animation of an East Asian woman smiling softly, "
            "subtle natural eye blink, a few strands of black hair moving gently "
            "in a barely perceptible breeze, warm afternoon sunlight shifting "
            "very subtly across her face, background curtains swaying slightly, "
            "natural micro-movements only, photorealistic, nostalgic warm atmosphere, "
            "Harry Potter living portrait aesthetic, single continuous shot, "
            "not dramatic just barely alive, 4K"
        ),
        "negative_extra": (
            "fast movement, head turning, body swaying, walking, hand gestures, "
            "mouth opening to speak, exaggerated facial expression, face morphing, "
            "identity change, unnatural face distortion, background completely changing, "
            "camera zoom in or out, Western face transformation"
        ),
        "length": 81, "steps": 12, "cfg": 5.5,
    },
    "s5_realestate": {
        "positive": (
            "Smooth cinematic dolly-in through a bright modern living room, "
            "warm sunlight streaming through large windows creating light beams, "
            "sheer white curtains gently swaying in a subtle breeze, "
            "monstera plant leaves subtly moving, camera slowly pushing forward "
            "toward the window view, dust motes floating in sunbeams, "
            "warm and airy residential atmosphere, real estate walkthrough cinematography, "
            "single continuous smooth shot, 4K"
        ),
        "negative_extra": (
            "camera shake, handheld bouncing, furniture moving or changing position, "
            "walls warping or bending, people or pets appearing, dark shadows expanding, "
            "cold blue lighting replacing warm tones, ceiling coming into view, "
            "distorted perspective, fisheye warping, fast dolly movement"
        ),
        "length": 81, "steps": 20, "cfg": 7.0,
    },
}


def start_comfyui():
    """Start ComfyUI and wait until ready."""
    # Kill any existing
    subprocess.run(["pkill", "-f", "main.py.*--listen"], capture_output=True)
    time.sleep(3)

    log = open("/tmp/comfyui_fresh.log", "w")
    proc = subprocess.Popen(
        [os.path.join(COMFY_DIR, "venv/bin/python"), "main.py",
         "--listen", "0.0.0.0", "--port", "8188"],
        cwd=COMFY_DIR,
        stdout=log, stderr=subprocess.STDOUT,
    )
    # Wait for ready
    for _ in range(60):
        try:
            r = urllib.request.urlopen(f"{COMFY_URL}/system_stats", timeout=3)
            if r.status == 200:
                return proc
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError("ComfyUI failed to start")


def stop_comfyui(proc):
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
    time.sleep(3)


def upload_image(name):
    import subprocess as sp
    img_path = os.path.join(INPUT_DIR, f"{name}.png")
    sp.run([
        "curl", "-s", "-F", f"image=@{img_path}",
        "-F", "overwrite=true",
        f"{COMFY_URL}/upload/image"
    ], capture_output=True)


def queue(wf):
    data = json.dumps({"prompt": wf}).encode()
    r = urllib.request.Request(f"{COMFY_URL}/prompt", data=data)
    with urllib.request.urlopen(r) as resp:
        return json.loads(resp.read())


def wait_dl(pid, out_path, timeout=2400):
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = urllib.request.Request(f"{COMFY_URL}/history/{pid}")
            with urllib.request.urlopen(r) as resp:
                h = json.loads(resp.read())
            if pid in h:
                for no in h[pid]["outputs"].values():
                    for key in ("gifs", "images"):
                        for img in no.get(key, []):
                            params = urllib.parse.urlencode({
                                "filename": img["filename"],
                                "subfolder": img.get("subfolder", ""),
                                "type": "output"
                            })
                            d = urllib.request.urlopen(f"{COMFY_URL}/view?{params}").read()
                            os.makedirs(os.path.dirname(out_path), exist_ok=True)
                            with open(out_path, "wb") as f:
                                f.write(d)
                            return True
                return False
        except Exception:
            pass
        time.sleep(5)
    return None


def build_workflow(image_file, prompt, negative, prefix, seed=42,
                   width=832, height=480, length=81, steps=20, cfg=6.0):
    return {
        "1": {"inputs": {"unet_name": UNET}, "class_type": "UnetLoaderGGUF"},
        "2": {"inputs": {"clip_name": CLIP, "type": "wan"}, "class_type": "CLIPLoader"},
        "4": {"inputs": {"image": image_file}, "class_type": "LoadImage"},
        "6": {"inputs": {"text": prompt, "clip": ["2", 0]}, "class_type": "CLIPTextEncode"},
        "7": {"inputs": {"text": negative, "clip": ["2", 0]}, "class_type": "CLIPTextEncode"},
        "8": {"inputs": {"model": ["1", 0], "shift": 8.0}, "class_type": "ModelSamplingSD3"},
        "9": {"inputs": {
            "positive": ["6", 0], "negative": ["7", 0], "vae": ["13", 0],
            "width": width, "height": height, "length": length,
            "batch_size": 1, "start_image": ["4", 0],
        }, "class_type": "WanImageToVideo"},
        "10": {"inputs": {
            "model": ["8", 0], "positive": ["9", 0], "negative": ["9", 1],
            "latent_image": ["9", 2], "seed": seed, "steps": steps,
            "cfg": cfg, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0,
        }, "class_type": "KSampler"},
        "13": {"inputs": {"vae_name": VAE}, "class_type": "VAELoader"},
        "11": {"inputs": {"samples": ["10", 0], "vae": ["13", 0]}, "class_type": "VAEDecode"},
        "12": {"inputs": {
            "images": ["11", 0], "frame_rate": 16.0, "loop_count": 0,
            "filename_prefix": prefix, "format": "video/h264-mp4",
            "pix_fmt": "yuv420p", "crf": 19, "save_metadata": True,
            "trim_to_audio": False, "pingpong": False, "save_output": True,
        }, "class_type": "VHS_VideoCombine"},
    }


def main():
    print("=" * 60)
    print("I2V One-Shot: Restart ComfyUI before EACH sample")
    print("=" * 60)
    os.makedirs(OUTPUT, exist_ok=True)

    for i, (name, cfg) in enumerate(SAMPLES.items()):
        prompt = cfg["positive"]
        negative = cfg["negative_extra"] + ", " + COMMON_NEGATIVE
        L = cfg["length"]
        steps = cfg["steps"]
        cfgs = cfg["cfg"]

        print(f"\n[{i+1}/3] {name} | L={L} steps={steps} cfg={cfgs}")
        print("    Starting fresh ComfyUI...")
        proc = start_comfyui()
        print(f"    ComfyUI ready (PID {proc.pid})")

        # Upload image
        upload_image(name)
        print(f"    Image uploaded: {name}.png")

        # Queue and wait
        wf = build_workflow(f"{name}.png", prompt, negative, name,
                            length=L, steps=steps, cfg=cfgs, seed=42 + (i+2) * 10)
        r = queue(wf)
        pid = r["prompt_id"]
        print(f"    prompt_id: {pid}")

        out_path = os.path.join(OUTPUT, f"{name}.mp4")
        ok = wait_dl(pid, out_path, timeout=2400)

        # Always stop ComfyUI
        print("    Stopping ComfyUI...")
        stop_comfyui(proc)

        if ok:
            size_mb = os.path.getsize(out_path) / (1024 * 1024)
            print(f"    OK ({size_mb:.1f}MB)")
        elif ok is False:
            print(f"    WARN: no video output")
        else:
            print(f"    TIMEOUT (40min)")

    print(f"\nDone. Videos in {OUTPUT}")


if __name__ == "__main__":
    main()
