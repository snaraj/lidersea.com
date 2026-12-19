# Security rebuild 0.1.50

The portfolio release also updates the Go builder from 1.26.10 to 1.26.12
and Vite from 8.3.4 to 8.3.7. The source and runtime vulnerability gates
remain mandatory; no finding is suppressed or excluded.

The runtime scan identified five HIGH standard-library findings in the old
binary: CVE-2026-97044, CVE-2026-97047, CVE-2026-97048,
CVE-2026-97049, and CVE-2026-97053. The
[Go security announcement](https://groups.google.com/g/golang-announce/c/m-SiZ8ZdQyI/m/aUSQXs10AQAJ)
and [release history](https://go.dev/doc/devel/release#go1.26.12) identify
Go 1.26.12 as the patched release on the selected Go 1.26 line. The module,
container builder, application gate, browser smoke lane, and CodeQL lane now
select that same version.

The source scan identified CRITICAL CVE-2026-140097 in Vite 8.3.4. The
[upstream advisory](https://github.com/vitejs/vite/security/advisories/GHSA-p4f5-76q4-ffq7)
identifies 8.3.7 as patched. Its affected surface is a network-exposed
development server; production serves the compiled frontend from the Go
binary. The build dependency is still updated and scanned. The lockfile was
regenerated with the existing pinned Node 24.22.1 and npm 11.19.1, with
lifecycle scripts disabled. It resolves Vite's updated Rolldown requirement
to 1.2.19, including the matching optional platform packages.

## Verified public builder identity

The official `docker.io/library/golang:1.26.12-trixie` tag resolved to the
following multi-architecture index and required children:

| Artifact | SHA-256 |
| --- | --- |
| Image index | `d4ca7b1da911392371dfaa6475e733b7a6426da36ab8d28ccc7b0899c8191cf9` |
| Linux amd64 | `18ca4da30c300da23df0aa5a8e4c2bd2d1bffdebdd157069347b9460a121273a` |
| Linux arm64 | `e2f9fa3671c763358f045d959251ae50c226184968ddc4dfbffab795e7624e79` |

Registry response bytes were checked against their SHA-256 digest headers;
the immutable index reference returned the same bytes as the tag, and each
required child matched its index descriptor's digest and size. The Dockerfile
pins the index, allowing the builder to select the requested architecture.
Both child configuration blobs also matched their declared digest and size,
named the expected Linux architecture, and declared `GOLANG_VERSION=1.26.12`.
The Node builder and distroless runtime pins are unchanged from 0.1.49.

These source selections do not prove a deployed workload is patched. The
release must rebuild and pass the existing source, image, signature, and
attestation gates; deployment separately selects the published image digest.
The evidence in `security-rebuild-0.1.49.md` remains a historical record.
