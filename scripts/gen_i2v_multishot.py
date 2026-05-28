#!/usr/bin/env python3
"""Generate 15 new I2V shots for multi-shot xianyu v3. Per-sample ComfyUI restart."""
import json, time, os, sys, subprocess, urllib.request, urllib.error, urllib.parse

COMFY_DIR = "/home/rusliu/aigc_agent/comfyui"
COMFY_URL = "http://localhost:8188"
OUTPUT = "/home/rusliu/xianyu_samples/02_video_clips"
INPUT_DIR = "/home/rusliu/xianyu_samples/01_base_images"

UNET = "wan2.1-i2v-14b-480p-Q8_0.gguf"
CLIP = "umt5_xxl_fp16.safetensors"
VAE = "wan_2.1_vae.safetensors"

COMMON_NEG = (
    "low quality, blurry, distorted, ugly, watermark, text, letters, characters, "
    "static, still image, jpeg artifacts, oversaturated, cartoon, painting, "
    "jump cut, abrupt transition, camera shake, teleporting objects"
)

# 15 new shots with I2V prompts
SHOTS = {
    # === s1 perfume: 细节→液体→品牌 ===
    "s1_shot2_closeup": {
        "positive": (
            "Extreme macro close-up of a luxury perfume crystal stopper, "
            "intricate diamond-cut facets catching and refracting golden light, "
            "tiny prismatic rainbow caustics slowly dancing across the glass surface, "
            "subtle rotation revealing new facet angles, "
            "shallow depth of field with soft bokeh circles shifting gently, "
            "luxury product cinematography, smooth micro-movement, 4K"
        ),
        "negative_extra": "scratch, fingerprint, dust, dull, plastic, fast movement, sudden flash, shake",
        "steps": 15, "cfg": 6.5, "length": 81,
    },
    "s1_shot3_liquid": {
        "positive": (
            "Macro shot of smooth golden perfume liquid flowing gracefully inside crystal glass, "
            "silky fluid forming elegant slow swirls and curves, "
            "warm amber backlight slowly intensifying and fading, "
            "tiny gold particles gently drifting upward in the fluid, "
            "luxury cosmetic advertising cinematography, sensual slow motion, 4K"
        ),
        "negative_extra": "bubbles, granular, caviar texture, cloudy, fast flow, turbulent, shake",
        "steps": 15, "cfg": 6.5, "length": 81,
    },
    "s1_shot4_brand": {
        "positive": (
            "A luxury perfume bottle standing elegantly on a reflective black marble pedestal, "
            "soft dramatic spotlight slowly rotating creating shifting edge highlights, "
            "beautiful out-of-focus golden bokeh circles gently pulsing, "
            "cinematic product hero shot, slow camera orbit, jewelry photography style, 4K"
        ),
        "negative_extra": "cluttered, fast rotation, harsh glare, multiple objects, shake",
        "steps": 15, "cfg": 6.5, "length": 81,
    },

    # === s2 hotpot: 食材→蒸汽→成品 ===
    "s2_shot2_meat": {
        "positive": (
            "Close-up top-down view of chopsticks lowering a thin slice of fresh marbled beef "
            "into bubbling red chili oil hotpot broth, "
            "meat slowly changing color from red to brown as it cooks, "
            "golden oil shimmering with gentle ripples around the meat, "
            "thin elegant steam wisps rising slowly, "
            "appetizing warm golden lighting, slow motion food cinematography, 4K"
        ),
        "negative_extra": "overcooked, burnt, frozen, dark, fake plastic, fast motion, shake",
        "steps": 15, "cfg": 6.0, "length": 81,
    },
    "s2_shot3_steam": {
        "positive": (
            "Close-up macro shot of red chili broth surface gently bubbling, "
            "delicate thin wisps of aromatic steam rising vertically in slow motion, "
            "Sichuan peppercorns and chili peppers slowly bobbing on glossy oil, "
            "backlit steam creating ethereal golden glow, "
            "sensual slow motion food cinematography, hypnotic gentle movement, 4K"
        ),
        "negative_extra": "fog, haze, heavy smoke, steam covering frame, dark, fast bubbling, shake",
        "steps": 15, "cfg": 6.0, "length": 81,
    },
    "s2_shot4_plating": {
        "positive": (
            "Beautifully plated hotpot ingredients on a dark slate board, "
            "camera slowly orbiting around the artful arrangement, "
            "marbled beef slices, fresh vegetables, golden mushrooms catching rim light, "
            "subtle steam rising from a small dipping sauce bowl, "
            "Michelin-level food presentation cinematography, smooth orbit, 4K"
        ),
        "negative_extra": "messy, fast orbit, plastic, cluttered, fluorescent, shake",
        "steps": 15, "cfg": 6.0, "length": 81,
    },

    # === s3 cyberpunk: 细节→反射→全景 ===
    "s3_shot2_neon": {
        "positive": (
            "Close-up of a massive flickering pink and cyan neon sign on a cyberpunk wall, "
            "Japanese katakana characters glowing with subtle electric buzz animation, "
            "small flickering spark effects in the neon tubes, "
            "wet surface below reflecting shifting neon colors, "
            "rain droplets slowly sliding down the sign casing, "
            "Blade Runner aesthetic, slow atmospheric movement, 4K"
        ),
        "negative_extra": "daylight, blue sky, clean dry, static neon, fast flicker, shake",
        "steps": 20, "cfg": 7.0, "length": 81,
    },
    "s3_shot3_reflection": {
        "positive": (
            "Ground-level view of a wet cyberpunk alley puddle reflecting pink and cyan neon, "
            "light rain creating perfect slow concentric ripple circles on water, "
            "inverted neon cityscape gently distorting with each ripple, "
            "oil-slick rainbow patterns slowly shifting on water surface, "
            "cinematic Blade Runner rain cinematography, meditative movement, 4K"
        ),
        "negative_extra": "clear water, swimming pool, sunny, static reflection, fast ripple, shake",
        "steps": 20, "cfg": 7.0, "length": 81,
    },
    "s3_shot4_skyline": {
        "positive": (
            "Wide establishing shot of a futuristic cyberpunk city skyline at night, "
            "towering skyscrapers with countless holographic neon ads slowly animating, "
            "flying vehicle light trails streaking between buildings in slow motion, "
            "dense atmospheric haze gently shifting at lower levels, "
            "slow majestic aerial drift, Blade Runner 2049 epic scale, 4K"
        ),
        "negative_extra": "daylight, blue sky, nature, trees, fast pan, static city, shake",
        "steps": 20, "cfg": 7.0, "length": 81,
    },

    # === s4 vintage: 儿童→情侣→家庭 ===
    "s4_shot2_child": {
        "positive": (
            "A faded vintage photograph of a young East Asian Chinese child playing, "
            "the child's head tilting slightly with a growing innocent smile, "
            "small hands gently moving the wooden toy, "
            "subtle natural eye blink, warm nostalgic film grain texture alive, "
            "1990s Chinese family photo album aesthetic, micro-movements only, 4K"
        ),
        "negative_extra": "Western child, Caucasian, blonde, modern, fast movement, running, shake",
        "steps": 12, "cfg": 5.5, "length": 81,
    },
    "s4_shot3_couple": {
        "positive": (
            "A vintage Chinese wedding photograph coming alive subtly, "
            "the bride in red qipao blinking softly with a gentle shy smile, "
            "the groom's chest rising with subtle breathing, "
            "both slightly leaning toward each other creating tender micro-movement, "
            "1980s Chinese wedding photography, slightly yellowed print texture, "
            "Harry Potter living portrait aesthetic, barely perceptible motion, 4K"
        ),
        "negative_extra": "Western couple, Caucasian, modern wedding, fast movement, talking, shake",
        "steps": 12, "cfg": 5.5, "length": 81,
    },
    "s4_shot4_family": {
        "positive": (
            "A vintage Chinese family group photograph from the 1980s subtly animating, "
            "three generations with gentle natural micro-movements, "
            "grandmother's head nodding very slightly, child on her lap blinking, "
            "parents' subtle breathing visible, soft warm-toned print texture alive, "
            "nostalgic family portrait, barely alive aesthetic, micro-expressions only, 4K"
        ),
        "negative_extra": "Western faces, Caucasian family, fast movement, talking, waving, shake",
        "steps": 12, "cfg": 5.5, "length": 81,
    },

    # === s5 realestate: 卧室→厨房→景观 ===
    "s5_shot2_bedroom": {
        "positive": (
            "A bright serene modern bedroom with king bed in white linen, "
            "soft morning sunlight slowly shifting across the wooden floor, "
            "sheer curtains gently swaying in subtle breeze, "
            "indoor plant leaves barely moving, dust motes floating in sunbeams, "
            "cozy residential atmosphere, slow cinematic push-in, 4K"
        ),
        "negative_extra": "messy, unmade bed, dark, cold blue, hotel, fast movement, shake",
        "steps": 20, "cfg": 7.0, "length": 81,
    },
    "s5_shot3_kitchen": {
        "positive": (
            "A bright modern open-plan kitchen with large white marble island, "
            "warm morning sunlight pouring through window slowly intensifying, "
            "fresh herb pots on windowsill gently swaying, "
            "camera slowly gliding around the island revealing details, "
            "luxury real estate cinematography, smooth orbit, 4K"
        ),
        "negative_extra": "dirty, cluttered, dark, industrial, restaurant, fast movement, shake",
        "steps": 20, "cfg": 7.0, "length": 81,
    },
    "s5_shot4_view": {
        "positive": (
            "View from high-rise balcony looking over modern cityscape at golden hour, "
            "warm sunlight slowly bathing buildings in deepening amber glow, "
            "sheer balcony curtains gently billowing in foreground, "
            "steam slowly rising from a coffee cup on a small table, "
            "distant clouds drifting, aspirational lifestyle cinematography, 4K"
        ),
        "negative_extra": "cluttered, laundry, grey overcast, polluted, fast movement, shake",
        "steps": 20, "cfg": 7.0, "length": 81,
    },
}


