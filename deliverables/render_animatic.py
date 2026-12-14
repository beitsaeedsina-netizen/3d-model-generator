#!/usr/bin/env python3
"""Render the FALIZ GROUP illustrative 45-second concept animatic.

Requires Pillow, NumPy and an FFmpeg build with libx264. The generated
stills are illustrative AI concepts, not verified product or project footage.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    from imageio_ffmpeg import get_ffmpeg_exe
except ImportError:
    get_ffmpeg_exe = None

ROOT = Path(__file__).resolve().parent
ASSET_DIR = ROOT / "assets"
AUDIO_DIR = ROOT / "audio"
OUTPUT = ROOT / "faliz-group-45s-concept-animatic.mp4"
WIDTH, HEIGHT, FPS = 1920, 1080, 24

SCENES = [
    {
        "file": "shot-01-khuzestan-oilfield.jpg",
        "duration": 5,
        "title": "ENGINEERING & INDUSTRIAL SOLUTIONS",
        "subtitle": "A CLEAR PURPOSE. A FIELD-READY MINDSET.",
        "pan": (0.22, 0.50),
    },
    {
        "file": "shot-02-coiled-tubing.jpg",
        "duration": 7,
        "title": "COILED TUBING",
        "subtitle": "WELL INTERVENTION EQUIPMENT",
        "pan": (0.65, 0.46),
    },
    {
        "file": "shot-03-cementing-acidizing.jpg",
        "duration": 7,
        "title": "CEMENTING & ACIDIZING",
        "subtitle": "SERVICE EQUIPMENT",
        "pan": (0.55, 0.50),
    },
    {
        "file": "shot-04-wireline.jpg",
        "duration": 6,
        "title": "WIRELINE EQUIPMENT",
        "subtitle": "TRUCK-MOUNTED SYSTEMS",
        "pan": (0.30, 0.50),
    },
    {
        "file": "shot-05-pressure-control-tools.jpg",
        "duration": 6,
        "title": "PRESSURE CONTROL",
        "subtitle": "DOWNHOLE TOOLS & COMPONENTS",
        "pan": (0.58, 0.47),
    },
    {
        "file": "shot-06-engineering-manufacturing.jpg",
        "duration": 7,
        "title": "ENGINEERING & MANUFACTURING",
        "subtitle": "ENGINEERING IN ACTION",
        "pan": (0.46, 0.48),
    },
    {
        "file": "shot-07-closing.jpg",
        "duration": 7,
        "title": "FALIZ GROUP",
        "subtitle": "ENGINEERING  ·  MANUFACTURING  ·  OILFIELD SOLUTIONS",
        "pan": (0.20, 0.50),
        "closing": True,
    },
]


def ffmpeg_binary() -> str:
    if get_ffmpeg_exe is not None:
        return get_ffmpeg_exe()
    binary = shutil.which("ffmpeg")
    if not binary:
        raise RuntimeError("FFmpeg was not found. Install FFmpeg with libx264 support.")
    return binary


def font_path(bold: bool = False) -> str:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    raise RuntimeError("A TrueType font is required to render the overlays.")


def make_overlay(scene: dict, index: int, output: Path) -> None:
    """Create a fixed-screen lower third and transparent provenance label."""
    # A restrained lower gradient keeps the title readable without obscuring the image.
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    pixels = np.zeros((HEIGHT, WIDTH, 4), dtype=np.uint8)
    for y in range(670, HEIGHT):
        progress = (y - 670) / (HEIGHT - 670)
        alpha = int(18 + 150 * (progress ** 1.65))
        pixels[y, :, 0] = 3
        pixels[y, :, 1] = 9
        pixels[y, :, 2] = 13
        pixels[y, :, 3] = alpha
    overlay = Image.alpha_composite(overlay, Image.fromarray(pixels, "RGBA"))
    draw = ImageDraw.Draw(overlay)

    font_brand = ImageFont.truetype(font_path(True), 22)
    font_small = ImageFont.truetype(font_path(False), 18)
    font_sub = ImageFont.truetype(font_path(False), 25)
    title_size = 59 if len(scene["title"]) < 27 else 50
    if scene.get("closing"):
        title_size = 76
    font_title = ImageFont.truetype(font_path(True), title_size)

    white = (246, 247, 245, 255)
    muted = (207, 215, 218, 245)
    amber = (212, 162, 93, 255)

    # Text-only temporary lockup; this deliberately does not recreate a logo.
    draw.text((126, 82), "FALIZ GROUP", font=font_brand, fill=white)
    draw.line((126, 122, 360, 122), fill=(212, 162, 93, 220), width=3)
    scene_label = f"{index:02d} / 07"
    draw.text((WIDTH - 230, 86), scene_label, font=font_small, fill=(228, 232, 231, 220))

    if scene.get("closing"):
        title_y = 735
        subtitle_y = 840
    else:
        title_y = 760
        subtitle_y = 855

    draw.rounded_rectangle((126, title_y - 14, 140, title_y + 48), radius=6, fill=amber)
    draw.text((164, title_y - 23), scene["title"], font=font_title, fill=white, stroke_width=0)
    draw.text((166, subtitle_y), scene["subtitle"], font=font_sub, fill=muted)

    if scene.get("closing"):
        draw.text((166, 904), "www.falizgroup.com", font=font_small, fill=(238, 240, 238, 245))

    disclaimer = "ILLUSTRATIVE AI VISUALS  ·  NOT ACTUAL FALIZ EQUIPMENT OR PROJECT FOOTAGE"
    draw.text((126, 1010), disclaimer, font=font_small, fill=(220, 225, 226, 220))
    if scene.get("closing"):
        note = "CONCEPT ANIMATIC  ·  REPLACE WITH APPROVED PRODUCT FOOTAGE AND OFFICIAL LOGO BEFORE PUBLICATION"
        note_font = ImageFont.truetype(font_path(False), 15)
        draw.text((126, 1044), note, font=note_font, fill=(190, 199, 202, 215))

    overlay.save(output)


def write_original_music(path: Path, duration: int = 45, sample_rate: int = 48000) -> None:
    """Synthesize a restrained, original ambient underscore; no library music."""
    count = duration * sample_rate
    t = np.arange(count, dtype=np.float64) / sample_rate
    chords = [
        (0.0, 9.2, (73.42, 110.00, 146.83, 174.61, 220.00)),   # D minor
        (8.3, 18.2, (58.27, 87.31, 116.54, 146.83, 174.61)),   # B-flat
        (17.3, 27.2, (87.31, 130.81, 174.61, 220.00, 261.63)), # F
        (26.3, 36.2, (65.41, 98.00, 130.81, 164.81, 196.00)),  # C
        (35.3, 45.0, (73.42, 110.00, 146.83, 174.61, 220.00)),# D minor resolve
    ]
    mix = np.zeros(count, dtype=np.float64)
    note_levels = (0.32, 0.19, 0.12, 0.075, 0.045)

    for start, end, notes in chords:
        section = (t >= start) & (t < end)
        local_t = t[section]
        env = np.ones(local_t.shape, dtype=np.float64)
        fade = 1.0
        if start > 0:
            ramp = np.clip((local_t - start) / fade, 0.0, 1.0)
            env *= 0.5 - 0.5 * np.cos(np.pi * ramp)
        if end < duration:
            ramp = np.clip((end - local_t) / fade, 0.0, 1.0)
            env *= 0.5 - 0.5 * np.cos(np.pi * ramp)
        chord = np.zeros(local_t.shape, dtype=np.float64)
        for note_index, frequency in enumerate(notes):
            phase = 0.21 * note_index
            chord += note_levels[note_index] * np.sin(2 * np.pi * frequency * local_t + phase)
        mix[section] += chord * env

    # Very soft low-frequency field rumble and a slow breathing pulse.
    lfo = 0.72 + 0.28 * np.sin(2 * np.pi * t / 12.0)
    mix += 0.045 * np.sin(2 * np.pi * 49.0 * t) * lfo
    mix += 0.022 * np.sin(2 * np.pi * 61.7 * t + 0.7) * lfo

    # A gentle, rounded low pulse every four seconds; deliberately not action-movie percussion.
    for pulse_time in (4, 8, 12, 16, 20, 24, 28, 32, 36, 40):
        pulse = np.exp(-0.5 * ((t - pulse_time) / 0.42) ** 2)
        mix += 0.035 * np.sin(2 * np.pi * 42.0 * (t - pulse_time)) * pulse

    fade_in = np.clip(t / 1.5, 0.0, 1.0)
    fade_out = np.clip((duration - t) / 2.8, 0.0, 1.0)
    mix *= np.minimum(fade_in, fade_out)
    peak = max(1e-9, float(np.max(np.abs(mix))))
    mix = mix * (0.26 / peak)

    # Subtle stereo spread, preserving mono compatibility.
    left = mix
    right = 0.94 * mix + 0.06 * np.roll(mix, 240)
    stereo = np.stack((left, right), axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())


def run(command: list[str]) -> None:
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed ({result.returncode}):\n{' '.join(command)}\n{result.stderr[-5000:]}")


def render() -> None:
    ffmpeg = ffmpeg_binary()
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    voice = AUDIO_DIR / "faliz-voiceover-en.mp3"
    if not voice.exists():
        raise FileNotFoundError(f"Missing generated voice-over: {voice}")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="faliz-animatic-") as temp_dir:
        temp = Path(temp_dir)
        segments: list[Path] = []
        for index, scene in enumerate(SCENES, start=1):
            still = ASSET_DIR / scene["file"]
            if not still.exists():
                raise FileNotFoundError(f"Missing generated still: {still}")
            overlay = temp / f"overlay-{index:02d}.png"
            segment = temp / f"segment-{index:02d}.mp4"
            make_overlay(scene, index, overlay)
            frames = scene["duration"] * FPS
            pan_x, pan_y = scene["pan"]
            filters = (
                "[0:v]scale=2048:1152:force_original_aspect_ratio=increase,"
                "crop=2048:1152,"
                f"zoompan=z='min(1+0.00052*on,1.062)':x='(iw-iw/zoom)*{pan_x}':"
                f"y='(ih-ih/zoom)*{pan_y}':d=1:s={WIDTH}x{HEIGHT}:fps={FPS},"
                "eq=contrast=1.04:saturation=0.94:brightness=-0.01[base];"
                "[base][1:v]overlay=0:0:format=auto,format=yuv420p[v]"
            )
            if index == 1:
                filters = filters.replace("format=yuv420p[v]", "fade=t=in:st=0:d=0.55,format=yuv420p[v]")
            if index == len(SCENES):
                filters = filters.replace("format=yuv420p[v]", "fade=t=out:st=5.4:d=1.6,format=yuv420p[v]")
            command = [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-loop", "1", "-framerate", str(FPS), "-i", str(still),
                "-loop", "1", "-framerate", str(FPS), "-i", str(overlay),
                "-filter_complex", filters,
                "-map", "[v]", "-frames:v", str(frames), "-an",
                "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                "-r", str(FPS), "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(segment),
            ]
            run(command)
            segments.append(segment)

        concat_list = temp / "concat.txt"
        concat_list.write_text("".join(f"file '{path.as_posix()}'\n" for path in segments), encoding="utf-8")
        silent_video = temp / "video-silent.mp4"
        run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-c", "copy", "-movflags", "+faststart", str(silent_video),
        ])

        music = temp / "original-ambient-score.wav"
        write_original_music(music)
        run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(silent_video), "-i", str(voice), "-i", str(music),
            "-filter_complex",
            "[1:a]aresample=48000,atempo=1.05,volume=1.0[vo];"
            "[2:a]aresample=48000,volume=0.18,afade=t=in:st=0:d=1.2,"
            "afade=t=out:st=42:d=3[music];"
            "[vo][music]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.95[a]",
            "-map", "0:v:0", "-map", "[a]", "-t", "45",
            "-vf", "scale=1920:1080:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "21",
            "-profile:v", "main", "-level:v", "4.0", "-pix_fmt", "yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(OUTPUT),
        ])

    print(f"Rendered {OUTPUT}")
    print(f"Duration target: 45.000 seconds at {FPS} fps, {WIDTH}x{HEIGHT}")


if __name__ == "__main__":
    render()
