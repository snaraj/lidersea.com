#!/usr/bin/env bash
# Install the exact pinned CI tools with SHA-256-verified downloads, outside
# the checkout so tree scanners never scan the scanners.
set -euo pipefail

# Existing callers install the baseline tools; the application job explicitly
# requests media-only tools. Unknown selectors never fall through to a subset.
case "${1:-base}" in
  base|media) tool_set="${1:-base}" ;;
  *) printf 'usage: %s [base|media]\n' "$0" >&2; exit 2 ;;
esac
if [ "$#" -gt 1 ]; then
  printf 'only one tool-set selector is accepted\n' >&2
  exit 2
fi

GITLEAKS_VERSION=v8.30.1
GITLEAKS_SHA256=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
HELM_VERSION=v3.19.2
HELM_SHA256=2114c9dea2844dce6d0ee2d792a9aae846be8cf53d5b19dc2988b5a0e8fec26e
TRIVY_VERSION=v0.73.0
TRIVY_SHA256=2edd39da482bb4e9831962487b68f68e3928ec3137794757f54d00383d79547b

# Durable upstream release archives: FFmpeg publishes source, and the linked
# third-party daily binary builds expire. Build only the CI fixture toolchain.
# zlib is the sole enabled external FFmpeg dependency and is linked statically.
FFMPEG_VERSION=9.1
FFMPEG_SHA256=1a4d394ae63d190a526cd052eb4415c156b5c5e2df37efab41a7de0b8fde2433
ZLIB_VERSION=1.4
ZLIB_SHA256=02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584
WEBP_VERSION=1.6.0
WEBP_SHARPYUV_VERSION=0.4.2
WEBP_SHA256=1c5ffab71efecefa0e3c23516c3a3a1dccb45cc310ae1095c6f14ae268e38067

: "${RUNNER_TEMP:?GitHub Actions must provide RUNNER_TEMP}"
install_root="$(mktemp -d "${RUNNER_TEMP%/}/site-ci-tools.XXXXXX")"
download_root="$(mktemp -d "${RUNNER_TEMP%/}/site-ci-downloads.XXXXXX")"
trap 'rm -rf -- "${download_root}"' EXIT

fetch_verify() {
  local url="$1" sha="$2" out="$3"
  curl --proto '=https' --tlsv1.2 -sSfL "${url}" -o "${out}"
  if ! printf '%s  %s\n' "${sha}" "${out}" | sha256sum -c - >/dev/null; then
    local actual bytes
    actual="$(sha256sum "${out}" | awk '{print $1}')"
    bytes="$(wc -c < "${out}")"
    printf 'archive checksum verification failed\nsource: %s\nexpected SHA-256: %s\nactual SHA-256: %s\nbytes: %s\n' \
      "${url}" "${sha}" "${actual}" "${bytes}" >&2
    exit 1
  fi
}

if [ "${tool_set}" = media ]; then
  test "$(uname -s)" = Linux
  test "$(uname -m)" = x86_64
  # gcc/make are part of the ubuntu-24.04 runner image. No package manager,
  # dependency autodetection, source tree, or media enters the shipped image.
  for prerequisite in gcc make readelf; do
    command -v "${prerequisite}" >/dev/null
  done
  fetch_verify "https://ffmpeg.org/releases/ffmpeg-${FFMPEG_VERSION}.tar.xz" \
    "${FFMPEG_SHA256}" "${download_root}/ffmpeg.tar.xz"
  fetch_verify "https://github.com/madler/zlib/releases/download/v${ZLIB_VERSION}/zlib-${ZLIB_VERSION}.tar.gz" \
    "${ZLIB_SHA256}" "${download_root}/zlib.tar.gz"
  fetch_verify "https://storage.googleapis.com/downloads.webmproject.org/releases/webp/libwebp-${WEBP_VERSION}-linux-x86-64.tar.gz" \
    "${WEBP_SHA256}" "${download_root}/webp.tar.gz"
  tar -xJf "${download_root}/ffmpeg.tar.xz" -C "${download_root}"
  tar -xzf "${download_root}/zlib.tar.gz" -C "${download_root}"
  tar -xzf "${download_root}/webp.tar.gz" -C "${download_root}" \
    "libwebp-${WEBP_VERSION}-linux-x86-64/bin/cwebp"
  (
    cd "${download_root}/zlib-${ZLIB_VERSION}"
    ./configure --static --prefix="${download_root}/zlib-prefix" >"${download_root}/zlib-build.log" 2>&1 &&
    make -j2 >>"${download_root}/zlib-build.log" 2>&1 &&
    make install >>"${download_root}/zlib-build.log" 2>&1
  ) || { cat "${download_root}/zlib-build.log" >&2; exit 1; }
  (
    cd "${download_root}/ffmpeg-${FFMPEG_VERSION}"
    ./configure --disable-autodetect --disable-everything --disable-network \
      --disable-doc --disable-debug --disable-x86asm --disable-shared \
      --enable-static --enable-small --enable-ffmpeg --enable-ffprobe \
      --enable-zlib --extra-cflags="-I${download_root}/zlib-prefix/include" \
      --extra-ldflags="-L${download_root}/zlib-prefix/lib" \
      --enable-protocol=file,pipe --enable-indev=lavfi \
      --enable-demuxer=mov,image2,image2pipe,png_pipe,jpeg_pipe,webp_pipe \
      --enable-muxer=image2,image2pipe,mp4 \
      --enable-decoder=wrapped_avframe,png,mjpeg,webp,mpeg4,h264 \
      --enable-encoder=png,mpeg4 --enable-parser=png,mjpeg,mpeg4video,h264 \
      --enable-filter=scale,setsar,color,format,null \
      >"${download_root}/ffmpeg-build.log" 2>&1 &&
    make -j2 ffmpeg ffprobe >>"${download_root}/ffmpeg-build.log" 2>&1
  ) || { cat "${download_root}/ffmpeg-build.log" >&2; exit 1; }
  install -m 0755 "${download_root}/ffmpeg-${FFMPEG_VERSION}/ffmpeg" "${install_root}/ffmpeg"
  install -m 0755 "${download_root}/ffmpeg-${FFMPEG_VERSION}/ffprobe" "${install_root}/ffprobe"
  install -m 0755 "${download_root}/libwebp-${WEBP_VERSION}-linux-x86-64/bin/cwebp" "${install_root}/cwebp"
  # Only the runner's C runtime may remain dynamically linked. This rejects
  # accidental adoption of unpinned codec, PNG, zlib, or other shared libraries.
  for media_tool in ffmpeg ffprobe cwebp; do
    dependencies="$(readelf -d "${install_root}/${media_tool}" | awk '/NEEDED/ {gsub(/[][]/, "", $5); print $5}')"
    while read -r dependency; do
      case "${dependency}" in
        "") ;;
        libc.so.6|libm.so.6|libpthread.so.0|librt.so.1|libdl.so.2|ld-linux-x86-64.so.2) ;;
        *) printf 'unreviewed media dependency: %s\n' "${dependency}" >&2; exit 1 ;;
      esac
    done <<< "${dependencies}"
  done
  test "$("${install_root}/ffmpeg" -version | awk 'NR == 1 {print $3}')" = "${FFMPEG_VERSION}"
  test "$("${install_root}/ffprobe" -version | awk 'NR == 1 {print $3}')" = "${FFMPEG_VERSION}"
  test "$("${install_root}/cwebp" -version)" = "$(printf '%s\nlibsharpyuv: %s' "${WEBP_VERSION}" "${WEBP_SHARPYUV_VERSION}")"
  "${install_root}/ffmpeg" -version
  "${install_root}/ffprobe" -version
  "${install_root}/cwebp" -version
  echo "${install_root}" >> "${GITHUB_PATH}"
  exit 0
