<div align="center">

<img src="frontend/src/branding/lidersea-logo.png" width="360" alt="">

# LIDER SEA

Fiberglass boat repair, refinishing and painting on the East Coast.

**[Portfolio build](docs/portfolio.md)** · [Media delivery](#media) · [Brand artwork](docs/branding.md) · [Public site](https://lidersea.com)

</div>

The team serves Maryland’s Eastern Shore, the Mid-Atlantic and Florida.
The public site currently shows a holding page. In the portfolio build,
a boat owner can use a gallery as a reference when requesting a quote.

```mermaid
flowchart LR
    A[Gallery] -->|Reference| B[Quote draft]
    B --> C[Review in email app]
    B --> D[Copy message]
```

In the portfolio, open a gallery and choose **Ask about similar work** to include its title
in a quote request. Select the work type separately. **Prepare email** builds
a draft in the browser. Choose **Open email app**, review the message,
attach photos and send it there. If the app doesn't open, copy the
message or use a regional phone link.
The form sends no contact details to the site.

## How it works

Go embeds the Svelte interface and [official logo](docs/branding.md) in
one binary. The server prepares a page for each reading theme. A returning
visitor gets the selected theme on the first response, and each variant
has its own cache validator.

## Media

The photographs and films live outside the application image. The browser
loads thumbnails as they come into view and requests video on demand.
Content hashes give each file a stable address, and byte ranges allow
seeking through a film.

Media starts disabled. When the collection is unavailable, visitors can
still contact the team. Enabling it changes the page validator so browsers
can pick up the galleries even when the interface hasn't changed.

[Gallery controls and delivery](docs/portfolio.md) ·
[Bundle sizes with the logo](docs/branding.md#bounded-embedded-asset-category) ·
[Media preparation](scripts/media/README.md)

## Development

See the [build and test instructions](AGENTS.md#quality-gates--exact-commands-and-patterns)
for the embedded application and browser checks.

## Releases

[Release history](CHANGELOG.md) · [Artifact verification](docs/release-governance.md) ·
[Security](SECURITY.md). A release identifies a build. Gallery availability
depends on the site's media configuration.

<a id="license"></a>

## Rights and attribution

The [MIT license](LICENSE) covers the code. All rights reserved for site
text, images, video, audio and branding.
