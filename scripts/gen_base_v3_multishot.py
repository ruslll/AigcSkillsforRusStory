#!/usr/bin/env python3
"""Generate 15 new base images for multi-shot xianyu showcase v3 — uploaded to GPU."""
import json, time, os, urllib.request, urllib.error

COMFY_URL = "http://localhost:8188"
OUTPUT_DIR = "/home/rusliu/xianyu_samples/01_base_images"
CKPT = "realvisxlV50_v50Bakedvae.safetensors"

# 15 new shots across 5 scenes (3 per scene)
SHOTS = {
    # === s1_perfume: 产品 → 细节 → 品牌 ===
    "s1_shot2_closeup": {
        "positive": (
            "Extreme macro close-up of a luxury perfume crystal stopper, "
            "intricate diamond-cut facets catching and refracting golden light, "
            "tiny prismatic rainbow caustics dancing across the glass surface, "
            "shallow depth of field with beautiful bokeh circles in warm amber background, "
            "luxury product photography, 8K detail shot, dark elegant atmosphere"
        ),
        "negative": "scratch, fingerprint, dust, dull, plastic, fake crystal, text, watermark",
    },
    "s1_shot3_liquid": {
        "positive": (
            "Macro shot of smooth golden perfume liquid flowing gracefully inside crystal glass, "
            "silky fluid dynamics with elegant swirls and curves, warm amber backlight "
            "illuminating the liquid from behind, tiny gold particles suspended in the fluid, "
            "luxury cosmetic advertising photography, sensual liquid motion frozen in time, 8K"
        ),
        "negative": "bubbles, granular, caviar texture, cloudy, frosted glass, dirty, text, watermark",
    },
    "s1_shot4_brand": {
        "positive": (
            "A luxury perfume bottle standing elegantly on a reflective black marble pedestal, "
            "soft dramatic spotlight from above creating a perfect halo on the dark surface, "
            "beautiful out-of-focus golden bokeh circles in the deep black background, "
            "cinematic product hero shot, jewelry-luxury photography style, "
            "minimalist composition, 8K"
        ),
        "negative": "cluttered, busy background, multiple objects, harsh light, text, watermark, label",
    },

    # === s2_hotpot: 食材 → 变色 → 成品 ===
    "s2_shot2_meat": {
        "positive": (
            "Close-up top-down view of a pair of chopsticks lowering a thin slice of "
            "fresh marbled beef into bubbling red chili oil hotpot broth, "
            "the meat just touching the surface creating a small sizzle ring, "
            "golden oil shimmering around the meat, steam wisps rising gently, "
            "appetizing warm golden lighting, food cinematography, shallow depth of field, 4K"
        ),
        "negative": "overcooked, burnt, frozen, raw grey meat, fake plastic, dark lighting, text, watermark",
    },
    "s2_shot3_steam": {
        "positive": (
            "Close-up macro shot of the surface of a boiling red chili broth, "
            "delicate thin wisps of aromatic steam rising vertically from the bubbling center, "
            "Sichuan peppercorns and chili peppers gently bobbing on the glossy oil surface, "
            "warm steam backlit by golden overhead light creating ethereal glow, "
            "sensual food cinematography, slow motion aesthetic, 4K"
        ),
        "negative": "fog, haze, heavy smoke, steam filling frame, cold blue, dark, text, watermark",
    },
    "s2_shot4_plating": {
        "positive": (
            "Beautifully plated hotpot ingredients on a dark slate board, "
            "artfully arranged: marbled beef slices fanned out, fresh green vegetables, "
            "golden mushrooms, translucent vermicelli, dipping sauce in a small ceramic bowl, "
            "warm golden rim light from above, restaurant menu photography, "
            "Michelin-level food presentation, 4K"
        ),
        "negative": "messy, cheap plastic plates, cluttered, fast food, overhead fluorescent, text, watermark",
    },

    # === s3_cyberpunk: 细节 → 反射 → 全景 ===
    "s3_shot2_neon": {
        "positive": (
            "Close-up of a massive flickering pink and cyan neon sign on a cyberpunk building wall, "
            "Japanese katakana characters glowing with electric buzz, "
            "small sparks and flicker effects visible in the neon tubes, "
            "wet surface below reflecting the neon colors, "
            "rain droplets on the sign casing, cyberpunk aesthetic, Blade Runner style, 4K"
        ),
        "negative": "daylight, natural light, clean dry surface, blue sky, green plants, text errors, watermark",
    },
    "s3_shot3_reflection": {
        "positive": (
            "Ground-level view of a wet cyberpunk alley puddle reflecting pink and cyan neon signs, "
            "light rain creating perfect concentric ripple circles on the water surface, "
            "the inverted neon cityscape visible in the reflection, "
            "oil-slick rainbow patterns on the water edges, "
            "cinematic Blade Runner rain photography, moody atmospheric, 4K"
        ),
        "negative": "clear sky, clean water, swimming pool, natural reflection, sunny, text, watermark",
    },
    "s3_shot4_skyline": {
        "positive": (
            "Wide establishing shot of a futuristic cyberpunk city skyline at night, "
            "towering skyscrapers with countless holographic neon advertisements, "
            "flying vehicle light trails streaking between buildings, "
            "dense atmospheric haze at lower levels glowing orange and purple, "
            "distant mega-structures silhouetted against a dark polluted sky, "
            "aerial cinematography, Blade Runner 2049 aesthetic, 4K epic scale"
        ),
        "negative": "daylight, blue sky, nature, trees, park, clean air, modern glass buildings, text, watermark",
    },

    # === s4_vintage: 儿童 → 情侣 → 家庭 ===
    "s4_shot2_child": {
        "positive": (
            "A faded vintage color photograph of a young East Asian Chinese child "
            "around 5 years old, wearing 1990s style colorful children clothes, "
            "playing with a simple wooden toy in a sunlit courtyard, "
            "genuine innocent smile, warm nostalgic film grain, "
            "slightly faded colors typical of 1990s Chinese family photo albums, "
            "the photo has soft natural window light, old photo texture, 4K"
        ),
        "negative": "Western child, Caucasian, blonde hair, modern clothes, smartphone, digital perfect, text, watermark",
    },
    "s4_shot3_couple": {
        "positive": (
            "A vintage wedding photograph of a young East Asian Chinese couple, "
            "the bride wearing a traditional red Chinese wedding dress qipao, "
            "the groom in a simple dark suit, both smiling shyly at the camera, "
            "1980s Chinese wedding photography style, slightly yellowed print, "
            "soft diffused studio flash lighting, nostalgic warm tones, "
            "tender romantic atmosphere, old photo album aesthetic, 4K"
        ),
        "negative": "Western couple, Caucasian, modern wedding dress, white gown, digital photography, text, watermark",
    },
    "s4_shot4_family": {
        "positive": (
            "A vintage Chinese family group photograph from the 1980s, "
            "three generations: elderly grandparents seated in the center, "
            "parents standing behind, a young child on the grandmother's lap, "
            "all East Asian Chinese faces with natural expressions, "
            "classic Chinese photo studio backdrop with soft drape, "
            "slightly faded warm-toned print with subtle film grain, "
            "nostalgic family portrait, old photograph texture, 4K"
        ),
        "negative": "Western faces, Caucasian family, modern clothing, smartphone, digital clean, text, watermark",
    },

    # === s5_realestate: 客厅(已有) → 卧室 → 厨房 → 景观 ===
    "s5_shot2_bedroom": {
        "positive": (
            "A bright serene modern bedroom with a king-sized bed dressed in white linen, "
            "soft morning sunlight streaming through sheer floor-to-ceiling curtains, "
            "creating gentle light patterns on the wooden floor, "
            "a small indoor plant on the bedside table, minimalist warm decor, "
            "cozy residential atmosphere, luxury real estate interior photography, "
            "wide-angle lens capturing the full room depth, 4K"
        ),
        "negative": "messy, unmade bed, clothes on floor, dark, cold blue, hotel look, cluttered, text, watermark",
    },
    "s5_shot3_kitchen": {
        "positive": (
            "A bright modern open-plan kitchen with a large white marble island in the center, "
            "warm morning sunlight pouring through a wide window over the sink, "
            "fresh herbs in small pots on the windowsill, stainless steel appliances, "
            "wooden bar stools at the island, warm inviting residential atmosphere, "
            "luxury real estate interior photography, wide-angle perspective, 4K"
        ),
        "negative": "dirty dishes, cluttered counter, dark, industrial, restaurant kitchen, text, watermark",
    },
    "s5_shot4_view": {
        "positive": (
            "View from a high-rise apartment balcony looking out over a modern cityscape, "
            "golden hour warm sunlight bathing the buildings in amber glow, "
            "a glass balcony railing in the foreground with two empty elegant chairs, "
            "small table with a coffee cup suggesting morning ritual, "
            "distant mountains faintly visible through the warm haze, "
            "luxury real estate lifestyle photography, aspirational living, 4K"
        ),
        "negative": "cluttered balcony, laundry, messy, grey overcast, polluted sky, text, watermark",
    },
}


