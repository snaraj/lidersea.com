# Official Lidersea branding

The owner-provided yellow logo and stylized lettering are the official Lidersea
artwork. `frontend/src/branding/lidersea-logo.png` is the unchanged original:
657 × 73 pixels, 73,024 bytes, SHA-256
`c308d3153ba88339aa36c541ef217341d24d43345283ae138b98e89482e5373b`.
This first-party branding category is separate from the external portfolio
photos and videos. It carries no third-party creative-asset license claim.

Use this artwork wherever the site displays its logo. Preserve the lettering,
yellow color and complete original artwork: no redraw, recolor, crop,
filter, stretched proportions or generic text substitute. Theme changes affect
the surrounding interface, never the artwork. A replacement requires owner
approval and a reviewed update to this provenance record and its digest checks.

Both the interactive header and the no-JavaScript fallback use the same source
file. Vite emits one content-addressed PNG under `/assets/`; Go embeds and serves
it with the application. Branding is available independently of the portfolio
media flag, external storage and PVC. The home link retains a 44-pixel target;
the image keeps its 657:73 proportions, and narrow headers display “Call” while
the accessible name retains the business and phone number.

The page grid uses a zero-minimum column and the header has no intrinsic
minimum width, so the preferred logo size can shrink beside the fixed contact
and appearance controls. Browser checks require each control to stay within
the viewport, avoid overlap and receive pointer events at its center.

## Bounded embedded asset category

The existing 136 KiB (139,264-byte) bundle cap continues to bound all
non-branding bytes, including the hidden build placeholder. Only one PNG at
the hashed `assets/lidersea-logo-<hash>.png` path, with the exact size and digest
above, receives a separate 72 KiB (73,728-byte) allowance. Missing, changed,
unhashed, renamed or duplicated branding is refused. The combined maximum is
208 KiB (212,992 bytes); the individual asset cap remains 112 KiB and the served
HTML shell cap remains 2 KiB. The source caps also remain unchanged.

The pinned Node/npm build measures 201,628 embedded bytes: 128,604 non-branding
bytes plus the unchanged 73,024-byte logo. Its largest asset is the 107,421-byte
JavaScript bundle; CSS is 19,100 bytes, built HTML is 1,869 bytes, and the hidden
placeholder is 214 bytes. The PNG consumes 99.0% of its narrow allowance; it
does not supply extra headroom to application code.

Source tests bind the original bytes and both header references. Go tests bind
the built asset, exact allowance and actual media-disabled serving in every
theme. The existing Chromium/WebKit/Gecko lane checks phone proportions,
unchanged appearance, accessible calling and static/hydrated geometry. Browser
engines are installed only by that existing CI lane, not by the local task.
