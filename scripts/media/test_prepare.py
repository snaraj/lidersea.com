"""Focused offline publishing invariants, using generated sentinel fixtures."""
from contextlib import contextmanager
import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
import zlib

import prepare


def png_bytes():
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", 40, 20, 8, 2, 0, 0, 0)) +
            chunk(b"tEXt", b"Comment\0sentinel-source-metadata") +
            chunk(b"IDAT", zlib.compress((b"\0" + b"\x20\x40\x80" * 40) * 20)) +
            chunk(b"IEND", b""))


def write_fixture(root):
    media = root / "input"
    media.mkdir()
    (media / "sentinel.png").write_bytes(png_bytes())
    reference = "/media/sentinel.png"
    catalog = {key: "sentinel" for key in prepare.COPY_FIELDS}
    catalog.update({"filters": ["sentinel"], "hero": reference, "van": reference,
                    "logo": reference, "projects": [{
                        "id": "sentinel", "title": "sentinel", "category": "sentinel",
                        "description": "sentinel", "cover": reference,
                        "photos": [{"src": reference, "alt": "sentinel", "caption": ""}],
                        "videos": []}]})
    source = root / "input.json"
    source.write_text(json.dumps(catalog))
    return source, media


@contextmanager
def codec_processes(on_convert=None):
    """Fake only subprocess boundaries; publishing, hashing and checks stay real."""
    original_run, original_which = prepare.run, prepare.shutil.which
    calls = []
    # Structural sentinel container for the fake probe. The existing real-codec
    # test separately proves decoding; these tests exercise publishing failures.
    payload = b"sentinel"
    chunk = b"VP8 " + struct.pack("<I", len(payload)) + payload
    webp = b"RIFF" + struct.pack("<I", 4 + len(chunk)) + b"WEBP" + chunk

    def run(args):
        calls.append(args)
        if "-version" in args:
            return args[0] + " sentinel\n"
        if args[0] == "ffprobe":
            return json.dumps({"streams": [{"width": 40, "height": 20}]})
        if args[0] == "ffmpeg":
            Path(args[-1]).write_bytes(png_bytes())
            if on_convert is not None:
                on_convert()
            return ""
        if args[0] == "cwebp":
            Path(args[args.index("-o") + 1]).write_bytes(webp)
            return ""
        raise AssertionError("Unexpected codec command: " + args[0])

    prepare.run = run
    prepare.shutil.which = lambda command: "/sentinel/" + command
    try:
        yield calls
    finally:
        prepare.run, prepare.shutil.which = original_run, original_which


