#!/usr/bin/env python3
"""Multi-shot v2: fixed crossfade timing, exact audio duration match, 48kHz audio."""
import os, subprocess, json

OUT = os.path.expanduser("~/xianyu_samples/03_final")
VIDEOS = os.path.expanduser("~/xianyu_samples/02_video_clips")

FONT_T = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"
FONT_S = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
W, H = 720, 1280
XFADE = 0.7


def d(fp):
    r = subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json",
                        "-show_format", fp], capture_output=True, text=True)
    return float(json.loads(r.stdout)["format"]["duration"])


def gen_bgm(dur_sec, out, mood="ambient"):
    vol = {"ambient": 0.04, "warm": 0.05, "bright": 0.035, "dark": 0.045}.get(mood, 0.04)
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", (f"anoisesrc=d={dur_sec+2}:c=pink:a=0.3,"
               f"lowpass=f=350,volume={vol},"
               f"aecho=0.8:0.7:40:0.3,aecho=0.8:0.7:80:0.2,"
               f"afade=t=in:d=1.5,afade=t=out:st={dur_sec-1}:d=2"),
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", out,
    ], capture_output=True)
    return out


def build_fc(shot_durs, n, adur, title, sub, target, url):
    """Fixed timing: each shot gets its own segment.
    Shot i occupies [segment_start[i], segment_start[i] + segment_len[i]].
    segment_len = shot_playback + freeze_end + 1s(freeze_start)
    Crossfade overlaps the END of segment i with START of segment i+1."""

    # Allocate: each shot gets at least its video duration + 1s freeze_start + 1s freeze_end
    min_per_shot = [vd + 2.0 for vd in shot_durs]  # vdur + 1s start freeze + 1s end freeze
    total_min = sum(min_per_shot)
    extra = max(0, adur - total_min)
    # Distribute extra time proportionally to freeze_end
    seg_lens = []
    for i, vd in enumerate(shot_durs):
        extra_i = extra * (vd / sum(shot_durs)) if sum(shot_durs) > 0 else extra / n
        seg_lens.append(vd + 2.0 + extra_i)

    # Build per-shot chains
    lines = []
    for i, vd in enumerate(shot_durs):
        fe = max(seg_lens[i] - vd - 1.0, 1.0)
        lines.append(
            f"[{i}:v]trim=0:1,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.3[fs{i}];"
            f"[{i}:v]trim=1:{vd+1},setpts=PTS-STARTPTS[body{i}];"
            f"[{i}:v]trim={vd}:{vd+1},setpts=PTS-STARTPTS,"
            f"loop=-1:1,trim=0:{fe},setpts=PTS-STARTPTS[fe{i}];"
            f"[fs{i}][body{i}][fe{i}]concat=n=3:v=1:a=0[cv{i}];"
        )
        lines.append(
            f"[cv{i}]split[cv{i}_bg][cv{i}_main];"
            f"[cv{i}_bg]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},boxblur=25:18[bg{i}];"
            f"[cv{i}_main]scale={W}:-1:flags=lanczos[main{i}];"
            f"[bg{i}][main{i}]overlay=(W-w)/2:(H-h)/2[prep{i}];"
        )

    # Crossfade with CORRECT offset calculation
    if n == 1:
        lines.append("[prep0]null[joined];")
    else:
        prev = "prep0"
        cum = 0
        for i in range(1, n):
            cum += seg_lens[i-1]  # end of previous shot (before any xfade)
            offset = cum - XFADE  # start xfade XFADE seconds before shot i begins
            lines.append(
                f"[{prev}][prep{i}]xfade=transition=fade:duration={XFADE}:offset={offset}[xfade{i}];"
            )
            prev = f"xfade{i}"
        lines.append(f"[{prev}]null[joined];")

    # Text overlays
    lines.append(f"[joined]drawbox=x=0:y=0:w={W}:h=4:color=#FFD700@0.5:t=fill[branded];")

    # Title
    lines.append(
        f"[branded]drawtext=text='{title}':fontsize=42:fontcolor=white@0.93:"
        f"x=(w-text_w)/2:y=if(lt(t\\,0.8)\\,-60\\,if(lt(t\\,1.4)\\,-60+(t-0.8)*233\\,80)):"
        f"fontfile={FONT_T}:borderw=3:bordercolor=black@0.5:"
        f"enable='between(t,0.6,{adur-2})'[t1];"
    )

    # Subtitle
    lines.append(
        f"[t1]drawtext=text='{sub}':fontsize=20:fontcolor=white@0.82:"
        f"x=(w-text_w)/2:y=if(lt(t\\,1.2)\\,140\\,if(lt(t\\,1.7)\\,140+(t-1.2)*20\\,130)):"
        f"fontfile={FONT_B}:borderw=2:bordercolor=black@0.4:"
        f"enable='between(t,1.0,{adur-2})'[t2];"
    )

    # Target pricing
    lines.append(
        f"[t2]drawtext=text='{target}':fontsize=16:fontcolor=#FFD700@0.92:"
        f"x=(w-text_w)/2:y=h-100:fontfile={FONT_B}:borderw=2:bordercolor=black@0.5:"
        f"box=1:boxcolor=black@0.35:boxborderw=10:"
        f"enable='between(t,2.0,{adur-3})'[t3];"
    )

    # URL persistent
    lines.append(
        f"[t3]drawtext=text='{url}':fontsize=15:fontcolor=white@0.72:"
        f"x=(w-text_w)/2:y=h-48:fontfile={FONT_B}:borderw=2:bordercolor=black@0.35:"
        f"enable='between(t,2.0,{adur-2})'[t4];"
    )

    # End card: centered big CTA, last 3 seconds
    lines.append(
        f"[t4]drawtext=text='{url}':fontsize=28:fontcolor=#FFD700@0.95:"
        f"x=(w-text_w)/2:y=(h-text_h)/2:fontfile={FONT_S}:"
        f"borderw=3:bordercolor=black@0.6:"
        f"box=1:boxcolor=black@0.5:boxborderw=20:"
        f"enable='between(t,{adur-3},{adur})'[t5];"
    )

    # Fade out
    lines.append(f"[t5]fade=t=out:st={adur-1.2}:d=1.2[vout];")

    # Audio: voiceover + BGM
    lines.append(f"[{n}:a]volume=1.0[vox];")
    lines.append(f"[{n+1}:a]volume=0.22[bgm_];")
    lines.append(f"[vox][bgm_]amix=inputs=2:duration=first:weights=1.0 0.28[aout]")

    return "\n".join(lines)


