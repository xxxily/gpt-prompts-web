# Data Import Workflow

The static gallery reads the root-level `data.js` file through:

```html
<script src="./data.js"></script>
```

Do **not** regenerate the root `data.js` with `repo/scripts/prepare_data.py` alone. That script belongs to the older bundled source snapshot and only parses the local EvoLinkAI README/tweet metadata. Running it by itself would omit merged cases and localization metadata imported from `freestylefly/awesome-gpt-image-2`.

Use the dedicated importer instead:

```bash
python3 scripts/import_awesome_gpt_image_2.py --download-images
```

## What the importer does

1. Parses the existing root `data.js` as the canonical current gallery data.
2. Repairs existing empty prompts/images from the bundled README or raw tweet metadata when available.
3. Fetches upstream `data/cases.json` from `freestylefly/awesome-gpt-image-2`.
4. Deduplicates by exact prompt and by same-source prompt/title similarity.
5. Preserves distinct same-source prompts as separate cases.
6. Adds source metadata (`sourceRepo`, `sourceCaseId`, `styles`, `scenes`, `githubUrl`) for imported records.
7. Normalizes localization metadata (`categoryEn` and available `titleEn`) for gallery display.
8. Mirrors upstream images locally when `--download-images` is used.
9. Validates unique IDs, required fields, and local image paths before writing `data.js`.
10. After importing or adding images, run `python3 scripts/generate_webp_images.py` to create missing WebP siblings.

## Current import summary

The current merge integrated upstream data into 531 unique gallery records. Imported records from `freestylefly/awesome-gpt-image-2` are namespaced with IDs like `awesome-gpt-image-2-case-405`, while older local records keep their original tweet IDs.


## Source attribution

The current gallery should credit both upstream sources:

- https://github.com/EvoLinkAI/awesome-gpt-image-2-API-and-Prompts
- https://github.com/freestylefly/awesome-gpt-image-2

Prompt bodies are source material and should not be translated during localization work; only UI metadata such as categories and case titles is localized.