class MediaPreparationTests(unittest.TestCase):
    def test_refuses_traversal_remote_and_unsupported_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "sentinel.svg").write_text("sentinel")
            for ref in ("https://example.invalid/x.png", "/media/../x.png",
                        "/media/%2e%2e/x.png", "/media//x.png", "/media/sentinel.svg"):
                with self.subTest(ref=ref), self.assertRaises(ValueError):
                    prepare.source_file(root, ref)

    def test_refuses_git_output_even_for_nested_destination(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".git").write_text("sentinel-worktree-pointer")
            with self.assertRaisesRegex(ValueError, "outside every Git"):
                prepare.outside_git(root / "nested" / "media")

    def test_prepare_refuses_git_output_before_checking_tools(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, media = write_fixture(root)
            checkout = root / "checkout"
            checkout.mkdir()
            (checkout / ".git").write_text("sentinel-worktree-pointer")
            output = checkout / "nested" / "published"
            metadata = root / "portfolio.json"
            previous_metadata = b"sentinel-previous-metadata"
            metadata.write_bytes(previous_metadata)
            original_which = prepare.shutil.which

            def forbidden_tool_lookup(command):
                self.fail("Tool lookup preceded rejection of in-Git media output: " + command)

            prepare.shutil.which = forbidden_tool_lookup
            try:
                with self.assertRaisesRegex(ValueError, "outside every Git"):
                    prepare.prepare(source, media, output, metadata)
            finally:
                prepare.shutil.which = original_which
            self.assertFalse(output.parent.exists())
            self.assertEqual(metadata.read_bytes(), previous_metadata)

    def test_prepare_refuses_source_changes_before_publication(self):
        for changed in ("catalog", "photo"):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                source, media = write_fixture(root)
                output, metadata = root / "published", root / "portfolio.json"
                previous_metadata = b"sentinel-previous-metadata"
                metadata.write_bytes(previous_metadata)
                target = source if changed == "catalog" else media / "sentinel.png"
                original_source = target.read_bytes()

                def change_source():
                    target.write_bytes(original_source + b"\n")

                with codec_processes(change_source) as calls:
                    with self.assertRaisesRegex(ValueError, "Source changed"):
                        prepare.prepare(source, media, output, metadata)
                self.assertTrue(any(args[0] == "ffmpeg" and "-i" in args for args in calls))
                self.assertNotEqual(target.read_bytes(), original_source)
                self.assertFalse(output.exists())
                self.assertEqual(metadata.read_bytes(), previous_metadata)
                self.assertFalse(list(root.glob(".portfolio-media-*")))

    def test_prepare_refuses_tampered_existing_output_without_replacing_it(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, media = write_fixture(root)
            output, metadata = root / "published", root / "portfolio.json"
            with codec_processes():
                prepare.prepare(source, media, output, metadata)
                portfolio = json.loads(metadata.read_text())
                image = output / portfolio["hero"]["src"].removeprefix(prepare.PREFIX)
                image.write_bytes(image.read_bytes() + b"sentinel-external-tamper")
                previous_metadata = metadata.read_bytes()
                metadata_identity = (metadata.stat().st_ino, metadata.stat().st_mtime_ns)
                previous_output = {p.relative_to(output): p.read_bytes()
                                   for p in output.rglob("*") if p.is_file()}
                with self.assertRaisesRegex(ValueError, "Output differs from this build"):
                    prepare.prepare(source, media, output, metadata)
            self.assertEqual({p.relative_to(output): p.read_bytes()
                              for p in output.rglob("*") if p.is_file()}, previous_output)
            self.assertEqual(metadata.read_bytes(), previous_metadata)
            # Atomic replacement with identical bytes is still a publication.
            self.assertEqual((metadata.stat().st_ino, metadata.stat().st_mtime_ns), metadata_identity)
            self.assertFalse(list(root.glob(".portfolio-media-*")))

    def test_deduplicates_preserves_inputs_reproduces_and_detects_tampering(self):
        missing = [tool for tool in ("ffmpeg", "ffprobe", "cwebp") if not shutil.which(tool)]
        self.assertEqual(missing, [], "offline media verification requires its tools; never skip the integrity gate")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            media = root / "input"
            media.mkdir()
            image = png_bytes()
            for name in ("sentinel.png", "duplicate.png", "unused.png"):
                (media / name).write_bytes(image)
            first, second = "/media/sentinel.png", "/media/duplicate.png"
            catalog = {key: "sentinel" for key in prepare.COPY_FIELDS}
            catalog.update({"filters": ["sentinel"], "hero": first, "van": first, "logo": first,
                            "projects": [{"id": "sentinel", "title": "sentinel", "category": "sentinel",
                                          "description": "sentinel", "cover": first,
                                          "photos": [{"src": first, "alt": "sentinel", "caption": ""},
                                                     {"src": second, "alt": "sentinel", "caption": ""}],
                                          "videos": []}]})
            video = media / "sentinel.mp4"
            prepare.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                         "-f", "lavfi", "-i", "color=c=blue:s=32x24:r=10", "-t", "0.2",
                         "-c:v", "mpeg4", "-metadata", "comment=sentinel-video-metadata", str(video)])
            video_digest = prepare.digest(video)
            catalog["projects"][0]["videos"] = [{"src": "/media/sentinel.mp4", "title": "sentinel"}]
            source = root / "input.json"
            source.write_text(json.dumps(catalog))
            output, metadata = root / "published", root / "portfolio.json"
            report = prepare.prepare(source, media, output, metadata)
            self.assertEqual(report["assetCount"], 2)
            self.assertEqual(report["sourceReferenceCount"], 3)
            self.assertEqual(report["sourceBytesUnchanged"], True)
            self.assertEqual((media / "sentinel.png").read_bytes(), image)
            portfolio = json.loads(metadata.read_text())
            photo = portfolio["projects"][0]["photos"][0]
            self.assertEqual((photo["width"], photo["height"]), (40, 20))
            self.assertEqual(photo["src"], photo["thumbnail"])
            video_src = portfolio["projects"][0]["videos"][0]["src"]
            published_video = output / video_src.removeprefix(prepare.PREFIX)
            self.assertEqual(prepare.digest(published_video), video_digest)
            self.assertEqual(published_video.read_bytes(), video.read_bytes())
            self.assertEqual(published_video.stat().st_mode & 0o777, 0o600)
            self.assertEqual(output.stat().st_mode & 0o777, 0o700)
            first_metadata = metadata.read_bytes()
            self.assertEqual(prepare.prepare(source, media, output, metadata), report)
            self.assertEqual(metadata.read_bytes(), first_metadata)
            manifest = json.loads((output / "manifest.json").read_text())
            published = output / photo["src"].removeprefix(prepare.PREFIX)
            self.assertNotIn(b"sentinel-source-metadata", published.read_bytes())
            published.write_bytes(published.read_bytes() + b"tamper")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                prepare.validate_tree(output, portfolio, manifest)


if __name__ == "__main__":
    unittest.main()
