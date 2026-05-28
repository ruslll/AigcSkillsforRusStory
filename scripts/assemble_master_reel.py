#!/usr/bin/env python3
"""Master Reel: combine 5 multi-shot scenes into one 3-min showcase. Long-video capability proof."""
import os, subprocess, json

OUT = os.path.expanduser("~/xianyu_samples/03_final")
SRC = os.path.join(OUT, "v3_multishot")
FONT_T = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"
FONT_S = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
W, H = 720, 1280


def d(fp):
    r = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json",
                        "-show_format", fp], capture_output=True, text=True)
    return float(json.loads(r.stdout)["format"]["duration"])


def gen_bgm(dur, out, mood="ambient"):
    vol = {"ambient": 0.04, "warm": 0.05, "bright": 0.035, "dark": 0.045}.get(mood, 0.04)
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", (f"anoisesrc=d={dur+3}:c=pink:a=0.3,"
               f"lowpass=f=350,volume={vol},"
               f"aecho=0.8:0.7:40:0.3,aecho=0.8:0.7:80:0.2,"
               f"afade=t=in:d=2,afade=t=out:st={dur-2}:d=3"),
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", out,
    ], capture_output=True)


def make_opening_card(dur=4.0):
    """Generate a simple opening title card video."""
    out = os.path.join(OUT, "master", "_opening.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"color=c=0x0a0a0a:s={W}x{H}:d={dur}:r=24",
        "-f", "lavfi",
        "-i", f"anullsrc=r=48000:cl=mono:d={dur}",
        "-vf",
        f"drawtext=text='AIGC 视频制作':fontsize=52:fontcolor=#FFD700@0.95:"
        f"x=(w-text_w)/2:y=(h-text_h)/2-30:fontfile={FONT_T}:"
        f"borderw=3:bordercolor=black@0.5,"
        f"drawtext=text='能力展示':fontsize=28:fontcolor=white@0.80:"
        f"x=(w-text_w)/2:y=(h-text_h)/2+40:fontfile={FONT_B},"
        f"fade=t=in:d=0.5,fade=t=out:st={dur-0.8}:d=0.8",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        "-t", str(dur), out,
    ]
    subprocess.run(cmd, capture_output=True)
    return out


def make_closing_card(dur=5.0):
    """Generate closing CTA card."""
    out = os.path.join(OUT, "master", "_closing.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"color=c=0x0a0a0a:s={W}x{H}:d={dur}:r=24",
        "-f", "lavfi",
        "-i", f"anullsrc=r=48000:cl=mono:d={dur}",
        "-vf",
        f"drawtext=text='闲鱼搜索':fontsize=36:fontcolor=white@0.85:"
        f"x=(w-text_w)/2:y=(h-text_h)/2-50:fontfile={FONT_T},"
        f"drawtext=text='AIGC 视频制作':fontsize=44:fontcolor=#FFD700@0.95:"
        f"x=(w-text_w)/2:y=(h-text_h)/2+10:fontfile={FONT_S}:"
        f"borderw=3:bordercolor=black@0.5,"
        f"drawtext=text='产品展示·美食视频·空镜素材·老照片复活·房产漫游':"
        f"fontsize=16:fontcolor=white@0.65:"
        f"x=(w-text_w)/2:y=(h-text_h)/2+70:fontfile={FONT_B},"
        f"fade=t=in:d=0.5",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        "-t", str(dur), out,
    ]
    subprocess.run(cmd, capture_output=True)
    return out


