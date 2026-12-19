# Offline portfolio media

`prepare.py` turns a reviewed local catalog into immutable media and text-only
frontend metadata. It uses Python 3.11+ standard-library code and already-installed
`ffmpeg`, `ffprobe`, and `cwebp`; it installs nothing and makes no network requests.

Run from the repository root, replacing the four paths with local locations:

```sh
python3 -B scripts/media/prepare.py \
  --catalog /path/to/reviewed/catalog.json \
  --media /path/to/reviewed/media \
  --output /path/outside/git/published-media \
  --metadata frontend/src/portfolio.json
```

The media output must be separate from its source and outside every Git checkout.
Keep it outside the container build context too. Only the generated
`frontend/src/portfolio.json` belongs in the frontend bundle. Original media is
read-only input; every referenced source is hashed before and after preparation.
Unreferenced source files are never copied.

## Output and serving

The output directory contains:

- `<sha256>/<safe-name>`: prepared media, matching `internal/media`'s on-disk layout.
- `portfolio.json`: a copy of the generated frontend metadata.
- `manifest.json`: source digests, source-relative references, output digests,
  byte counts, dimensions, tool versions, and encoding settings.
- `validation.json`: verified references, digest/dimension checks, source integrity,
  counts and byte totals.

The URL is `/media/immutable/<sha256>/<safe-name>`. This output directory is suitable
for the operator's `MEDIA_ROOT`; the script does not enable serving, configure
storage, upload files, change a deployment or package media into the application.
Generated directories are mode 0700 and files 0600. A deployment operator must
provide the serving process with read access through the approved storage setup.

Photos retain their aspect ratio and use FFmpeg's normal orientation handling.
They receive WebP variants with maximum edges of 1600 and 720 pixels, without
upscaling or cropping. Encoding uses quality 82, method 6. EXIF, XMP and ICC metadata
chunks are absent from the generated WebP files. Videos are byte-identical copies
of the originals; their embedded metadata is retained. Only catalog-referenced
supported still images and MP4/WebM videos are accepted; an unsupported reference
fails the build rather than silently disappearing from a gallery.

Byte-identical source files share conversion work. Byte-identical output variants
share one immutable path even when the source names or requested dimensions differ.
All generated JSON is deterministic and contains no machine paths or timestamps.
A repeat run with the same inputs and toolchain verifies an existing identical
output without rewriting media. Different inputs, toolchain output, existing
symlinks or tampering cause a refusal: use a new empty output directory for a new
publication. Existing immutable media is never overwritten or deleted. Different
toolchain builds may produce different WebP bytes and therefore different URLs.

## Frontend schema

`schemaVersion` is `1`. Business/contact fields and `filters` preserve the reviewed
catalog. `hero`, `van`, `logo`, each project `cover`, and every `photos` item contain:

```text
src                 full image URL
thumbnail           thumbnail URL
width, height       full image dimensions
thumbnailWidth,
thumbnailHeight     thumbnail dimensions
alt, caption        reviewed text (feature alts supplied by the recipe)
```

Each project retains `id`, `title`, `category`, `description`, `photos`, and `videos`.
Videos contain `src`, `title`, `width`, and `height`. Use `cover.thumbnail` for work
cards, `photo.src` for gallery images, and explicit dimensions to reserve layout
space. Load video on demand. Gallery entries are collections and standalone source
records; their count is not a verified total of completed jobs.

Run focused checks:

```sh
python3 -I -B -m unittest discover -s scripts/media -p 'test_*.py'
```

These checks generate sentinel fixtures at runtime. They test local-reference
validation, the outside-Git requirement, source preservation, deduplication,
metadata removal, no upscaling, byte-identical video copies, private permissions,
repeatability, and digest-tamper refusal. The
converter additionally validates every actual output's content digest, dimensions,
metadata chunks, and catalog reference before publishing frontend metadata.
