# Portfolio delivery

The portfolio replaces the placeholder with actual LIDER SEA work. Its catalog
contains 79 photo references and three videos across 13 named galleries and
eight standalone records. This is not a count of completed projects. The blue
hull gallery is a collection of painting work; the Silverton gallery describes
fiberglass access work for engine removal. Neither implies a verified
before-and-after sequence or general mechanical engine service.

## Design evidence

Twenty local concepts explored photographic grids, editorial openings, service
directories and workshop-led layouts. Three independent reviewers assessed all
twenty: two inspected content, customer paths and CSS; one inspected every
concept in desktop Safari. The rubric weighted work presentation/grouping 30%,
visual craft 25%, contact clarity 20%, mobile/accessibility 15%, and truthful
concise content 10%. Ratings are agent judgments, not customer research or
measured conversion rates.

Round 1 advanced concepts 07, 20, 17, 16, 12 and 02. Those six were revised to
keep calling and coverage visible on mobile, enlarge labels and bring gallery
evidence forward. All six received desktop and 320/390/768px CSS viewport
inspection in Safari. These narrow views were desktop iframe viewports, not
physical phone tests. The equal mean of the three second-round ratings was:

| Concept | Direction | Score / 5 |
| --- | --- | ---: |
| 17 | The Portfolio Wall | 4.790 |
| 07 | The Grid | 4.600 |
| 16 | A Place for Every Project | 4.545 |
| 20 | Simple, Seaworthy | 4.530 |
| 02 | The Work Speaks | 4.523 |
| 12 | At Your Marina | 4.467 |

Concept 17 supplies the production direction: immediate photography, a compact
service/contact rail, and solid caption panels on narrow screens. The original
“whole job” wording was corrected because the evidence includes collections and
single photographs. Shared prototype interaction testing also caught and fixed
missing service options and Safari focus restoration after gallery dismissal.

Round 3 exercised concepts 17, 07 and 16 through filtering, photo galleries,
video playback, contextual quote completion and Escape/focus paths. Both
regional phone destinations were inspected without placing calls. It caught a
prototype video-cleanup gap, which was fixed and rechecked: closing stopped
playback and removed Safari’s audio indicator. Quote category preselection and
visible confirmation were also rechecked. Native UI observations do not replace
the shipped-artifact, three-engine browser lane.

The built production runtime was also inspected in native Safari with the
prepared real media. Desktop and narrowed-window layouts, filtering, video
playback and Escape cleanup, focus restoration and a synthetic email handoff
passed. The narrowed production check used window resizing and page zoom;
exact CSS widths were not measured. Category preselection was not established,
and no call or email was sent. Precise 320px geometry remains the browser lane’s
responsibility.

## Media boundary

The offline recipe produces 720px maximum-edge thumbnails and 1600px full-photo
variants without cropping or upscaling. The prepared catalog references 165
deduplicated assets: 162 WebPs and three unchanged original MP4s. Media totals
48,568,776 bytes. The original source hashes were unchanged after preparation;
a second full run reproduced the output byte-for-byte. The recipe strips photo
EXIF/XMP/ICC metadata. Video metadata remains unchanged; reviewed tag names did
not include location fields. Video audio has not been transcribed or audited.

Every URL uses `/media/immutable/<sha256>/<name>`. The publisher validates file
identity before provisioning; the existing Go handler supplies rooted filesystem
containment, content types, immutable caching, bounded concurrency and range
responses. The browser loads thumbnails lazily and video only on demand.

The legacy `/api/board` and `/api/reviews` routes retain their read and cache
contracts but return explicit unavailable envelopes with no sample work or
fabricated testimonials. Sample-domain tests remain as fixtures.

Application Helm defaults keep media disabled. Enabling it requires the exact
platform-owned `lidersea-com-media` claim, mounted read-only at
`/var/lib/lidersea/media`; this chart never provisions storage. The default
concurrency is 16. Both the PVC source and container mount are read-only.

The origin stamps `data-portfolio-media="enabled"` or `"disabled"` into every
precomputed theme variant. It is a display hint, never an authorization input.
Changing the DOM cannot activate the route. Its bytes participate in the shell
ETag, so enabling storage cannot reuse a disabled document’s validator.

## Contact behavior

The telephone links use the existing Maryland/Mid-Atlantic and Florida business
numbers. The quote form validates locally and prepares an email addressed to
the existing business inbox. The visitor reviews and sends it in their email
application; the website does not claim delivery, submit an origin POST or
persist visitor details. A prepared-message fallback supports visitors whose
email application does not open.

## Deployment sequence

Publishing an application release is separate from promotion. Provision and
populate the qualified, site-specific media storage first, preserving existing
content. An authored composition change selects the verified release and its
acquisition receipt together with the exact media activation values. Review and
merge that combined change atomically rather than promoting a media-disabled
portfolio or adding unknown media values to an older chart. Existing platform
policy, edge/account evidence, signature and admission checks remain required.

## Measured build budgets

The portfolio introduction in 0.1.50 added a new surface, so its budgets below
were derived from that finished build rather than the old placeholder. The
subsequent official-logo correction keeps these non-branding caps; its separate
exact-artwork allowance and current measurements are in [Branding](branding.md). The static shell’s 2 KiB cap and App’s
9,600-byte source cap remain unchanged. New components and catalog metadata each
have explicit source caps, and the local-origin guard now visits every browser
source file.

| Surface | Previous cap | Measured bytes | New cap |
| --- | ---: | ---: | ---: |
| Stylesheet source | 13,600 | 26,074 | 27,648 |
| Largest built asset | 49,152 | 107,200 | 114,688 |
| Entire embedded bundle | 65,536 | 128,151 | 139,264 |

The largest asset compresses to about 36 KiB. The embedded total includes the
214-byte build placeholder, which is not publicly served. No portfolio photo
or video is part of these bytes. Future increases on an unchanged surface remain
regressions; this adjustment is specific to the new portfolio/gallery/quote
surface.
