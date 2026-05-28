#!/usr/bin/env python3
"""Wan2.1 I2V — 5 Xianyu AIGC sample videos using GGUF Q8_0 on V100."""
import json, time, os, urllib.request, urllib.error, urllib.parse

COMFY_URL = "http://localhost:8188"
INPUT_DIR = "/home/rusliu/xianyu_samples/01_base_images"
OUTPUT = "/home/rusliu/xianyu_samples/02_video_clips"

UNET = "wan2.1-i2v-14b-480p-Q8_0.gguf"
CLIP = "umt5_xxl_fp16.safetensors"
VAE = "wan_2.1_vae.safetensors"

COMMON_NEGATIVE = (
    "low quality, blurry, distorted, ugly, watermark, text, letters, characters, "
    "static, still image, jpeg artifacts, oversaturated, cartoon, painting, "
    "jump cut, abrupt transition, camera shake, teleporting objects"
)

SAMPLES = {
    "s1_perfume": {
        "positive": (
            "A luxury perfume bottle slowly rotating clockwise on a dark marble surface, "
            "golden particles gently floating upward around the bottle, internal liquid "
            "shimmering with subtle golden light, soft spotlight creating elegant highlights "
            "on glass surface, smooth continuous slow motion, cinematic product commercial, "
            "single continuous shot, 4K quality"
        ),
        "negative_extra": (
            "fast rotation, sudden movement, objects appearing or disappearing, "
            "multiple bottles, background change, harsh glare, reflection artifacts"
        ),
        "length": 49, "steps": 15, "cfg": 6.5,
    },
    "s2_hotpot": {
        "positive": (
            "Top-down view of a boiling hotpot, red chili oil broth bubbling vigorously, "
            "thin wisps of steam rising gently from the surface, chili peppers and spices "
            "slowly drifting on the broth, one piece of meat being gently lifted, "
            "appetizing slow motion food cinematography, warm golden lighting, "
            "smooth continuous movement, single continuous shot, 4K"
        ),
        "negative_extra": (
            "fog, haze, heavy smoke, mist, whole room visible, "
            "dark lighting, cold tones, raw food, empty pot"
        ),
        "length": 49, "steps": 15, "cfg": 6.0,
    },
    "s3_cyberpunk": {
        "positive": (
            "Slow cinematic dolly forward through a cyberpunk street at night, "
            "neon lights reflecting on wet pavement, light rain drizzle falling, "
            "distant holographic signs flickering, atmospheric fog at ground level, "
            "smooth camera movement steady push-in, single continuous shot, "
            "Blade Runner aesthetic, 4K cinematic quality"
        ),
        "negative_extra": (
            "camera shake, handheld motion, people appearing, vehicles, "
            "daylight, natural sky, green plants, clean street"
        ),
        "length": 81, "steps": 20, "cfg": 7.0,
    },
    "s4_vintage": {
        "positive": (
            "Gentle portrait animation of a person smiling warmly, subtle eye blink, "
            "hair slightly moving in a soft breeze, warm afternoon sunlight shifting "
            "subtly across the face, background leaves rustling very gently, "
            "natural subtle motion only, photorealistic, nostalgic atmosphere, "
            "alive but not dramatic, Harry Potter living portrait style, "
            "single continuous shot, 4K"
        ),
        "negative_extra": (
            "fast movement, head turning, body movement, walking, hand gestures, "
            "mouth talking, exaggerated expression, face morphing, identity change, "
            "unnatural face distortion, background completely changing, camera zoom"
        ),
        "length": 33, "steps": 12, "cfg": 5.5,
    },
    "s5_realestate": {
        "positive": (
            "Smooth slow dolly-in through a bright modern living room, "
            "sunlight streaming through large windows, sheer curtains gently swaying "
            "in a light breeze, indoor plant leaves subtly moving, "
            "camera slowly pushing forward toward the room center, "
            "warm and airy atmosphere, real estate walkthrough cinematography, "
            "single continuous smooth shot, 4K"
        ),
        "negative_extra": (
            "camera shake, handheld motion, furniture moving or changing, "
            "walls warping, people appearing, pets, dark shadows, cold lighting, "
            "ceiling visible, distorted perspective, fisheye effect"
        ),
        "length": 81, "steps": 20, "cfg": 7.0,
    },
}


