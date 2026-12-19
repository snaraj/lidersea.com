#!/usr/bin/env python3
"""Offline portfolio preparation. Requires Python 3.11+, ffmpeg, ffprobe, cwebp."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

PREFIX = "/media/immutable/"
IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".avif"}
VIDEOS = {".mp4", ".webm"}
COPY_FIELDS = ("business", "domain", "language", "primaryPhone", "primaryTel",
               "floridaPhone", "floridaTel", "email", "coverage", "mobile", "filters")


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def encode_json(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def run(args: list[str]) -> str:
    result = subprocess.run(args, check=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    return result.stdout


def source_file(root: Path, reference: str) -> Path:
    if not isinstance(reference, str) or not reference.startswith("/media/"):
        raise ValueError("Media references must be local /media/ paths")
    rel = reference.removeprefix("/media/")
    if any(c in rel for c in ("%", "\\", "?", "#", "\0")):
        raise ValueError("Encoded or ambiguous media reference")
    parts = rel.split("/")
    if not parts or any(p in ("", ".", "..") for p in parts):
        raise ValueError("Media traversal or empty segment")
    path = (root / rel).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Media reference escapes its root or is not a file")
    if path.suffix.lower() not in IMAGES | VIDEOS:
        raise ValueError("Unsupported media type; extend the reviewed format set if needed")
    return path


def outside_git(path: Path) -> None:
    for ancestor in (path, *path.parents):
        if (ancestor / ".git").exists():
            raise ValueError("Media output must be outside every Git checkout")


def safe_name(path: Path, suffix: str) -> str:
    stem = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")[:90]
    return (stem or "media") + suffix


def probe(path: Path) -> dict:
    data = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                           "-show_entries", "stream=width,height:format=duration",
                           "-of", "json", "-protocol_whitelist", "file,pipe", str(path)]))
    stream = data["streams"][0]
    width, height = stream["width"], stream["height"]
    if not isinstance(width, int) or not isinstance(height, int) or min(width, height) < 1:
        raise ValueError("Invalid media dimensions")
    return {"width": width, "height": height}


def verify_webp(path: Path) -> None:
    data = path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError("Expected a WebP file")
    offset = 12
    while offset + 8 <= len(data):
        kind = data[offset:offset + 4]
        length = int.from_bytes(data[offset + 4:offset + 8], "little")
        if kind in (b"EXIF", b"XMP ", b"ICCP"):
            raise ValueError("Unexpected identifying metadata in generated WebP")
        offset += 8 + length + length % 2
    if offset != len(data):
        raise ValueError("Malformed WebP chunk bounds")


def collect_references(catalog: dict) -> list[str]:
    refs = {catalog[key] for key in ("hero", "van", "logo")}
    project_ids = set()
    for project in catalog["projects"]:
        if project["id"] in project_ids:
            raise ValueError("Duplicate project ID")
        project_ids.add(project["id"])
        refs.add(project["cover"])
        if not project["photos"]:
            raise ValueError("A project must retain its source photos")
        refs.update(photo["src"] for photo in project["photos"])
        refs.update(video["src"] for video in project["videos"])
    return sorted(refs)


def validate_tree(root: Path, portfolio: dict, manifest: dict) -> dict:
    assets = {asset["src"]: asset for asset in manifest["assets"]}
    found = set()
    def walk(value):
        if isinstance(value, dict):
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
        elif isinstance(value, str) and value.startswith(PREFIX):
            found.add(value)
    walk(portfolio)
    if found != set(assets):
        raise ValueError("Manifest assets and portfolio references differ")
    total = 0
    for src, asset in assets.items():
        rel = src.removeprefix(PREFIX)
        if not re.fullmatch(r"[0-9a-f]{64}/[a-z0-9][a-z0-9._-]*\.(webp|mp4|webm)", rel):
            raise ValueError("Invalid immutable path")
        path = root / rel
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError("Missing, linked or escaped output")
        if digest(path) != rel.split("/")[0] or digest(path) != asset["sha256"]:
            raise ValueError("Output content digest mismatch")
        if path.stat().st_size != asset["bytes"]:
            raise ValueError("Output size mismatch")
        if probe(path) != {"width": asset["width"], "height": asset["height"]}:
            raise ValueError("Output dimensions mismatch")
        if path.suffix == ".webp":
            verify_webp(path)
        total += asset["bytes"]
    return {"allReferencesResolve": True, "allContentDigestsMatch": True,
            "allDimensionsMatch": True, "photoMetadataRemoved": True,
            "assetCount": len(assets), "assetBytes": total}


def prepare(catalog_path: Path, media_root: Path, output: Path, metadata: Path) -> dict:
    catalog_path, media_root = catalog_path.resolve(), media_root.resolve()
    output, metadata = output.resolve(), metadata.resolve()
    outside_git(output)
    if output.is_relative_to(media_root) or media_root.is_relative_to(output):
        raise ValueError("Output and source media trees must be separate")
    if metadata == catalog_path or metadata.is_relative_to(media_root) or metadata.is_relative_to(output):
        raise ValueError("Frontend metadata must be separate from input and media output")
    for command in ("ffmpeg", "ffprobe", "cwebp"):
        if shutil.which(command) is None:
            raise ValueError(f"Required installed tool missing: {command}")
    catalog_bytes = catalog_path.read_bytes()
    catalog = json.loads(catalog_bytes)
    refs = collect_references(catalog)
    paths = {ref: source_file(media_root, ref) for ref in refs}
    picture_refs = {catalog[key] for key in ("hero", "van", "logo")}
    video_refs = set()
    for project in catalog["projects"]:
        picture_refs.add(project["cover"])
        picture_refs.update(p["src"] for p in project["photos"])
        video_refs.update(v["src"] for v in project["videos"])
    if any(paths[ref].suffix.lower() not in IMAGES for ref in picture_refs):
        raise ValueError("Photo reference is not a supported still image")
    if any(paths[ref].suffix.lower() not in VIDEOS for ref in video_refs):
        raise ValueError("Video reference is not a supported video")
    originals = {ref: {"sha256": digest(path), "bytes": path.stat().st_size}
                 for ref, path in paths.items()}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".portfolio-media-", dir=output.parent) as work:
        stage = Path(work) / "published"
        stage.mkdir(mode=0o700)
        scratch = Path(work) / "scratch"
        scratch.mkdir()
        assets, cached, prepared = {}, {}, {}

        def publish(file: Path, name: str) -> dict:
            identity = digest(file)
            if identity in assets:
                return assets[identity]
            dimensions = probe(file)
            target = stage / identity / name
            target.parent.mkdir(mode=0o700)
            shutil.copyfile(file, target)
            target.chmod(0o600)
            asset = {"src": PREFIX + identity + "/" + name, "sha256": identity,
                     "bytes": target.stat().st_size, **dimensions}
            assets[identity] = asset
            return asset

        def image_variant(path: Path, limit: int) -> dict:
            png, webp = scratch / "frame.png", scratch / "frame.webp"
            run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                 "-protocol_whitelist", "file,pipe", "-i", str(path), "-map", "0:v:0", "-frames:v", "1", "-an",
                 "-map_metadata", "-1", "-map_chapters", "-1", "-vf",
                 f"scale=w='min({limit},iw)':h='min({limit},ih)':force_original_aspect_ratio=decrease:flags=lanczos,setsar=1",
                 "-threads", "1", str(png)])
            run(["cwebp", "-quiet", "-q", "82", "-m", "6", "-metadata", "none",
                 str(png), "-o", str(webp)])
            verify_webp(webp)
            return publish(webp, safe_name(path, f"-{limit}.webp"))

        for index, ref in enumerate(refs, 1):
            path = paths[ref]
            key = originals[ref]["sha256"]
            if key not in cached:
                if path.suffix.lower() in VIDEOS:
                    asset = publish(path, safe_name(path, path.suffix.lower()))
                    cached[key] = {key: asset[key] for key in ("src", "width", "height")}
                else:
                    full, thumb = image_variant(path, 1600), image_variant(path, 720)
                    cached[key] = {"src": full["src"], "thumbnail": thumb["src"],
                                   "width": full["width"], "height": full["height"],
                                   "thumbnailWidth": thumb["width"], "thumbnailHeight": thumb["height"]}
            prepared[ref] = cached[key]
            if index % 10 == 0 or index == len(refs):
                print(f"Prepared {index}/{len(refs)} source references", file=sys.stderr)

        portfolio = {"schemaVersion": 1, **{key: catalog[key] for key in COPY_FIELDS}}
        feature_alts = {"hero": "LIDER SEA crew member beside a white yacht in the boatyard",
                        "van": "LIDER SEA mobile service van at the boatyard",
                        "logo": "LIDER SEA"}
        for key, alt in feature_alts.items():
            portfolio[key] = {**prepared[catalog[key]], "alt": alt, "caption": ""}
        portfolio["projects"] = []
        for project in catalog["projects"]:
            photos = [{**prepared[p["src"]], "alt": p["alt"], "caption": p["caption"]}
                      for p in project["photos"]]
            matching = next((p for p in project["photos"] if p["src"] == project["cover"]), None)
            cover = {**prepared[project["cover"]],
                     "alt": matching["alt"] if matching else project["title"],
                     "caption": matching["caption"] if matching else ""}
            portfolio["projects"].append({key: project[key] for key in ("id", "title", "category", "description")} |
                                         {"cover": cover, "photos": photos,
                                          "videos": [{**prepared[v["src"]], "title": v["title"]}
                                                     for v in project["videos"]]})
        manifest = {"schemaVersion": 1, "catalogSha256": hashlib.sha256(catalog_bytes).hexdigest(),
                    "tools": {"ffmpeg": run(["ffmpeg", "-version"]).splitlines()[0],
                              "cwebp": run(["cwebp", "-version"]).strip()},
                    "recipe": {"photoFormat": "webp", "photoQuality": 82, "photoMethod": 6,
                               "fullMaxEdge": 1600, "thumbnailMaxEdge": 720,
                               "photoMetadata": "removed", "videoPolicy": "byte-identical original"},
                    "sources": [{"reference": ref, **originals[ref], "prepared": prepared[ref]} for ref in refs],
                    "assets": sorted(assets.values(), key=lambda a: a["src"])}
        validation = validate_tree(stage, portfolio, manifest)
        if catalog_path.read_bytes() != catalog_bytes or any(digest(paths[ref]) != originals[ref]["sha256"] for ref in refs):
            raise ValueError("Source changed during preparation")
        validation.update({"sourceBytesUnchanged": True, "sourceReferenceCount": len(refs),
                           "sourceBytes": sum(v["bytes"] for v in originals.values()),
                           "imageBytes": sum(a["bytes"] for a in assets.values() if a["src"].endswith(".webp")),
                           "videoBytes": sum(a["bytes"] for a in assets.values() if not a["src"].endswith(".webp")),
                           "photoReferenceCount": sum(len(p["photos"]) for p in portfolio["projects"]),
                           "videoReferenceCount": sum(len(p["videos"]) for p in portfolio["projects"]),
                           "projectCount": len(portfolio["projects"])})
        for filename, data in (("portfolio.json", portfolio), ("manifest.json", manifest), ("validation.json", validation)):
            (stage / filename).write_bytes(encode_json(data))
            (stage / filename).chmod(0o600)
        if output.exists() and any(output.iterdir()):
            if any(p.is_symlink() for p in output.rglob("*")):
                raise ValueError("Existing media output contains a symlink")
            previous = {p.relative_to(output): p for p in output.rglob("*") if p.is_file()}
            current = {p.relative_to(stage): p for p in stage.rglob("*") if p.is_file()}
            if previous.keys() != current.keys() or any(p.is_symlink() or digest(p) != digest(current[rel]) for rel, p in previous.items()):
                raise ValueError("Output differs from this build; choose a new empty output directory (immutable assets are never overwritten)")
        else:
            if output.exists():
                output.rmdir()
            stage.rename(output)
        metadata.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=metadata.parent, prefix=".portfolio-", delete=False) as temp:
            temp.write(encode_json(portfolio))
            temp_name = Path(temp.name)
        temp_name.chmod(0o644)
        temp_name.replace(metadata)
        return validation


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--media", type=Path, required=True, help="Source directory corresponding to /media/")
    parser.add_argument("--output", type=Path, required=True, help="Private output outside Git; suitable for MEDIA_ROOT")
    parser.add_argument("--metadata", type=Path, required=True, help="Generated frontend portfolio.json")
    args = parser.parse_args()
    try:
        report = prepare(args.catalog, args.media, args.output, args.metadata)
        print(json.dumps(report, indent=2))
        return 0
    except (ValueError, OSError, KeyError, IndexError, subprocess.CalledProcessError) as error:
        print(f"Media preparation failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