def queue(wf):
    data = json.dumps({"prompt": wf}).encode()
    r = urllib.request.Request(f"{COMFY_URL}/prompt", data=data)
    with urllib.request.urlopen(r) as resp:
        return json.loads(resp.read())


def wait_for(pid, timeout=300):
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = urllib.request.Request(f"{COMFY_URL}/history/{pid}")
            with urllib.request.urlopen(r) as resp:
                h = json.loads(resp.read())
            if pid in h:
                for no in h[pid]["outputs"].values():
                    for img in no.get("images", []):
                        return img["filename"]
                return False
        except Exception:
            pass
        time.sleep(2)
    return None


def build_sdxl(prompt, negative, seed=42, steps=25, cfg=7.5, width=832, height=480):
    return {
        "1": {"inputs": {"ckpt_name": CKPT}, "class_type": "CheckpointLoaderSimple"},
        "2": {"inputs": {"text": prompt, "clip": ["1", 1]}, "class_type": "CLIPTextEncode"},
        "3": {"inputs": {"text": negative + ", low quality, blurry, ugly, watermark, text, signature", "clip": ["1", 1]}, "class_type": "CLIPTextEncode"},
        "4": {"inputs": {"seed": seed, "steps": steps, "cfg": cfg, "sampler_name": "euler", "scheduler": "normal", "denoise": 1.0, "model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0], "latent_image": ["5", 0]}, "class_type": "KSampler"},
        "5": {"inputs": {"width": width, "height": height, "batch_size": 1}, "class_type": "EmptyLatentImage"},
        "6": {"inputs": {"samples": ["4", 0], "vae": ["1", 2]}, "class_type": "VAEDecode"},
        "7": {"inputs": {"images": ["6", 0], "filename_prefix": "xianyu_v3"}, "class_type": "SaveImage"},
    }


def download_and_rename(filename, target_name):
    """Download generated image from ComfyUI output and save with target name."""
    import subprocess as sp
    src = os.path.join("/home/rusliu/aigc_agent/comfyui/output", filename)
    # Find the file (ComfyUI adds _00001 suffix)
    for suffix in ["", "_00001", "_00001_"]:
        for ext in [".png", ".jpg"]:
            candidate = src.replace(".png", f"{suffix}{ext}") if suffix else src
            r = sp.run(["test", "-f", candidate], capture_output=True)
            if r.returncode == 0:
                sp.run(["cp", candidate, os.path.join(OUTPUT_DIR, f"{target_name}.png")])
                return True
    return False


def main():
    print("=" * 60)
    print("Multi-Shot Base Images v3 — 15 new shots across 5 scenes")
    print("=" * 60)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    total = len(SHOTS)
    for i, (name, cfg) in enumerate(SHOTS.items()):
        print(f"\n[{i+1}/{total}] {name}")
        wf = build_sdxl(cfg["positive"], cfg["negative"], seed=42 + i * 7)
        r = queue(wf)
        pid = r["prompt_id"]
        filename = wait_for(pid, timeout=180)
        if filename:
            ok = download_and_rename(filename, name)
            print(f"  OK: {name}.png")
        else:
            print(f"  FAIL: no output")

    print(f"\nDone. Images in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
