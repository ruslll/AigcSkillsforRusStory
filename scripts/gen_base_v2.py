#!/usr/bin/env python3
"""Regenerate all 5 base images with improved prompts — Xianyu AIGC v2."""
import json, time, os, urllib.request, urllib.error, urllib.parse

COMFY_URL = "http://localhost:8188"
OUTPUT_DIR = "/home/rusliu/xianyu_samples/01_base_images"
CKPT = "realvisxlV50_v50Bakedvae.safetensors"

SAMPLES = {
    "s1_perfume": {
        "positive": (
            "elegant perfume bottle with smooth curved glass, faceted crystal stopper, "
            "silky golden liquid inside with gentle flowing viscosity, NOT granular, "
            "single dramatic spotlight creating clean caustic light patterns through glass, "
            "dark grey marble pedestal, pitch black studio background, "
            "luxury product photography, glass refraction caustics, polished surface highlights, "
            "8K, sharp focus, commercial lighting, minimalist composition"
        ),
        "negative": (
            "text, letters, watermark, logo, busy background, multiple bottles, "
            "granular texture, bubbles, particles inside liquid, cloudy glass, "
            "frosted glass, rough surface, fish eggs, caviar, grain, beads, dots"
        ),
    },
    "s2_hotpot": {
        "positive": (
            "steaming hotpot with rich red chili oil broth bubbling, fresh meat slices "
            "and green vegetables artistically arranged, top-down overhead view, "
            "thin delicate steam wisps rising, bright warm lighting making the chili oil "
            "glossy and appetizing, professional food cinematography, 8K, "
            "shallow depth of field at edges, vibrant red and green colors"
        ),
        "negative": (
            "text, watermark, logo, people, hands, chopsticks in frame, "
            "plate edges, messy scattered food, cold congealed oil, dull gray colors, "
            "heavy thick fog, smoke, haze, dark shadows, burnt food, empty pot"
        ),
    },
    "s3_cyberpunk": {
        "positive": (
            "cyberpunk city street after rain at night, wet asphalt reflecting "
            "pink and cyan neon signs, tall futuristic skyscrapers with holographic "
            "advertisements in Japanese and Chinese, Blade Runner 2049 aesthetic, "
            "shallow puddles on the ground mirroring neon lights, atmospheric haze "
            "at street level, cinematic wide composition, 8K, purple and teal palette"
        ),
        "negative": (
            "text, readable letters, legible words, watermark, people, cars, vehicles, "
            "daylight, natural blue sky, green trees, rural buildings, old architecture, "
            "sunny weather, clean dry street"
        ),
    },
    "s4_vintage": {
        "positive": (
            "vintage color photograph of a young East Asian Chinese woman smiling warmly, "
            "1990s Chinese family photo style, shoulder-length black hair, "
            "soft afternoon sunlight through window, warm slightly faded colors, "
            "shallow depth of field, portrait orientation, shoulders up, "
            "natural candid expression, analog film aesthetic, subtle film grain, "
            "wearing simple white blouse, home interior background softly blurred"
        ),
        "negative": (
            "text, watermark, modern smartphone, selfie angle, studio lighting, "
            "artificial heavy makeup, Western face, Caucasian, blonde hair, "
            "blue eyes, double eyelids surgery look, beauty filter, AI generated look, "
            "plastic skin texture, unnatural skin smoothing"
        ),
    },
    "s5_realestate": {
        "positive": (
            "bright modern living room interior, warm golden sunlight streaming through "
            "large floor-to-ceiling windows, sheer white curtains, minimalist Scandinavian "
            "furniture with warm wood accents, light oak flooring, indoor monstera plant "
            "in ceramic pot, clean white walls with one abstract art print, "
            "airy and spacious feel, real estate photography style, wide angle view, "
            "professional interior design magazine shot, 8K, inviting atmosphere"
        ),
        "negative": (
            "text, watermark, people, pets, clutter on surfaces, mess, "
            "dark heavy shadows, cold blue lighting, old-fashioned furniture, "
            "damaged walls, visible electrical cables, ceiling visible at top edge, "
            "fisheye distortion, HDR oversaturated look"
        ),
    },
}


def queue(wf):
    data = json.dumps({"prompt": wf}).encode()
    r = urllib.request.Request(f"{COMFY_URL}/prompt", data=data)
    with urllib.request.urlopen(r) as resp:
        return json.loads(resp.read())


def wait_for_image(pid, timeout=300):
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = urllib.request.Request(f"{COMFY_URL}/history/{pid}")
            with urllib.request.urlopen(r) as resp:
                h = json.loads(resp.read())
            if pid in h:
                outputs = h[pid]["outputs"]
                for node_id in outputs:
                    images = outputs[node_id].get("images", [])
                    if images:
                        return images[0]
                return False
        except Exception:
            pass
        time.sleep(3)
    return None


def build_sdxl_workflow(positive, negative, prefix, seed=42,
                        width=832, height=480, steps=25, cfg=7.5):
    return {
        "1": {
            "inputs": {"ckpt_name": CKPT},
            "class_type": "CheckpointLoaderSimple",
        },
        "2": {
            "inputs": {"text": positive, "clip": ["1", 1]},
            "class_type": "CLIPTextEncode",
        },
        "3": {
            "inputs": {"text": negative, "clip": ["1", 1]},
            "class_type": "CLIPTextEncode",
        },
        "4": {
            "inputs": {"width": width, "height": height, "batch_size": 1},
            "class_type": "EmptyLatentImage",
        },
        "5": {
            "inputs": {
                "model": ["1", 0],
                "positive": ["2", 0],
                "negative": ["3", 0],
                "latent_image": ["4", 0],
                "seed": seed,
                "steps": steps,
                "cfg": cfg,
                "sampler_name": "euler",
                "scheduler": "normal",
                "denoise": 1.0,
            },
            "class_type": "KSampler",
        },
        "6": {
            "inputs": {"samples": ["5", 0], "vae": ["1", 2]},
            "class_type": "VAEDecode",
        },
        "7": {
            "inputs": {"images": ["6", 0], "filename_prefix": prefix + "_v2"},
            "class_type": "SaveImage",
        },
    }


def main():
    print("=" * 60)
    print("SDXL Base Image v2 — Improved Prompts")
    print(f"Output: {OUTPUT_DIR}")
    print("=" * 60)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for i, (name, cfg) in enumerate(SAMPLES.items()):
        print(f"\n[{i+1}/5] {name}")
        print(f"    prompt: {cfg['positive'][:100]}...")

        wf = build_sdxl_workflow(cfg["positive"], cfg["negative"], name, seed=42 + i * 7)
        r = queue(wf)
        pid = r["prompt_id"]
        print(f"    prompt_id: {pid}")

        result = wait_for_image(pid)
        if result:
            params = urllib.parse.urlencode({
                "filename": result["filename"],
                "subfolder": result.get("subfolder", ""),
                "type": result.get("type", "output"),
            })
            img_data = urllib.request.urlopen(f"{COMFY_URL}/view?{params}").read()
            out_path = os.path.join(OUTPUT_DIR, f"{name}.png")
            with open(out_path, "wb") as f:
                f.write(img_data)
            size_kb = os.path.getsize(out_path) / 1024
            print(f"    OK: {size_kb:.0f}KB → {out_path}")
        elif result is False:
            print(f"    WARN: no output — continuing")
        else:
            print(f"    TIMEOUT — continuing")

    print(f"\nDone. Images in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
