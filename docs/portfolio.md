# Portfolio delivery

The portfolio groups LIDER SEA photos and videos by type of work. Its catalog
contains 79 photo references and three videos across 13 named galleries and
eight standalone records. This is not a count of completed projects. The blue
hull gallery is a collection of painting work; the Silverton gallery describes
fiberglass access work for engine removal. Neither implies a verified
before-and-after sequence or general mechanical engine service.

## Browse the galleries

Choose a work type to filter the gallery tiles. **All Work** clears the
filter. When more than nine tiles match, select **View more work** to see
the rest. Changing the filter collapses the list again.

Open a tile and use **Previous** and **Next** to move through the gallery.
Choose a thumbnail to jump to a photo. Galleries with videos also have
numbered video buttons. The clips have no captions. **Close** or Escape
stops playback and returns focus to the tile.

Select **Ask about similar work** to include the gallery title in a quote
request. Choose the type of work separately. **Remove reference** clears
the title. If galleries are unavailable, use the quote form or phone links
directly.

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

Use **Prepare email** to check the form and create a draft in the browser.
Select **Open email app**, review the message, attach any photos and send
it from the email app. If the app fails to open or drops information, use
**Copy message** or select the prepared text and copy it manually.

The form does not send a request to the origin or store visitor details.
The regional phone links are available independently of the form.

## Deployment sequence

Publishing an application release is separate from promotion. Provision and
populate the qualified, site-specific media storage first, preserving existing
content. An authored composition change selects the verified release and its
acquisition receipt together with the exact media activation values. Review and
merge that combined change atomically rather than promoting a media-disabled
portfolio or adding unknown media values to an older chart. Existing platform
policy, edge/account evidence, signature and admission checks remain required.

## Measured build budgets

The table records the original portfolio build in 0.1.50. The non-branding
caps still apply. [Branding](branding.md) lists the separate allowance for
the official logo and the measurements with that logo. The static shell
has a 2 KiB cap and App has a 9,600-byte source cap. Components and catalog
metadata each have source caps. The local-origin guard checks every browser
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
