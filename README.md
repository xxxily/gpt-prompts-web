# GPT Prompts Web

A lightweight static gallery for browsing GPT-Image-2 prompt cases. The app is built as plain HTML/CSS/JavaScript and reads its gallery records from the root-level `data.js` file.

## Features

- **Bilingual UI**: Chinese and English labels for navigation, search, page metadata, categories, and case titles.
- **Language-aware first visit**: the initial language follows the browser language (`zh*` -> Chinese, all others -> English) until the user manually switches language.
- **Persistent preferences**: theme and manually selected UI language are saved in `localStorage`.
- **Prompt-safe localization**: prompt bodies stay in their original language; only UI metadata such as categories and titles is localized.
- **Cache-safe data refreshes**: data updates write a version manifest, and the page requests `data.js` with that version to avoid stale browser cache.
- **Static deployment**: no build step is required for the current app.

## Quick Start

Run any static file server from the project root:

```bash
python3 -m http.server 8080
```

Then open:

```text
http://localhost:8080
```

You can also open `index.html` directly in a browser, but serving from localhost is recommended for consistent asset loading.

## Project Structure

```text
.
├── index.html                  # Static gallery UI, styles, and runtime logic
├── data.js                     # Generated prompt case data consumed by the page
├── data.manifest.json          # Generated cache-busting version for data.js
├── scripts/
│   ├── generate_webp_images.py
│   └── import_awesome_gpt_image_2.py
├── docs/
│   └── data-import.md          # Data refresh workflow notes
├── THIRD_PARTY_NOTICES.md      # Source and license notes
└── repo/                       # Bundled upstream snapshot and mirrored assets
```

## Data Workflow

The page loads data by fetching `data.manifest.json` without cache, then loading
`data.js?v=<content-hash>`. This keeps the data payload cacheable while forcing a
fresh URL whenever the generated data changes.

To refresh merged data, use the dedicated importer instead of running scripts inside `repo/` directly. When syncing a fresh EvoLinkAI checkout:

```bash
git clone --depth 1 https://github.com/EvoLinkAI/awesome-gpt-image-2-API-and-Prompts.git /tmp/evolink-gpt-image-2
python3 scripts/import_awesome_gpt_image_2.py \
  --evolink-source-dir /tmp/evolink-gpt-image-2 \
  --sync-evolink-snapshot \
  --download-images
python3 scripts/generate_webp_images.py
```

See [`docs/data-import.md`](docs/data-import.md) for details.

## Image Optimization

The gallery keeps the original jpg/png files as the compatibility fallback and
generates same-name WebP siblings for browsers that support WebP:

```bash
python3 scripts/generate_webp_images.py
```

Run this after adding or downloading new case images. The script scans
`repo/images`, skips WebP files that are already current, and regenerates files
only when the source image is newer. The runtime still falls back to the original
jpg/png if a browser does not support WebP or if a matching `.webp` file is
missing.

## Internationalization Notes

- `index.html` owns the runtime translation table and language toggle.
- `data.js` includes `categoryEn` and `titleEn` metadata for English display.
- The app intentionally does **not** translate `prompt` text because prompt wording is part of the original case data.
- User language is only fixed after clicking the language switch; otherwise first visit follows browser language.

## Data Sources & Acknowledgements

This project reorganizes and presents prompt data inspired by and derived from these open-source projects:

- [EvoLinkAI/awesome-gpt-image-2-API-and-Prompts](https://github.com/EvoLinkAI/awesome-gpt-image-2-API-and-Prompts) — curated GPT-Image-2 prompt/API cases and community examples.
- [freestylefly/awesome-gpt-image-2](https://github.com/freestylefly/awesome-gpt-image-2) — structured GPT-Image-2 prompt cases, templates, and prompt-engineering references.

Please check each upstream repository for its latest license and attribution requirements. This repository also keeps source notes in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Repository

Project repository: <https://github.com/xxxily/gpt-prompts-web>
