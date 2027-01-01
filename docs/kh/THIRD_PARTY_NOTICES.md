# Third-party notices – Kochheft

Kochheft is a fork of [Mealie](https://github.com/mealie-recipes/mealie) and, like Mealie, licensed under the AGPL-3.0 (PLAN.md D2). This file lists the third-party software that Kochheft adds to Mealie or ships with it, with the reason it is needed.

Mealie's own dependencies come with Mealie, each under its own license. They are listed in Mealie's package files:

- backend: `pyproject.toml` and `uv.lock`
- frontend: `frontend/package.json` and `frontend/pnpm-lock.yaml`
- base images: `docker/Dockerfile`

All licenses below were checked at the source on 2026-10-31, from the license data on GitHub and the package data inside the images. Every entry has an OSI-approved license; there is no source-available server part (PLAN.md section 9, item 4).

**Deutsch:** Diese Datei nennt alle fremden Teile, die Kochheft zu Mealie dazunimmt oder mitliefert, mit Lizenz und Grund. Mealies eigene Abhängigkeiten stehen in Mealies Paketlisten.

## Shipped with every installation

| Component | Version | License | Source | Why |
|---|---|---|---|---|
| Mealie | v3.29.0 | AGPL-3.0 | [mealie-recipes/mealie](https://github.com/mealie-recipes/mealie) | The app itself; Kochheft is a fork of it (D1). |
| Material Design Icons | 7.4.47 | Apache-2.0 | [npm](https://www.npmjs.com/package/@mdi/js), [Pictogrammers](https://pictogrammers.com/library/mdi/) | The eight symbols for the settings of a Thermomix (D119): timer-outline, thermometer, speedometer, restore, silverware-spoon, barley, pot-steam and pot-mix, copied unchanged into `frontend/kh/app/assets/kh-thermomix.css`, so the cookbook's PDF can draw them too. Mealie brings the package for its own icons. License checked in the installed package on 2027-01-01. |
| cloudflared | 2026.12.2 | Apache-2.0 | image `cloudflare/cloudflared`, [cloudflare/cloudflared](https://github.com/cloudflare/cloudflared) | Tunnel for access from outside without an open router port (D14, D27). The `tunnel` service only starts with `kh/ops/tunnel.sh on`. |
| distroless base image (Debian 13) | as pinned by cloudflared 2026.12.2 | Debian packages under their own licenses | `gcr.io/distroless/base-debian13`, the base of the cloudflared image | Comes with cloudflared. |
| rclone | 1.76.1 | MIT | image `rclone/rclone`, pinned by digest in `kh/ops/cloud_backup.sh`, [rclone/rclone](https://github.com/rclone/rclone) | Uploads the encrypted weekly backup to the owner's own cloud drive (D102). Runs only on demand in a throwaway container, never as a service; license checked on GitHub on 2026-12-02 (MIT). Release of 2026-12-09, older than the 5-day rule. |
| speaches | 0.8.3 (`-cpu` image) | MIT | image `ghcr.io/speaches-ai/speaches`, [speaches-ai/speaches](https://github.com/speaches-ai/speaches) | OpenAI-compatible Whisper server for own audio and video files (P7.3). The `whisper` service only starts with `docker compose --profile whisper up -d whisper`. The image (amd64 and arm64) brings faster-whisper and CTranslate2 (MIT) and an Ubuntu 24.04 base. |
| faster-whisper models `tiny`, `base`, `small` | as published by Systran | MIT | [Systran on Hugging Face](https://huggingface.co/Systran), loaded by the `whisper` service on first use | CTranslate2 conversions of OpenAI's Whisper models (MIT). Downloaded once at runtime, not part of the image. |
| vosk-browser | 0.0.8 | Apache-2.0 | [npm](https://www.npmjs.com/package/vosk-browser), [ccoreilly/vosk-browser](https://github.com/ccoreilly/vosk-browser) | Speech recognition in the browser (WebAssembly build of Vosk) for the voice commands in cook mode (P7.5). Loaded only when the user switches the commands on. Brings uuid 9.0.0 (MIT). |
| Vosk model `vosk-model-small-de-0.15` | 0.15 | Apache-2.0 (file COPYING in the model) | [alphacephei.com/vosk/models](https://alphacephei.com/vosk/models), Alpha Cephei Inc. | Small German speech model for the voice commands (P7.5). Downloaded at image build from the ZIP with a pinned SHA-256, repacked as `.tar.gz` and served by the app itself under `/kh-models/`, so the browser never contacts a third party. About 45 MB in the image; loaded by the device on first use only. Built by the `voice-model` stage of `docker/Dockerfile`. |
| uqr | 0.1.3 | MIT | [npm](https://www.npmjs.com/package/uqr), [unjs/uqr](https://github.com/unjs/uqr) | Draws the QR codes on the "Aufs Handy" page (D81) and of printed recipes (D115) in the browser, so nothing is sent to a QR service. Pure JavaScript, no further runtime dependencies. License checked in the installed package (`license: MIT`, file LICENSE). |
| pywebpush | 2.5.0 | MPL-2.0 | [PyPI](https://pypi.org/project/pywebpush/), [web-push-libs/pywebpush](https://github.com/web-push-libs/pywebpush) | Sends the push messages of "Mitteilungen" (D75), encrypted for each device. Brings py-vapid 1.9.6 (MPL-2.0, signs the messages), http-ece 1.2.1 (MIT, encrypts them), aiohttp 3.14.5 (Apache-2.0 and MIT) with its helpers multidict, yarl, propcache, frozenlist, aiosignal (Apache-2.0) and aiohappyeyeballs (PSF-2.0), and six (MIT). The MPL-2.0 files are used unchanged, so their source stays at the upstream repositories. License scan: passes. |
| pypdf | 7.4.2 | BSD-3-Clause | [PyPI](https://pypi.org/project/pypdf/), [py-pdf/pypdf](https://github.com/py-pdf/pypdf) | Reads the text and embedded page images of a PDF that is shared or imported as a file (D84). Pure Python, no further runtime dependencies. License scan: passes. |
| WeasyPrint | 70.0 | BSD-3-Clause | [PyPI](https://pypi.org/project/weasyprint/), [Kozea/WeasyPrint](https://github.com/Kozea/WeasyPrint) | Makes the PDF of a cookbook or recipe card on the server at the chosen page size (D100), so iPad and Safari get the same pages as Chrome. Reads only recipe photos and the book's own pictures from the data folder, nothing from the network. Brings pydyf 0.13.0, tinycss2 1.5.1, cssselect2 0.10.1 (BSD-3-Clause), tinyhtml5 2.1.0 (MIT), Pyphen 0.18.1 (GPL-2.0+, LGPL-2.1+ or MPL-1.1, used under LGPL), brotli 1.2.1 (MIT) and zopfli 0.4.3 (Apache-2.0); cffi, fontTools and Pillow come with Mealie. License scan: passes. |
| Pango, HarfBuzz, fontconfig (Debian packages `libpango-1.0-0`, `libpangoft2-1.0-0`, `libharfbuzz-subset0`) | as in Debian 13 | LGPL-2.1+ (Pango), MIT (HarfBuzz, fontconfig) | Debian 13, installed in `docker/Dockerfile` | Text layout for WeasyPrint (D100). |
| Roboto, Lora, Nunito, Kalam (regular and bold, Latin subset, WOFF2) | Fontsource 5.3.1 | OFL-1.1 (license text with the copyright of each font next to the files) | [npm @fontsource](https://www.npmjs.com/org/fontsource), [fontsource/font-files](https://github.com/fontsource/font-files) | The cookbook's fonts to choose from (D105), in `mealie/kh/books/fonts`: the browser preview loads them from the server, the server's PDF reads the same files, nothing comes from a font service. About 180 KB. |
| DejaVu fonts (Debian package `fonts-dejavu-core`) | as in Debian 13 | Bitstream Vera license | Debian 13, installed in `docker/Dockerfile` | Signs the book's fonts lack in the PDF, such as ⅓ (D100, D105). |
| Alpine Linux | 3.22 | see the package list below | image `alpine:3.22` | Small base for the backup service (`kh/ops/backup/Dockerfile`, D20, D21). |
| Bundeslebensmittelschlüssel (BLS) | 4.0 (2025) | CC BY 4.0 | [blsdb.de](https://www.blsdb.de/assets/uploads/BLS_4_0_2025_DE.zip), Max Rubner-Institut | Nutrition values per 100 g in `mealie/kh/nutrition/data/bls.csv` (D44). Citation: Max Rubner-Institut (2025): Bundeslebensmittelschlüssel (BLS), Version 4.0 – Deutsche Nährstoffdatenbank. Karlsruhe. DOI 10.25826/Data20251217-134202-0. Changed: reduced to 9 values, salt computed from sodium × 2.5. Built by `mealie/kh/nutrition/build_bls.py` from the ZIP with a pinned SHA-256. |

### Packages in the backup image

The backup image is built on each machine from `alpine:3.22` with `apk upgrade --no-cache` (the security fixes of Alpine's packages) and `apk add --no-cache curl unzip tzdata age`. It needs curl for Mealie's API and Uptime Kuma, unzip to check backups, tzdata for the backup time, and age to encrypt the copies on a removable drive (`kh/ops/backup_copy.sh`, D32). The other packages come with Alpine or with these four.

Patch versions can differ a little between builds. The list below is from the build on 2026-10-31. To see the exact list on your machine:

```bash
docker run --rm --entrypoint apk kuechenhelfer-backup:dev list --installed
```

| Package | Version | License |
|---|---|---|
| curl, libcurl | 8.14.1 | curl (MIT-style) |
| unzip | 6.0 | Info-ZIP license (apk lists it as "custom") |
| tzdata | 2026e | Public domain |
| age (age, age-keygen) | 1.2.1 | BSD-3-Clause, [FiloSottile/age](https://github.com/FiloSottile/age) |
| BusyBox (busybox, busybox-binsh, ssl_client; provides `sh` and `crond`) | 1.37.0 | GPL-2.0-only |
| musl | 1.2.5 | MIT |
| musl-utils | 1.2.5 | MIT AND BSD-2-Clause AND GPL-2.0-or-later |
| OpenSSL (libcrypto3, libssl3) | 3.5.9 | Apache-2.0 |
| ca-certificates-bundle | 20261020 | MPL-2.0 AND MIT |
| zlib | 1.3.2 | Zlib |
| zstd-libs | 1.5.7 | BSD-3-Clause OR GPL-2.0-or-later |
| brotli-libs | 1.1.1 | MIT |
| c-ares | 1.34.9 | MIT |
| nghttp2-libs | 1.69.0 | MIT |
| libidn2 | 2.3.7 | GPL-2.0-or-later OR LGPL-3.0-or-later |
| libunistring | 1.3 | GPL-2.0-or-later OR LGPL-3.0-or-later |
| libpsl | 0.21.5 | MIT |
| alpine-baselayout, alpine-baselayout-data | 3.7.0 | GPL-2.0-only |
| apk-tools, libapk2 | 2.14.12 | GPL-2.0-only |
| scanelf (pax-utils) | 1.3.8 | GPL-2.0-only |
| alpine-keys | 2.5 | MIT |
| alpine-release | 3.22.7 | MIT |

## Used only for building and releasing (not shipped)

| Component | Version | License | Used in | Why |
|---|---|---|---|---|
| actions/checkout | v6 | MIT | `.github/workflows/kh-ci.yml`, `kh-release.yml` | Gets the code for tests and the release build. |
| docker/setup-buildx-action | v4 | Apache-2.0 | `kh-release.yml` | Sets up the image build. |
| docker/build-push-action | v7 | Apache-2.0 | `kh-release.yml` | Builds the amd64 and arm64 images. |
| docker/login-action | v4 | Apache-2.0 | `kh-release.yml` | Logs in to the GitHub Container Registry to push the image. |
| actions/setup-node | v6 | MIT | `kh-ci.yml` | Node for the licence scan and the click test. |
| pnpm/action-setup | v6 | MIT | `kh-ci.yml` | pnpm for the licence scan and the click test. |
| actions/upload-artifact | v7 | MIT | `kh-ci.yml` | Keeps the click test's screenshots when a step fails. |
| @playwright/test (with Chromium) | 1.64 | Apache-2.0 | `tests/e2e` (Mealie's), job `e2e` in `kh-ci.yml` | Drives the browser in the click test. |
| vue-tsc | 3.4 | MIT | `frontend` (development only), job `types` in `kh-ci.yml` | Checks the types of the frontend at every push: it finds a misspelled field or a forgotten case that the tests do not reach. Uses the TypeScript that Mealie brings. |

## Not part of Kochheft

Docker, Docker Compose, Colima, Uptime Kuma, the Cloudflare service and Google Gemini (with a key from Google AI Studio, D35) are installed or used by whoever runs Kochheft, under their own terms. Which data goes to which service is listed in the table „Was geht wohin“ in [README.md](README.md).
