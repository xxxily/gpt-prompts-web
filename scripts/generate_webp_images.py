#!/usr/bin/env python3
"""Generate WebP siblings for local gallery images.

The script is idempotent by default: it converts missing WebP files and refreshes
WebP files only when the source image is newer. Use --force to regenerate all.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_IMAGE_ROOT = ROOT / "repo" / "images"
SOURCE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


@dataclass(frozen=True)
class ConversionTask:
    source: Path
    target: Path


@dataclass(frozen=True)
class ConversionResult:
    source: Path
    target: Path
    ok: bool
    message: str = ""


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def iter_source_images(paths: list[Path]) -> list[Path]:
    images: list[Path] = []
    for input_path in paths:
        path = input_path if input_path.is_absolute() else ROOT / input_path
        if not path.exists():
            raise FileNotFoundError(f"Path does not exist: {rel(path)}")
        if path.is_file():
            if path.suffix.lower() in SOURCE_EXTENSIONS:
                images.append(path)
            continue
        for candidate in path.rglob("*"):
            if candidate.is_file() and candidate.suffix.lower() in SOURCE_EXTENSIONS:
                images.append(candidate)
    return sorted(set(images))


def webp_target_for(source: Path) -> Path:
    return source.with_suffix(".webp")


def needs_conversion(source: Path, target: Path, force: bool) -> bool:
    if force:
        return True
    if not target.exists() or target.stat().st_size == 0:
        return True
    return source.stat().st_mtime > target.stat().st_mtime


def detect_backend() -> str:
    if shutil.which("cwebp"):
        return "cwebp"
    if shutil.which("magick"):
        return "magick"
    try:
        import PIL.Image  # noqa: F401
    except ImportError:
        return ""
    return "pillow"


def cwebp_command(source: Path, target: Path, quality: int, lossless_png: bool) -> list[str]:
    command = [shutil.which("cwebp") or "cwebp", "-quiet", "-m", "6"]
    if lossless_png and source.suffix.lower() == ".png":
        command.append("-lossless")
    else:
        command.extend(["-q", str(quality)])
    command.extend([str(source), "-o", str(target)])
    return command


def magick_command(source: Path, target: Path, quality: int) -> list[str]:
    return [shutil.which("magick") or "magick", str(source), "-quality", str(quality), str(target)]


def convert_with_pillow(source: Path, target: Path, quality: int, lossless_png: bool) -> None:
    from PIL import Image

    with Image.open(source) as image:
        has_alpha = image.mode in {"RGBA", "LA"} or (
            image.mode == "P" and "transparency" in image.info
        )
        if has_alpha:
            image = image.convert("RGBA")
        elif image.mode not in {"RGB", "L"}:
            image = image.convert("RGB")
        save_kwargs = {"format": "WEBP", "method": 6}
        if lossless_png and source.suffix.lower() == ".png":
            save_kwargs["lossless"] = True
        else:
            save_kwargs["quality"] = quality
        image.save(target, **save_kwargs)


def convert_one(task: ConversionTask, backend: str, quality: int, lossless_png: bool) -> ConversionResult:
    task.target.parent.mkdir(parents=True, exist_ok=True)
    tmp_target = task.target.with_name(task.target.stem + ".tmp" + task.target.suffix)
    try:
        if tmp_target.exists():
            tmp_target.unlink()
        if backend == "cwebp":
            command = cwebp_command(task.source, tmp_target, quality, lossless_png)
            completed = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if completed.returncode != 0:
                return ConversionResult(task.source, task.target, False, completed.stderr.strip())
        elif backend == "magick":
            command = magick_command(task.source, tmp_target, quality)
            completed = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if completed.returncode != 0:
                return ConversionResult(task.source, task.target, False, completed.stderr.strip())
        elif backend == "pillow":
            convert_with_pillow(task.source, tmp_target, quality, lossless_png)
        else:
            return ConversionResult(task.source, task.target, False, "No WebP converter available")

        tmp_target.replace(task.target)
        return ConversionResult(task.source, task.target, True)
    except Exception as exc:  # noqa: BLE001
        if tmp_target.exists():
            tmp_target.unlink()
        return ConversionResult(task.source, task.target, False, str(exc))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        default=[DEFAULT_IMAGE_ROOT],
        help="Image files or directories to scan. Defaults to repo/images.",
    )
    parser.add_argument("--quality", type=int, default=82, help="Lossy WebP quality, 1-100. Default: 82.")
    parser.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1), help="Parallel conversions. Default: up to 4.")
    parser.add_argument("--force", action="store_true", help="Regenerate existing WebP files.")
    parser.add_argument("--dry-run", action="store_true", help="List pending conversions without writing files.")
    parser.add_argument("--lossless-png", action="store_true", help="Encode PNG sources as lossless WebP.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not 1 <= args.quality <= 100:
        print("--quality must be between 1 and 100", file=sys.stderr)
        return 2
    if args.jobs < 1:
        print("--jobs must be at least 1", file=sys.stderr)
        return 2

    try:
        sources = iter_source_images(args.paths)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    tasks = [
        ConversionTask(source, webp_target_for(source))
        for source in sources
        if needs_conversion(source, webp_target_for(source), args.force)
    ]
    up_to_date = len(sources) - len(tasks)

    if args.dry_run:
        for task in tasks:
            print(f"would convert {rel(task.source)} -> {rel(task.target)}")
        print(f"Scanned {len(sources)} images: {len(tasks)} pending, {up_to_date} up to date.")
        return 0

    if not tasks:
        print(f"Scanned {len(sources)} images: 0 converted, {up_to_date} up to date.")
        return 0

    backend = detect_backend()
    if not backend:
        print(
            "No WebP converter found. Install libwebp (cwebp), ImageMagick (magick), or Pillow.",
            file=sys.stderr,
        )
        return 2

    converted = 0
    failures: list[ConversionResult] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as executor:
        futures = [
            executor.submit(convert_one, task, backend, args.quality, args.lossless_png)
            for task in tasks
        ]
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            if result.ok:
                converted += 1
            else:
                failures.append(result)

    print(
        f"Scanned {len(sources)} images with {backend}: "
        f"{converted} converted, {up_to_date} up to date, {len(failures)} failed."
    )
    for failure in failures:
        print(f"failed {rel(failure.source)}: {failure.message}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
