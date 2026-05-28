#!/usr/bin/env python3
"""Generate 5 base images using RealVisXL v5 for Xianyu AIGC samples."""
import json, time, os, urllib.request, urllib.error

COMFY_URL = "http://localhost:8188"
OUTPUT_DIR = "/home/rusliu/xianyu_samples/01_base_images"
CKPT = "realvisxlV50_v50Bakedvae.safetensors"

SAMPLES = {
    "s1_perfume": {
        "positive": (
            "luxury perfume bottle on black marble pedestal, dark studio background, "
            "single spotlight from above, glass refraction, golden liquid inside, "
            "product photography, 8K, sharp focus, commercial lighting, minimalist"
        ),
        "negative": (
            "text, letters, watermark, logo, busy background, multiple objects, "
            "harsh shadows, reflection of camera or photographer"
        ),
    },
    "s2_hotpot": {
        "positive": (
            "steaming hotpot restaurant dish, boiling red chili oil broth, "
            "fresh meat slices and vegetables floating, top-down overhead view, "
            "warm ambient lighting, appetizing food photography, professional culinary shot, "
            "shallow depth of field, 8K"
        ),
        "negative": (
            "text, watermark, logo, people, hands, chopsticks, "
            "plate edges, messy table, cold food, dull colors"
        ),
    },
    "s3_cyberpunk": {
        "positive": (
            "cyberpunk city street at night, wet pavement reflecting neon lights, "
            "rain just stopped, tall futuristic buildings with holographic signs, "
            "cinematic composition, Blade Runner aesthetic, atmospheric, "
            "purple and cyan color palette, 8K"
        ),
        "negative": (
            "text, readable letters, watermark, people, cars, vehicles, "
            "daylight, natural sky, green trees, rural, old buildings, sunny"
        ),
    },
    "s4_vintage": {
        "positive": (
            "vintage photograph of a young woman smiling, 1990s style, "
            "warm afternoon sunlight, shallow depth of field, portrait orientation, "
            "shoulders up, natural expression, analog film grain subtle"
        ),
        "negative": (
            "text, watermark, modern clothing, smartphone, "
            "selfie style, studio lighting, artificial pose"
        ),
    },
    "s5_realestate": {
        "positive": (
            "bright modern living room interior, warm sunlight through large windows, "
            "minimalist furniture, light wood flooring, white walls, indoor plants, "
            "clean and airy, real estate photography style, wide angle view, "
            "professional interior design shot, 8K"
        ),
        "negative": (
            "text, watermark, people, pets, clutter, mess, "
            "dark shadows, cold lighting, old furniture, damaged walls, cables visible"
        ),
    },
}


def queue(wf):
    data = json.dumps({"prompt": wf}).encode()
    r = urllib.request.Request(f"{COMFY_URL}/prompt", data=data)
    with urllib.request.urlopen(r) as resp:
        return json.loads(resp.read())


def wait_for_image(pid, timeout=300):
    """Wait for SaveImage output, return filename or None."""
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
                return False  # done but no image
        except Exception:
            pass
        time.sleep(3)
    return None


def build_sdxl_workflow(positive, negative, prefix, seed=42,
                        width=832, height=480, steps=20, cfg=7.0):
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
            "inputs": {"images": ["6", 0], "filename_prefix": prefix},
            "class_type": "SaveImage",
        },
    }


def main():
    print("=" * 60)
    print("SDXL Base Image Generation — RealVisXL v5")
    print(f"Output: {OUTPUT_DIR}")
    print("=" * 60)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for name, cfg in SAMPLES.items():
        print(f"\n[{name}]")
        print(f"    prompt: {cfg['positive'][:80]}...")

        wf = build_sdxl_workflow(cfg["positive"], cfg["negative"], name, seed=42)
        r = queue(wf)
        pid = r["prompt_id"]
        print(f"    prompt_id: {pid}")

        result = wait_for_image(pid)
        if result:
            # Download the image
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
            print(f"    WARN: no output image")
        else:
            print(f"    TIMEOUT")

    print(f"\nDone. Images in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