fi

fetch_verify \
  "https://github.com/gitleaks/gitleaks/releases/download/${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION#v}_linux_x64.tar.gz" \
  "${GITLEAKS_SHA256}" "${download_root}/gitleaks.tar.gz"
tar -xzf "${download_root}/gitleaks.tar.gz" -C "${download_root}" gitleaks
install -m 0755 "${download_root}/gitleaks" "${install_root}/gitleaks"

fetch_verify \
  "https://get.helm.sh/helm-${HELM_VERSION}-linux-amd64.tar.gz" \
  "${HELM_SHA256}" "${download_root}/helm.tar.gz"
tar -xzf "${download_root}/helm.tar.gz" -C "${download_root}" linux-amd64/helm
install -m 0755 "${download_root}/linux-amd64/helm" "${install_root}/helm"

# Install the scanner directly from Aqua's immutable release archive. Do not
# add trivy-action/setup-trivy: the Trivy action ecosystem suffered a 2026
# tag/Release compromise, while this path has one reviewed archive URL and one
# repository-owned SHA-256 lock.
fetch_verify \
  "https://github.com/aquasecurity/trivy/releases/download/${TRIVY_VERSION}/trivy_${TRIVY_VERSION#v}_Linux-64bit.tar.gz" \
  "${TRIVY_SHA256}" "${download_root}/trivy.tar.gz"
tar -xzf "${download_root}/trivy.tar.gz" -C "${download_root}" trivy
install -m 0755 "${download_root}/trivy" "${install_root}/trivy"

echo "${install_root}" >> "${GITHUB_PATH}"

# VERIFY WHAT WAS INSTALLED, not merely that something ran. The checksum above
# proves the ARCHIVE is the pinned one; it says nothing about which binary the
# extraction actually placed on PATH, so every tool is asked its own version
# and the answer is ASSERTED against the pin before it is printed. A printed
# version nobody compares is a log line, not a check — the failure mode is a
# gate that scans, lints or renders with a tool the repository never pinned,
# reports green, and leaves no signal that anything was wrong.
#
# Each comparison is exact, and each tool's own reporting shape decides how the
# value is read:
#   gitleaks  `version` prints the bare `X.Y.Z` with no `v`, so the pin is
#             compared with its `v` stripped.
#   helm      `version --short` appends the build's git hash (`vX.Y.Z+gHASH`),
#             which is not the pin; `--template='{{.Version}}'` returns exactly
#             `vX.Y.Z`, so that is what the assertion reads while `--short`
#             stays as the human-legible log line.
#   trivy     `--version` prints `Version: X.Y.Z` on its first line.
test "$("${install_root}/gitleaks" version)" = "${GITLEAKS_VERSION#v}"
"${install_root}/gitleaks" version
test "$("${install_root}/helm" version --template='{{.Version}}')" = "${HELM_VERSION}"
"${install_root}/helm" version --short
test "$("${install_root}/trivy" --version | awk 'NR == 1 {print $2}')" = "${TRIVY_VERSION#v}"
"${install_root}/trivy" --version