def assemble(name, info, bgm_mood="ambient"):
    voice = os.path.join(OUT, f"{name}_voice.mp3")
    if not os.path.exists(voice):
        return print(f"  SKIP: no voice")

    shots = info.get("shot_files", [])
    available = []
    for sf in shots:
        vp = os.path.join(VIDEOS, sf)
        if os.path.exists(vp):
            available.append(vp)
        else:
            print(f"  MISSING: {sf}")

    if not available:
        return print(f"  SKIP: no videos")

    adur = d(voice)
    shot_durs = [d(v) for v in available]
    n = len(available)

    od = os.path.join(OUT, "v3_multishot")
    os.makedirs(od, exist_ok=True)
    out_mp4 = os.path.join(od, f"{name}_v3.mp4")
    bgm = os.path.join(od, f"{name}_bgm.m4a")
    gen_bgm(adur, bgm, bgm_mood)

    fc = build_fc(shot_durs, n, adur,
                   info["title"], info["subtitle"], info["target"], info["url_hint"])

    fc_file = os.path.join(od, f"{name}_filter.txt")
    with open(fc_file, "w") as f:
        f.write(fc)

    cmd = ["ffmpeg", "-y"]
    for v in available:
        cmd.extend(["-stream_loop", "1", "-i", v])
    cmd.extend(["-i", voice, "-i", bgm])
    cmd.extend([
        "-filter_complex_script", fc_file,
        "-map", "[vout]", "-map", "[aout]",
        "-t", str(adur),
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
        out_mp4,
    ])

    print(f"  {name} ({adur:.1f}s, {n} shots, {W}x{H})...")
    r = subprocess.run(cmd, capture_output=True, text=True)

    if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 1000:
        kb = os.path.getsize(out_mp4) / 1024
        actual_dur = d(out_mp4)
        print(f"  OK: {kb:.0f}KB, {actual_dur:.1f}s")
        # Show shot timing
        cum = 0
        for i, sl in enumerate(shot_durs):
            print(f"    Shot {i+1}: video={sl:.1f}s, segment starts ~{cum:.1f}s")
            cum += shot_durs[i] + 2.0 + max(0, (adur - sum(shot_durs) - 2*n) / n)
        return out_mp4
    else:
        print(f"  FAILED")
        for line in r.stderr.split("\n"):
            if any(w in line.lower() for w in ["error", "invalid"]):
                print(f"  {line.strip()[:150]}")
        return None


def main():
    SCENES = {
        "s1_perfume": {
            "title": "电商产品展示", "subtitle": "一张产品图，AI 生成专业级旋转展示视频",
            "target": "淘宝/拼多多/闲鱼卖家 · 30~50元/条",
            "url_hint": "闲鱼搜索：AIGC产品视频",
            "shot_files": ["s1_shot4_brand.mp4", "s1_perfume.mp4",
                          "s1_shot2_closeup.mp4", "s1_shot3_liquid.mp4"],
        },
        "s2_hotpot": {
            "title": "餐饮美食视频", "subtitle": "让顾客隔着屏幕闻到香味",
            "target": "餐厅/奶茶店/外卖商家 · 50~100元/条",
            "url_hint": "闲鱼搜索：AIGC美食视频",
            "shot_files": ["s2_hotpot.mp4", "s2_shot2_meat.mp4",
                          "s2_shot3_steam.mp4", "s2_shot4_plating.mp4"],
        },
    }

    MOODS = {"s1_perfume": "bright", "s2_hotpot": "warm"}

    print("=" * 60)
    print("Multi-Shot v2 — Fixed Timing + 48kHz Audio")
    print("=" * 60)

    for name, info in SCENES.items():
        print(f"\n[{name}] {info['title']}")
        assemble(name, info, MOODS.get(name, "ambient"))

    print(f"\nDone → {OUT}/v3_multishot/")


if __name__ == "__main__":
    main()
