# Browser UI evidence

The browser lanes run the built Go server with its embedded production Svelte
bundle. `scripts/smoke-server.mjs` creates a temporary media directory, enables
that server's media configuration and removes the directory when the process
ends. It never starts Vite or contacts another service.

`media-fixtures.mjs` contains an 80-byte synthetic WebP and a 1,850-byte silent
H.264 MP4, generated from a solid teal frame. The wrapper maps catalog paths to
these UI doubles. Their bytes deliberately do **not** match the real catalog's
content digests. This suite proves browser interactions, layout, Range-capable
playback through the actual handler and resource origin behavior; it proves
neither production-media identity nor photographic appearance, original audio,
transcripts or caption correctness. The offline media conversion checks prove
real file/digest integrity separately. Visual review uses the real prepared
media outside Git.

The portfolio lane checks filtering, complete gallery reachability, full-photo
selection, explicit focus return, video teardown, email handoff validation and
copy fallback, mobile controls, and fail-closed handling of the media capability
stamp. The Go suite proves the actual enabled/disabled server stamp; the browser
lane substitutes disabled and unknown values only to test frontend handling.

Run the existing repository smoke command after building the frontend and Go
binary, with `LIDERSEA_SMOKE_BINARY` set to that binary. Use the pinned driver and
its matching engines. A missing engine is an environment failure, never a reason
to skip an assertion or substitute another browser revision.

The branding lane uses the real embedded official PNG, not a synthetic media
fixture. It verifies its digest and proportions, all reading themes, media-off
availability, and matching no-JavaScript/hydrated header geometry at 320 and
390 pixels. The Go suite separately proves the real default media-disabled
configuration serves the same asset.