def start_comfyui():
    subprocess.run(["pkill", "-f", "main.py.*--listen"], capture_output=True)
    time.sleep(3)
    log = open("/tmp/comfyui_v3.log", "w")
    proc = subprocess.Popen(
        [os.path.join(COMFY_DIR, "venv/bin/python"), "-u", "main.py",
         "--listen", "0.0.0.0", "--port", "8188"],
        cwd=COMFY_DIR, stdout=log, stderr=subprocess.STDOUT,
    )
    for _ in range(60):
        try:
            r = urllib.request.urlopen(f"{COMFY_URL}/system_stats", timeout=3)
            if r.status == 200:
                return proc
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError("ComfyUI start failed")


def stop_comfyui(proc):
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
    time.sleep(3)


def upload_image(name):
    img = os.path.join(INPUT_DIR, f"{name}.png")
    if not os.path.exists(img):
        print(f"    WARN: source image not found: {img}")
        return False
    subprocess.run(["curl", "-s", "-F", f"image=@{img}", "-F", "overwrite=true",
                    f"{COMFY_URL}/upload/image"], capture_output=True)
    return True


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


def build_wf(image_file, prompt, negative, prefix, length=81, steps=20, cfg=6.0, seed=42):
    return {
        "1": {"inputs": {"unet_name": UNET}, "class_type": "UnetLoaderGGUF"},
        "2": {"inputs": {"clip_name": CLIP, "type": "wan"}, "class_type": "CLIPLoader"},
        "4": {"inputs": {"image": image_file}, "class_type": "LoadImage"},
        "6": {"inputs": {"text": prompt, "clip": ["2", 0]}, "class_type": "CLIPTextEncode"},
        "7": {"inputs": {"text": negative, "clip": ["2", 0]}, "class_type": "CLIPTextEncode"},
        "8": {"inputs": {"model": ["1", 0], "shift": 8.0}, "class_type": "ModelSamplingSD3"},
        "9": {"inputs": {
            "positive": ["6", 0], "negative": ["7", 0], "vae": ["13", 0],
            "width": 832, "height": 480, "length": length, "batch_size": 1,
            "start_image": ["4", 0],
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
    print("Multi-Shot I2V v3 — 15 new shots, per-sample restart")
    print("=" * 60)
    os.makedirs(OUTPUT, exist_ok=True)

    total = len(SHOTS)
    for i, (name, cfg) in enumerate(SHOTS.items()):
        prompt = cfg["positive"]
        negative = cfg["negative_extra"] + ", " + COMMON_NEG
        L = cfg["length"]
        steps = cfg["steps"]
        cfgs = cfg["cfg"]

        est_min = L / 16 * steps / 20 * 29  # rough estimate
        print(f"\n[{i+1}/{total}] {name} | L={L} steps={steps} cfg={cfgs} | est ~{est_min:.0f}min")
        print("    Starting fresh ComfyUI...")
        proc = start_comfyui()
        print(f"    Ready (PID {proc.pid})")

        if not upload_image(name):
            print(f"    SKIP: no base image")
            stop_comfyui(proc)
            continue

        seed = 42 + i * 11
        wf = build_wf(f"{name}.png", prompt, negative, name,
                      length=L, steps=steps, cfg=cfgs, seed=seed)
        r = queue(wf)
        pid = r["prompt_id"]
        print(f"    prompt_id: {pid}")

        out_path = os.path.join(OUTPUT, f"{name}.mp4")
        ok = wait_dl(pid, out_path, timeout=2400)

        print("    Stopping ComfyUI...")
        stop_comfyui(proc)

        if ok:
            size_mb = os.path.getsize(out_path) / (1024 * 1024)
            print(f"    OK ({size_mb:.1f}MB)")
        elif ok is False:
            print(f"    WARN: no video")
        else:
            print(f"    TIMEOUT (40min)")

    print(f"\nDone. Videos in {OUTPUT}")


if __name__ == "__main__":
    main()