def build_master(available_scenes):
    """Build master reel with crossfade between scenes."""
    od = os.path.join(OUT, "master")
    os.makedirs(od, exist_ok=True)

    # Opening and closing cards
    opening = make_opening_card()
    closing = make_closing_card()

    # Collect all scene videos + opening/closing
    all_vids = [opening] + [s["path"] for s in available_scenes] + [closing]
    all_durs = [d(v) for v in all_vids]
    total_dur_without_xfade = sum(all_durs)
    xfade_count = len(all_vids) - 1
    total_adjusted = total_dur_without_xfade - xfade_count * 0.7

    # Scene titles for text overlays
    scene_labels = ["电商产品展示", "餐饮美食视频", "空镜素材生成",
                    "老照片复活", "房产室内漫游"]

    # Build filter: crossfade all segments
    XF = 0.7
    lines = []

    # Prepare all segments (collect from already-vertical videos)
    for i in range(len(all_vids)):
        lines.append(f"[{i}:v]null[prep{i}];")

    # Crossfade chain
    prev = "prep0"
    cum = 0
    for i in range(1, len(all_vids)):
        cum += all_durs[i-1] - (XF if i > 1 else 0)
        offset = cum - XF
        lines.append(f"[{prev}][prep{i}]xfade=transition=fade:duration={XF}:offset={offset}[xfade{i}];")
        prev = f"xfade{i}"
    lines.append(f"[{prev}]null[joined];")

    # Gold line
    lines.append(f"[joined]drawbox=x=0:y=0:w={W}:h=4:color=#FFD700@0.5:t=fill[branded];")

    # Scene transition labels: show current scene title at segment start
    cum_t = all_durs[0] - XF  # after opening
    for i, label in enumerate(scene_labels):
        t_start = cum_t + XF
        t_end = t_start + all_durs[i+1] - XF
        lines.append(
            f"[branded]drawtext=text='{label}':fontsize=22:fontcolor=#FFD700@0.85:"
            f"x=20:y=100:fontfile={FONT_B}:borderw=2:bordercolor=black@0.5:"
            f"enable='between(t,{t_start},{t_start+2})'[t{i}a];"
        )
        cum_t += all_durs[i+1] - XF
        branded = f"t{i}a"

    # Fade out
    lines.append(f"[{branded}]fade=t=out:st={total_adjusted-1.5}:d=1.5[vout];")

    # BGM (warm ambient, slightly varied per mood)
    bgm_file = os.path.join(od, "_master_bgm.m4a")
    gen_bgm(total_adjusted + 3, bgm_file, "warm")

    lines.append(f"[{len(all_vids)}:a]volume=0.18[bgm_];")
    lines.append(f"[bgm_]afade=t=out:st={total_adjusted-2}:d=2[aout]")

    fc = "\n".join(lines)
    fc_file = os.path.join(od, "_master_filter.txt")
    with open(fc_file, "w") as f:
        f.write(fc)

    out_mp4 = os.path.join(od, "master_reel_v3.mp4")
    cmd = ["ffmpeg", "-y"]
    for v in all_vids:
        cmd.extend(["-i", v])
    cmd.extend(["-i", bgm_file])
    cmd.extend([
        "-filter_complex_script", fc_file,
        "-map", "[vout]", "-map", "[aout]",
        "-t", str(total_adjusted),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
        out_mp4,
    ])

    print(f"Master reel: {len(all_vids)} segments, {total_adjusted:.1f}s")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 10000:
        kb = os.path.getsize(out_mp4) / 1024
        print(f"  OK: {kb:.0f}KB, {d(out_mp4):.1f}s → {out_mp4}")
        return out_mp4
    else:
        print(f"  FAILED")
        for line in r.stderr.split("\n"):
            if any(w in line.lower() for w in ["error", "invalid"]):
                print(f"  {line[:200]}")
        return None


def main():
    print("=" * 60)
    print("Master Reel — 5-Scene Showcase + Opening + Closing")
    print("=" * 60)

    available = []
    for name in ["s1_perfume", "s2_hotpot", "s3_cyberpunk", "s4_vintage", "s5_realestate"]:
        # Try multi-shot first, fall back to single-shot v3
        for src_dir, suffix in [(SRC, "_v3.mp4"), (os.path.join(OUT, "v3"), "_v3.mp4")]:
            vp = os.path.join(src_dir, f"{name}{suffix}")
            if os.path.exists(vp):
                available.append({"name": name, "path": vp, "dur": d(vp)})
                print(f"  [{name}] {d(vp):.1f}s")
                break
        else:
            print(f"  [{name}] MISSING")

    if len(available) < 3:
        print("Not enough scenes — need at least 3")
        return

    build_master(available)


if __name__ == "__main__":
    main()
