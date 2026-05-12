# Data Import Workflow

The static gallery reads the root-level `data.js` file through a generated
`data.manifest.json` file. The page first fetches the manifest without cache,
then requests `data.js?v=<content-hash>` so browsers do not keep serving stale
gallery data after a publish.

Do **not** regenerate the root `data.js` with `repo/scripts/prepare_data.py` alone. That script belongs to the older bundled source snapshot and only parses legacy EvoLinkAI README/tweet metadata. Running it by itself would omit split `cases/*.md` records, merged cases, and localization metadata imported from both upstream sources.

Use the dedicated importer instead. For the normal repeat sync from a fresh EvoLinkAI checkout:

```bash
rm -rf /tmp/evolink-gpt-image-2
git clone --depth 1 https://github.com/EvoLinkAI/awesome-gpt-image-2-API-and-Prompts.git /tmp/evolink-gpt-image-2
python3 scripts/import_awesome_gpt_image_2.py \
  --evolink-source-dir /tmp/evolink-gpt-image-2 \
  --sync-evolink-snapshot \
  --download-images
python3 scripts/generate_webp_images.py
```

If `repo/` is already up to date and you only want to re-merge data:

```bash
python3 scripts/import_awesome_gpt_image_2.py --download-images
```

## What the importer does

1. Parses the existing root `data.js` as the canonical current gallery data.
2. Optionally syncs a fresh EvoLinkAI checkout into `repo/` with `--sync-evolink-snapshot`.
3. Parses EvoLinkAI split category files under `cases/*.md` plus bundled legacy metadata when available.
4. Fetches upstream `data/cases.json` from `freestylefly/awesome-gpt-image-2`.
5. Deduplicates by exact prompt and by same-source prompt/title similarity.
6. Collapses remaining exact-prompt duplicates and records merged source links in `alternateSources`.
7. Collapses duplicate-image cases by local file hash or remote image URL, even when titles/prompts differ.
8. Collapses near-identical duplicate images with a conservative dHash + thumbnail RMS check.
9. Preserves distinct same-source prompts as separate cases when the prompt/title content and output image differ.
10. Adds source metadata (`sourceRepo`, `sourceCaseId`, `sourceCategorySlug`, `styles`, `scenes`, `githubUrl`) for imported records.
11. Normalizes localization metadata (`categoryEn` and `titleEn`) for gallery display.
12. Mirrors upstream images locally when `--download-images` is used.
13. Validates unique IDs, required fields, and local image paths before writing `data.js`.
14. Writes `data.manifest.json` with the current `data.js` content hash and generation timestamp for cache busting.
15. After importing or adding images, run `python3 scripts/generate_webp_images.py` to create missing WebP siblings.

## Current import summary

The current merge integrated upstream data into 734 unique gallery records after collapsing 68 exact duplicate-image groups and 11 near-identical duplicate-image groups. The latest EvoLinkAI sync used commit `42bd363` (`feat: add 19 new GPT-Image-2 prompt cases (May 9 daily batch)`) and parsed 436 EvoLinkAI cases from split category files. Imported records from `freestylefly/awesome-gpt-image-2` are namespaced with IDs like `awesome-gpt-image-2-case-405`, while X-sourced EvoLinkAI records keep their tweet status IDs when possible. Merged duplicate records retain source/title/prompt details in `alternateSources`.

## Source attribution

The current gallery should credit both upstream sources:

- https://github.com/EvoLinkAI/awesome-gpt-image-2-API-and-Prompts
- https://github.com/freestylefly/awesome-gpt-image-2

Prompt bodies are source material and should not be translated during localization work; only UI metadata such as categories and case titles is localized.
