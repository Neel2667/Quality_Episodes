#!/usr/bin/env python3
"""Build the self-contained Ep01 delivery ZIP without runtime caches or symlinks."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import zipfile

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[2]
EP = ROOT / "lessplained/episodes/ep01"
STAGE = Path("/tmp/lessplained_ep01_package")
TOP = STAGE / "lessplained_ep01"
ZIP_PATH = EP / "final_package.zip"
FF = imageio_ffmpeg.get_ffmpeg_exe()


def copy(src: Path, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def copy_tree(src: Path, dest: Path, exclude=()):
    for p in src.rglob("*"):
        rel = p.relative_to(src)
        if any(part in exclude for part in rel.parts):
            continue
        if p.is_dir():
            continue
        if p.is_symlink():
            raise RuntimeError(f"Refusing to package symlink: {p}")
        copy(p, dest / rel)


def flac(src: Path, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([FF, "-y", "-i", str(src), "-c:a", "flac", "-ar", "48000", "-ac", "2", str(dest)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"FLAC conversion failed for {src}: {r.stderr[-2000:]}")


def sha(path: Path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if STAGE.exists():
        shutil.rmtree(STAGE)
    TOP.mkdir(parents=True)
    # Renderer and documentation.
    for name in ["cloud_render.py", "render.mjs", "package.json", "package-lock.json"]:
        copy(EP / "render_project" / name, TOP / name)
    copy(EP / "render_project/README.md", TOP / "README.md")
    for name in ["AUDIT.md", "RUN_CHECKPOINT.md", "POLISH_PROMPT.md", "upload-pack.md",
                 "research_ledger.md", "topic_selection.md", "packaging_lock.md"]:
        copy(EP / name, TOP / name)
    copy(EP / "narration/blueprint.md", TOP / "blueprint.md")
    # Project-relative scene, brand, thumbnail and narration assets.
    copy_tree(EP / "visuals", TOP / "visuals", exclude=("encoded_frames",))
    copy_tree(EP / "thumbs", TOP / "thumbs")
    copy_tree(ROOT / "lessplained/brand", TOP / "brand")
    copy_tree(EP / "narration", TOP / "narration")
    # Previews and smoke outputs are delivery artifacts, not full 1080p masters.
    copy_tree(EP / "previews", TOP / "previews")
    copy_tree(EP / "render_project/smoke_out", TOP / "smoke")
    # SRTs and selected final stems/masters as lossless FLAC.
    for p in sorted((EP / "audio").glob("*.srt")):
        copy(p, TOP / "audio" / p.name)
    audio_map = {
        "long": [
            (EP / "audio/master/long_master_48k.wav", "master/long_master_48k.flac"),
            (EP / "audio/voice/long_voice_final_48k.wav", "voice/long_voice_final_48k.flac"),
            (EP / "audio/music/long_music_final_48k.wav", "music/long_music_final_48k.flac"),
            (EP / "audio/sfx/long_sfx_final_48k.wav", "sfx/long_sfx_final_48k.flac"),
        ],
    }
    for key in ("short_1", "short_2", "short_3"):
        audio_map[key] = [
            (EP / f"audio/master/{key}_master_48k.wav", f"master/{key}_master_48k.flac"),
            (EP / f"audio/voice/{key}_voice_norm_48k.wav", f"voice/{key}_voice_norm_48k.flac"),
            (EP / f"audio/music/{key}_music_48k.wav", f"music/{key}_music_48k.flac"),
            (EP / f"audio/sfx/{key}_sfx_48k.wav", f"sfx/{key}_sfx_48k.flac"),
        ]
    for entries in audio_map.values():
        for src, rel in entries:
            flac(src, TOP / "audio" / rel)
    # License/provenance notes for the audio library.
    for p in (ROOT / "lessplained/assets/audio_library").glob("LICENSE-*"):
        copy(p, TOP / "licenses" / p.name)
    # QC reports and loop reference frames; exclude scratch decoded frames.
    # Package/extracted-smoke reports are written after this archive is built;
    # copying their previous versions would make the ZIP self-inconsistent.
    post_package_reports = {"package_qc.json", "extracted_zip_smoke.json", "media_qc_pre_smoke.json"}
    for p in sorted((EP / "qc").glob("*.json")):
        if p.name not in post_package_reports:
            copy(p, TOP / "qc" / p.name)
    for p in sorted((EP / "qc").glob("preview_*.log")):
        copy(p, TOP / "qc" / p.name)
    for p in sorted((EP / "qc/loop_frames").glob("*/*.jpg")):
        copy(p, TOP / "qc/loop_frames" / p.parent.name / p.name)
    # A manifest of actual staged files (the ZIP hash is added alongside it).
    files = sorted(p for p in TOP.rglob("*") if p.is_file())
    manifest = {
        "status": "PARTIAL — NOT READY TO PUBLISH",
        "top_folder": TOP.name,
        "file_count": len(files),
        "files": [{"path": str(p.relative_to(TOP)), "bytes": p.stat().st_size, "sha256": sha(p)} for p in files],
        "notes": "Package integrity only; see AUDIT.md for publication blockers.",
    }
    (TOP / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(TOP.rglob("*")):
            if p.is_file():
                z.write(p, arcname=str(Path(TOP.name) / p.relative_to(TOP)))
    with zipfile.ZipFile(ZIP_PATH) as z:
        names = z.namelist()
        required = [
            f"{TOP.name}/cloud_render.py", f"{TOP.name}/render.mjs", f"{TOP.name}/package.json",
            f"{TOP.name}/visuals/visual_shots.json", f"{TOP.name}/brand/logo.png",
            f"{TOP.name}/audio/master/long_master_48k.flac", f"{TOP.name}/audio/master/short_1_master_48k.flac",
            f"{TOP.name}/audio/long.srt", f"{TOP.name}/audio/short_1.srt",
            f"{TOP.name}/thumbs/long_thumb_1_1280x720.jpg", f"{TOP.name}/thumbs/short_1_cover_1080x1920.jpg",
            f"{TOP.name}/previews/long_preview_960x540.mp4", f"{TOP.name}/previews/short_1_preview_540x960.mp4",
            f"{TOP.name}/upload-pack.md", f"{TOP.name}/research_ledger.md", f"{TOP.name}/blueprint.md",
        ]
        missing = [n for n in required if n not in names]
        forbidden = [n for n in names if "node_modules" in n or "__pycache__" in n or n.endswith(".pyc")]
        bad = z.testzip()
    package_report = {
        "status": "PASS" if not missing and not forbidden and bad is None else "FAIL",
        "zip": str(ZIP_PATH), "zip_bytes": ZIP_PATH.stat().st_size, "zip_sha256": sha(ZIP_PATH),
        "file_count": len(names), "missing_required": missing, "forbidden_entries": forbidden,
        "zip_crc_error": bad,
        "note": "ZIP integrity/pass does not imply publication readiness; see AUDIT.md.",
    }
    (EP / "qc/package_qc.json").write_text(json.dumps(package_report, indent=2))
    (EP / "package_manifest.json").write_text(json.dumps({**package_report, "staged_manifest": "MANIFEST.json inside ZIP"}, indent=2))
    print(json.dumps(package_report, indent=2))
    if package_report["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