def queue(wf):
    data = json.dumps({"prompt": wf}).encode()
    r = urllib.request.Request(f"{COMFY_URL}/prompt", data=data)
    with urllib.request.urlopen(r) as resp:
        return json.loads(resp.read())


def wait_dl(pid, out_path, timeout=1800):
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
    wf = {
        "1": {
            "inputs": {"unet_name": UNET},
            "class_type": "UnetLoaderGGUF",
        },
        "2": {
            "inputs": {"clip_name": CLIP, "type": "wan"},
            "class_type": "CLIPLoader",
        },
        "4": {
            "inputs": {"image": image_file},
            "class_type": "LoadImage",
        },
        "6": {
            "inputs": {"text": prompt, "clip": ["2", 0]},
            "class_type": "CLIPTextEncode",
        },
        "7": {
            "inputs": {"text": negative, "clip": ["2", 0]},
            "class_type": "CLIPTextEncode",
        },
        "8": {
            "inputs": {"model": ["1", 0], "shift": 8.0},
            "class_type": "ModelSamplingSD3",
        },
        "9": {
            "inputs": {
                "positive": ["6", 0],
                "negative": ["7", 0],
                "vae": ["13", 0],
                "width": width,
                "height": height,
                "length": length,
                "batch_size": 1,
                "start_image": ["4", 0],
            },
            "class_type": "WanImageToVideo",
        },
        "10": {
            "inputs": {
                "model": ["8", 0],
                "positive": ["9", 0],
                "negative": ["9", 1],
                "latent_image": ["9", 2],
                "seed": seed,
                "steps": steps,
                "cfg": cfg,
                "sampler_name": "euler",
                "scheduler": "simple",
                "denoise": 1.0,
            },
            "class_type": "KSampler",
        },
        "13": {
            "inputs": {"vae_name": VAE},
            "class_type": "VAELoader",
        },
        "11": {
            "inputs": {"samples": ["10", 0], "vae": ["13", 0]},
            "class_type": "VAEDecode",
        },
        "12": {
            "inputs": {
                "images": ["11", 0],
                "frame_rate": 16.0,
                "loop_count": 0,
                "filename_prefix": prefix,
                "format": "video/h264-mp4",
                "pix_fmt": "yuv420p",
                "crf": 19,
                "save_metadata": True,
                "trim_to_audio": False,
                "pingpong": False,
                "save_output": True,
            },
            "class_type": "VHS_VideoCombine",
        },
    }
    return wf


def main():
    print("=" * 60)
    print("Wan2.1 I2V GGUF — 5 Xianyu AIGC Samples")
    print(f"Model: {UNET} | 832x480 | euler+simple")
    print("=" * 60)

    os.makedirs(OUTPUT, exist_ok=True)

    total = len(SAMPLES)
    for i, (name, cfg) in enumerate(SAMPLES.items()):
        prompt = cfg["positive"]
        negative = cfg["negative_extra"] + ", " + COMMON_NEGATIVE
        L = cfg["length"]
        steps = cfg["steps"]
        cfgs = cfg["cfg"]
        duration = L / 16
        est = (L / 33) * (steps / 20) * 11  # rough estimate in minutes

        print(f"\n[{i+1}/{total}] {name} | L={L} ({duration:.1f}s) steps={steps} cfg={cfgs} | ~{est:.0f}min")

        image_file = f"{name}.png"
        wf = build_workflow(image_file, prompt, negative, name,
                            length=L, steps=steps, cfg=cfgs,
                            seed=42 + i * 10)
        r = queue(wf)
        pid = r["prompt_id"]
        print(f"    prompt_id: {pid}")

        out_path = os.path.join(OUTPUT, f"{name}.mp4")
        ok = wait_dl(pid, out_path, timeout=1800)
        if ok:
            size_mb = os.path.getsize(out_path) / (1024 * 1024)
            print(f"    OK ({size_mb:.1f}MB)")
        elif ok is False:
            print(f"    WARN: no video output — continuing")
        else:
            print(f"    TIMEOUT (30min) — continuing")
            break

    print(f"\nDone. Videos in {OUTPUT}")


if __name__ == "__main__":
    main()
