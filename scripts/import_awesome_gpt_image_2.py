#!/usr/bin/env python3
"""Import upstream GPT-Image-2 prompt cases into this static gallery.

The gallery consumes root-level data.js as `window.PROMPTS_DATA`. This script is
idempotent: it preserves existing curated records, repairs blanks from bundled
EvoLinkAI README/case metadata when available, merges upstream cases with
duplicate protection, and can mirror remote images locally for offline/runtime
resilience.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import shutil
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data.js"
DATA_MANIFEST_PATH = ROOT / "data.manifest.json"
EVOLINK_SNAPSHOT_PATH = ROOT / "repo"
README_PATH = EVOLINK_SNAPSHOT_PATH / "README.md"
RAW_TWEETS_PATH = ROOT / "repo" / "gpt_image2_prompts.json"
PREFIX = "window.PROMPTS_DATA = "
EVOLINK_REPO = "EvoLinkAI/awesome-gpt-image-2-API-and-Prompts"
EVOLINK_RAW_BASE = f"https://raw.githubusercontent.com/{EVOLINK_REPO}/main/"
EVOLINK_GITHUB_BASE = f"https://github.com/{EVOLINK_REPO}"
UPSTREAM_REPO = "freestylefly/awesome-gpt-image-2"
UPSTREAM_CASES_URL = "https://raw.githubusercontent.com/freestylefly/awesome-gpt-image-2/main/data/cases.json"
UPSTREAM_DATA_RAW_BASE = "https://raw.githubusercontent.com/freestylefly/awesome-gpt-image-2/main/data/"

EVOLINK_CASE_FILES = {
    "ecommerce": ("产品与电商", "Products & E-commerce"),
    "ad-creative": ("商业海报与创意", "Commercial Posters & Creative"),
    "portrait": ("人像与真实摄影", "Portraits & Real Photography"),
    "poster": ("商业海报与创意", "Commercial Posters & Creative"),
    "character": ("角色与人物", "Characters & People"),
    "ui": ("UI 与社交媒体", "UI & Social Media"),
    "comparison": ("其他创意案例", "Other Creative Cases"),
}

TITLE_EN_OVERRIDES = {
    ("portrait", 119): "Classical Beauty in Chinese Wedding Dress",
    ("portrait", 123): "Moonlit Turn-Back Portrait in Chinese Deep-V Gown",
    ("portrait", 126): "Mirror Selfie Anime-Real Hybrid",
    ("portrait", 127): "Korean-Style Hand-Drawn Doodle Avatar",
    ("portrait", 128): "Playful Photo Doodle Interaction",
    ("ui", 122): "Frontend Backend Database SaaS Infographic",
    ("ui", 123): "Personal Image Analysis Card",
    ("ui", 132): "Million-Follower Challenge UI Design",
    ("comparison", 80): "Visual Brand Breakdown Diagram",
}

CATEGORY_MAP = {
    "Architecture & Spaces": "建筑与空间",
    "Brand & Logos": "品牌与 Logo",
    "Characters & People": "角色与人物",
    "Charts & Infographics": "图表与信息图",
    "Documents & Publishing": "文档与出版",
    "History & Classical Themes": "历史与古典主题",
    "Illustration & Art": "艺术与字体设计",
    "Other Use Cases": "其他创意案例",
    "Photography & Realism": "人像与真实摄影",
    "Posters & Typography": "商业海报与创意",
    "Products & E-commerce": "产品与电商",
    "Scenes & Storytelling": "游戏与场景设定",
    "UI & Interfaces": "UI 与社交媒体",
}
CATEGORY_EN_MAP = {zh: en for en, zh in CATEGORY_MAP.items()}
CATEGORY_EN_MAP.update({
    "UI 与社交媒体": "UI & Social Media",
    "人像与真实摄影": "Portraits & Real Photography",
    "艺术与字体设计": "Art & Typography",
    "商业海报与创意": "Commercial Posters & Creative",
    "其他创意案例": "Other Creative Cases",
    "游戏与场景设定": "Games & Scene Design",
    "角色与人物": "Characters & People",
    "品牌与 Logo": "Brand & Logo",
    "建筑与空间": "Architecture & Spaces",
    "图表与信息图": "Charts & Infographics",
    "产品与电商": "Products & E-commerce",
    "历史与古典主题": "History & Classical Themes",
    "文档与出版": "Documents & Publishing",
})

STATUS_RE = re.compile(r"/status/(\d+)")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
HEADING_RE = re.compile(r"^### Case .*?\[(?P<title>.*?)\]\((?P<url>https?://[^)]+)\).*$", re.M)
IMG_RE = re.compile(r"<img\s+[^>]*src=[\"'](?P<src>[^\"']+)[\"']", re.I)
PROMPT_RE = re.compile(r"\*\*(?:Prompt|提示词)[^*]*[:：]?\*\*[:：]?\s*\n\s*```\s*\n?(?P<prompt>.*?)\n?```", re.S)
CASE_HEADING_RE = re.compile(r"^### Case\s+(?P<num>\d+):\s+(?P<title>.+?)\s*$", re.M)
LINKED_CASE_TITLE_RE = re.compile(r"^\[(?P<title>.*?)\]\((?P<url>https?://[^)]+)\)\s+\(by\s+(?P<author>.*?)\)\s*$")
SOURCE_RE = re.compile(r"\*\*Source\*\*:\s+\[?@?(?P<author>[^\]\n]+?)\]?\((?P<url>https?://[^)]+)\)")
USER_AGENT = "gpt-prompts-web-importer/1.0"


def norm_url(value: Any) -> str:
    return str(value or "").strip().replace("twitter.com/", "x.com/").rstrip("/")


def status_id_from_url(url: Any) -> str:
    match = STATUS_RE.search(norm_url(url))
    return match.group(1) if match else ""


def source_id(item: dict[str, Any]) -> str:
    for key in ("tweetUrl", "sourceUrl", "url", "githubUrl"):
        value = norm_url(item.get(key))
        match = STATUS_RE.search(value)
        if match:
            return "tweet:" + match.group(1)
    url = norm_url(item.get("tweetUrl") or item.get("sourceUrl") or item.get("url") or item.get("githubUrl"))
    return "url:" + url.lower() if url else ""


def norm_text(value: Any) -> str:
    lowered = str(value or "").lower()
    cleaned = re.sub(r"[^\w\u4e00-\u9fff]+", " ", lowered)
    return re.sub(r"\s+", " ", cleaned).strip()


def similarity(a: str, b: str, limit: int = 4000) -> float:
    return difflib.SequenceMatcher(None, a[:limit], b[:limit]).ratio()


def has_cjk(value: Any) -> bool:
    return bool(CJK_RE.search(str(value or "")))


def load_data_js(path: Path = DATA_PATH) -> list[dict[str, Any]]:
    raw = path.read_text(encoding="utf-8")
    start = raw.find(PREFIX)
    if start < 0:
        raise ValueError(f"{path} does not contain {PREFIX!r}")
    payload = raw[start + len(PREFIX):].strip().rstrip(";")
    return json.loads(payload)


def write_data_js(records: list[dict[str, Any]], path: Path = DATA_PATH) -> str:
    payload = json.dumps(records, ensure_ascii=False, separators=(",", ":"))
    content = (
        "// Generated by scripts/import_awesome_gpt_image_2.py.\n"
        "// Includes curated local records plus data derived from EvoLinkAI and freestylefly sources.\n"
        + PREFIX + payload + "\n"
    )
    path.write_text(content, encoding="utf-8")
    return content


def write_data_manifest(
    data_js_content: str,
    records_count: int,
    path: Path = DATA_MANIFEST_PATH,
) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "dataPath": "./data.js",
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "records": records_count,
        "version": hashlib.sha256(data_js_content.encode("utf-8")).hexdigest(),
    }
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def fetch_json(url: str) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def local_image_path(src: Any) -> str:
    src = str(src or "").strip()
    if not src:
        return ""
    if src.startswith(("http://", "https://")):
        return src
    src = src.replace("./", "").lstrip("/")
    return src if src.startswith("repo/") else "repo/" + src


def clean_author_label(label: Any) -> str:
    label = re.sub(r"\]\(.*?\)", "", str(label or "")).strip()
    label = label.strip("[]() ")
    if label.startswith("@"):
        label = label[1:]
    match = re.search(r"@?([A-Za-z0-9_][\w.-]*)", label)
    return match.group(1) if match else label or EVOLINK_REPO


def evolink_image_path(src: Any) -> str:
    image = str(src or "").strip()
    if not image:
        return ""
    if image.startswith(EVOLINK_RAW_BASE):
        image = image.removeprefix(EVOLINK_RAW_BASE)
    elif image.startswith(("http://", "https://")):
        return image
    image = image.replace("../", "").replace("./", "").lstrip("/")
    return image if image.startswith("repo/") else f"repo/{image}"


def github_case_url(slug: str, case_num: int) -> str:
    return f"{EVOLINK_GITHUB_BASE}/blob/main/cases/{slug}.md#case-{case_num}"


def parse_evolink_case_file(path: Path, slug: str) -> dict[tuple[str, int], dict[str, Any]]:
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    matches = list(CASE_HEADING_RE.finditer(text))
    cases: dict[tuple[str, int], dict[str, Any]] = {}
    for index, match in enumerate(matches):
        case_num = int(match.group("num"))
        heading = match.group("title").strip()
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section = text[start:end]

        title = heading
        source_url = ""
        author = EVOLINK_REPO
        linked = LINKED_CASE_TITLE_RE.match(heading)
        if linked:
            title = linked.group("title").strip()
            source_url = linked.group("url").strip()
            author = clean_author_label(linked.group("author"))

        source_match = SOURCE_RE.search(section)
        if source_match:
            source_url = source_url or source_match.group("url").strip()
            author = clean_author_label(source_match.group("author"))

        image_match = IMG_RE.search(section)
        prompt_match = PROMPT_RE.search(section)
        cases[(slug, case_num)] = {
            "caseNum": case_num,
            "title": title,
            "author": author,
            "tweetUrl": norm_url(source_url),
            "image": evolink_image_path(image_match.group("src")) if image_match else "",
            "prompt": prompt_match.group("prompt").strip() if prompt_match else "",
            "githubUrl": github_case_url(slug, case_num),
            "sourceRepo": EVOLINK_REPO,
            "sourceCaseId": f"{slug}-{case_num}",
            "sourceCategorySlug": slug,
        }
    return cases


def make_evolink_entry(record: dict[str, Any], title_zh: str, title_en: str, category: str, category_en: str) -> dict[str, Any]:
    status_id = status_id_from_url(record.get("tweetUrl"))
    case_num = int(record["caseNum"])
    slug = str(record["sourceCategorySlug"])
    entry: dict[str, Any] = {
        "id": status_id or f"evolink-{slug}-case-{case_num}",
        "caseNum": case_num,
        "category": category,
        "categoryEn": category_en,
        "title": title_zh or title_en or str(record.get("title") or f"EvoLinkAI Case {case_num}"),
        "titleEn": title_en or title_zh or str(record.get("title") or f"EvoLinkAI Case {case_num}"),
        "author": record.get("author") or EVOLINK_REPO,
        "tweetUrl": record.get("tweetUrl") or record.get("githubUrl"),
        "image": record.get("image") or "",
        "prompt": record.get("prompt") or "",
        "sourceRepo": EVOLINK_REPO,
        "sourceCaseId": record.get("sourceCaseId"),
        "sourceCategorySlug": slug,
        "githubUrl": record.get("githubUrl"),
    }
    return entry


def build_evolink_cases(source_dir: Path = EVOLINK_SNAPSHOT_PATH) -> list[dict[str, Any]]:
    case_dir = source_dir / "cases"
    incoming: list[dict[str, Any]] = []
    for slug, (category, category_en) in EVOLINK_CASE_FILES.items():
        english_cases = parse_evolink_case_file(case_dir / f"{slug}.md", slug)
        zh_cases = parse_evolink_case_file(case_dir / f"{slug}_zh-CN.md", slug)
        for key, record in english_cases.items():
            zh_title = str(zh_cases.get(key, {}).get("title") or "").strip()
            en_title = str(record.get("title") or "").strip()
            title_zh = zh_title if has_cjk(zh_title) else en_title
            title_en = TITLE_EN_OVERRIDES.get(key) or en_title or title_zh
            incoming.append(make_evolink_entry(record, title_zh, title_en, category, category_en))
    return incoming


def sync_evolink_snapshot(source_dir: Path, target_dir: Path = EVOLINK_SNAPSHOT_PATH) -> None:
    if not source_dir.exists():
        raise ValueError(f"EvoLinkAI source directory does not exist: {source_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)
    for child in source_dir.iterdir():
        if child.name == ".git":
            continue
        target = target_dir / child.name
        if child.is_dir():
            shutil.copytree(child, target, dirs_exist_ok=True)
        else:
            shutil.copy2(child, target)


def build_readme_index(source_dir: Path = EVOLINK_SNAPSHOT_PATH) -> dict[str, dict[str, str]]:
    by_status: dict[str, dict[str, str]] = {}
    for item in build_evolink_cases(source_dir):
        status_id = status_id_from_url(item.get("tweetUrl"))
        if status_id:
            by_status[status_id] = {
                "title": str(item.get("title") or ""),
                "prompt": str(item.get("prompt") or ""),
                "image": str(item.get("image") or ""),
            }

    readme_path = source_dir / "README.md"
    if not readme_path.exists():
        return by_status
    text = readme_path.read_text(encoding="utf-8")
    matches = list(HEADING_RE.finditer(text))
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        section = text[start:end]
        status_id = status_id_from_url(match.group("url"))
        if not status_id:
            continue
        prompt_match = PROMPT_RE.search(section)
        img_match = IMG_RE.search(section)
        by_status.setdefault(status_id, {
            "title": match.group("title").strip(),
            "prompt": prompt_match.group("prompt").strip() if prompt_match else "",
            "image": local_image_path(img_match.group("src")) if img_match else "",
        })
    return by_status


def build_raw_tweet_index() -> dict[str, dict[str, str]]:
    if not RAW_TWEETS_PATH.exists():
        return {}
    records = json.loads(RAW_TWEETS_PATH.read_text(encoding="utf-8"))
    by_id: dict[str, dict[str, str]] = {}
    for record in records:
        status_id = str(record.get("id") or "")
        image = ""
        for media_item in record.get("media") or []:
            if media_item.get("type") == "photo" and media_item.get("url"):
                image = str(media_item["url"])
                break
        by_id[status_id] = {"prompt": str(record.get("text") or "").strip(), "image": image}
    return by_id


def normalize_author(label: Any) -> str:
    return clean_author_label(label) or UPSTREAM_REPO


def upstream_raw_image_url(external_image: Any) -> str:
    image = str(external_image or "").strip()
    if image.startswith(("http://", "https://")):
        return image
    return UPSTREAM_DATA_RAW_BASE + image.lstrip("/")


def extension_from_url(url: str, default: str = ".jpg") -> str:
    suffix = Path(url.split("?", 1)[0]).suffix.lower()
    if suffix in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg"}:
        return suffix
    return default


def mirror_path_for_url(url: str, fallback_name: str) -> str:
    if "raw.githubusercontent.com/freestylefly/awesome-gpt-image-2/" in url:
        name = Path(url.split("?", 1)[0]).name or fallback_name
        return f"repo/images/awesome_gpt_image_2/{name}"
    ext = extension_from_url(url)
    return f"repo/images/external_sources/{fallback_name}{ext}"


def download_to(url: str, relative_path: str, overwrite: bool = False) -> bool:
    target = ROOT / relative_path
    if target.exists() and not overwrite:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        target.write_bytes(response.read())
    return True


def mirror_record_image(item: dict[str, Any], overwrite: bool = False) -> bool:
    image = str(item.get("image") or "")
    if not image.startswith(("http://", "https://")):
        return False
    fallback_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(item.get("id") or "image"))
    relative_path = mirror_path_for_url(image, fallback_name)
    try:
        download_to(image, relative_path, overwrite=overwrite)
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"Warning: unable to mirror {image}: {exc}", file=sys.stderr)
        return False
    item["image"] = relative_path
    return True


def make_external_entry(item: dict[str, Any]) -> dict[str, Any]:
    case_id = int(item["id"])
    category_name = str(item.get("category") or "")
    title = str(item.get("title") or item.get("imageAlt") or f"Awesome GPT-Image-2 Case {case_id}").strip()
    entry: dict[str, Any] = {
        "id": f"awesome-gpt-image-2-case-{case_id}",
        "caseNum": case_id,
        "category": CATEGORY_MAP.get(category_name, category_name or "其他创意案例"),
        "categoryEn": category_name or CATEGORY_EN_MAP.get("其他创意案例", "Other Creative Cases"),
        "title": title,
        "titleEn": title,
        "author": normalize_author(item.get("sourceLabel")),
        "tweetUrl": norm_url(item.get("sourceUrl") or item.get("githubUrl")),
        "image": upstream_raw_image_url(item.get("image")),
        "prompt": str(item.get("prompt") or item.get("promptPreview") or "").strip(),
        "sourceRepo": UPSTREAM_REPO,
        "sourceCaseId": case_id,
    }
    if item.get("styles"):
        entry["styles"] = item["styles"]
    if item.get("scenes"):
        entry["scenes"] = item["scenes"]
    if item.get("githubUrl"):
        entry["githubUrl"] = item["githubUrl"]
    return entry


def enrich_existing(local_item: dict[str, Any], external_item: dict[str, Any]) -> bool:
    changed = False
    ext_prompt = str(external_item.get("prompt") or "").strip()
    local_prompt = str(local_item.get("prompt") or "").strip()
    if ext_prompt and (not local_prompt or len(ext_prompt) > len(local_prompt) * 1.15):
        local_item["prompt"] = ext_prompt
        changed = True
    ext_title = str(external_item.get("title") or "").strip()
    current_title = str(local_item.get("title") or "").strip()
    if ext_title and has_cjk(ext_title) and current_title and not has_cjk(current_title):
        local_item.setdefault("titleEn", current_title)
        local_item["title"] = ext_title
        changed = True
    elif ext_title and not current_title:
        local_item["title"] = ext_title
        changed = True
    category = str(local_item.get("category") or "")
    category_en = CATEGORY_EN_MAP.get(category)
    if category_en and local_item.get("categoryEn") != category_en:
        local_item["categoryEn"] = category_en
        changed = True
    if current_title and not local_item.get("titleEn") and not has_cjk(current_title):
        local_item["titleEn"] = current_title
        changed = True
    for key in ("styles", "scenes"):
        if external_item.get(key) and key not in local_item:
            local_item[key] = external_item[key]
            changed = True
    if external_item.get("githubUrl") and "githubUrl" not in local_item:
        local_item["githubUrl"] = external_item["githubUrl"]
        changed = True
    if "sourceRepo" not in local_item:
        local_item["sourceRepo"] = UPSTREAM_REPO
        changed = True
    if "sourceCaseId" not in local_item:
        local_item["sourceCaseId"] = int(external_item["id"])
        changed = True
    return changed


def normalize_localized_metadata(records: list[dict[str, Any]]) -> dict[str, int]:
    category_en_added = 0
    title_en_added = 0
    for item in records:
        category = str(item.get("category") or "")
        category_en = CATEGORY_EN_MAP.get(category)
        if category_en and item.get("categoryEn") != category_en:
            item["categoryEn"] = category_en
            category_en_added += 1
        title = str(item.get("title") or "").strip()
        if title and not str(item.get("titleEn") or "").strip():
            item["titleEn"] = title
            title_en_added += 1
    return {"category_en_added": category_en_added, "title_en_added": title_en_added}


def repair_existing(records: list[dict[str, Any]], source_dir: Path = EVOLINK_SNAPSHOT_PATH) -> dict[str, int]:
    readme_index = build_readme_index(source_dir)
    raw_tweet_index = build_raw_tweet_index()
    repaired_prompts = 0
    repaired_images = 0
    for item in records:
        status_id = status_id_from_url(item.get("tweetUrl"))
        readme_record = readme_index.get(status_id, {})
        raw_record = raw_tweet_index.get(status_id, {})
        if not str(item.get("prompt") or "").strip():
            prompt = readme_record.get("prompt") or raw_record.get("prompt")
            if prompt:
                item["prompt"] = prompt
                repaired_prompts += 1
        if not str(item.get("image") or "").strip():
            image = readme_record.get("image") or raw_record.get("image")
            if image:
                item["image"] = image
                repaired_images += 1
    return {"repaired_existing_prompts": repaired_prompts, "repaired_existing_images": repaired_images}


def source_ids_for_item(item: dict[str, Any]) -> set[str]:
    ids = {source_id(item)}
    for alternate in item.get("alternateSources") or []:
        if isinstance(alternate, dict):
            ids.add(source_id(alternate))
    return {item_id for item_id in ids if item_id}


def prompt_norms_for_item(item: dict[str, Any]) -> set[str]:
    prompts = {norm_text(item.get("prompt"))}
    for alternate in item.get("alternateSources") or []:
        if isinstance(alternate, dict):
            prompts.add(norm_text(alternate.get("prompt")))
    return {prompt for prompt in prompts if prompt}


def merge_records(existing: list[dict[str, Any]], external_cases: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    merged = [dict(item) for item in existing]
    source_index: dict[str, list[int]] = {}
    prompt_index: dict[str, int] = {}
    for index, item in enumerate(merged):
        for source in source_ids_for_item(item):
            source_index.setdefault(source, []).append(index)
        for prompt_norm in prompt_norms_for_item(item):
            prompt_index.setdefault(prompt_norm, index)

    summary = {
        "external_cases": len(external_cases),
        "added": 0,
        "enriched_existing": 0,
        "exact_prompt_duplicates": 0,
        "similar_source_duplicates": 0,
        "same_source_distinct_kept": 0,
        "skipped_empty_prompt": 0,
    }

    for external_item in external_cases:
        ext_prompt = str(external_item.get("prompt") or "").strip()
        if not ext_prompt:
            summary["skipped_empty_prompt"] += 1
            continue
        ext_prompt_norm = norm_text(ext_prompt)
        target_index = prompt_index.get(ext_prompt_norm)
        if target_index is not None:
            summary["exact_prompt_duplicates"] += 1
        else:
            ext_source = source_id(external_item)
            candidates = source_index.get(ext_source, []) if ext_source else []
            best: tuple[float, int, float, float] | None = None
            for candidate_index in candidates:
                candidate = merged[candidate_index]
                prompt_ratio = similarity(ext_prompt_norm, norm_text(candidate.get("prompt"))) if ext_prompt_norm else 0
                title_ratio = similarity(norm_text(external_item.get("title")), norm_text(candidate.get("title")), 1000)
                score = max(prompt_ratio, title_ratio)
                row = (score, candidate_index, prompt_ratio, title_ratio)
                if best is None or row[0] > best[0]:
                    best = row
            if best and (best[2] >= 0.82 or best[3] >= 0.94):
                target_index = best[1]
                summary["similar_source_duplicates"] += 1
            elif candidates:
                summary["same_source_distinct_kept"] += 1
        if target_index is not None:
            if enrich_existing(merged[target_index], external_item):
                summary["enriched_existing"] += 1
            continue
        entry = make_external_entry(external_item)
        merged.append(entry)
        new_index = len(merged) - 1
        for source in source_ids_for_item(entry):
            source_index.setdefault(source, []).append(new_index)
        for prompt_norm in prompt_norms_for_item(entry):
            prompt_index.setdefault(prompt_norm, new_index)
        summary["added"] += 1
    return merged, summary


def enrich_prepared_existing(local_item: dict[str, Any], incoming_item: dict[str, Any]) -> bool:
    changed = False
    incoming_repo = str(incoming_item.get("sourceRepo") or "")
    local_repo = str(local_item.get("sourceRepo") or "")
    same_primary_source = not local_repo or local_repo == incoming_repo
    same_source_ref = bool(source_id(local_item) and source_id(local_item) == source_id(incoming_item))

    ext_prompt = str(incoming_item.get("prompt") or "").strip()
    local_prompt = str(local_item.get("prompt") or "").strip()
    if ext_prompt and (
        not local_prompt
        or len(ext_prompt) > len(local_prompt) * 1.15
        or (same_primary_source and same_source_ref and ext_prompt != local_prompt)
    ):
        local_item["prompt"] = ext_prompt
        changed = True

    ext_image = str(incoming_item.get("image") or "").strip()
    local_image = str(local_item.get("image") or "").strip()
    if ext_image and (not local_image or (same_primary_source and same_source_ref and ext_image != local_image)):
        local_item["image"] = ext_image
        changed = True

    ext_title = str(incoming_item.get("title") or "").strip()
    ext_title_en = str(incoming_item.get("titleEn") or "").strip()
    current_title = str(local_item.get("title") or "").strip()
    if ext_title_en and local_item.get("titleEn") != ext_title_en:
        local_item["titleEn"] = ext_title_en
        changed = True
    if ext_title and (not current_title or has_cjk(ext_title) or (same_primary_source and current_title == str(local_item.get("titleEn") or ""))):
        local_item["title"] = ext_title
        changed = True

    if same_primary_source:
        for key in ("category", "categoryEn", "sourceCategorySlug"):
            if incoming_item.get(key) and local_item.get(key) != incoming_item[key]:
                local_item[key] = incoming_item[key]
                changed = True
        if incoming_item.get("githubUrl") and local_item.get("githubUrl") != incoming_item["githubUrl"]:
            local_item["githubUrl"] = incoming_item["githubUrl"]
            changed = True
        if incoming_repo and local_item.get("sourceRepo") != incoming_repo:
            local_item["sourceRepo"] = incoming_repo
            changed = True
        if incoming_item.get("sourceCaseId") and local_item.get("sourceCaseId") != incoming_item["sourceCaseId"]:
            local_item["sourceCaseId"] = incoming_item["sourceCaseId"]
            changed = True
    elif incoming_repo == EVOLINK_REPO:
        if incoming_item.get("sourceCaseId") and local_item.get("evolinkSourceCaseId") != incoming_item["sourceCaseId"]:
            local_item["evolinkSourceCaseId"] = incoming_item["sourceCaseId"]
            changed = True
        if incoming_item.get("githubUrl") and local_item.get("evolinkGithubUrl") != incoming_item["githubUrl"]:
            local_item["evolinkGithubUrl"] = incoming_item["githubUrl"]
            changed = True

    return changed


def merge_prepared_records(existing: list[dict[str, Any]], incoming_cases: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    merged = [dict(item) for item in existing]
    source_index: dict[str, list[int]] = {}
    prompt_index: dict[str, int] = {}
    for index, item in enumerate(merged):
        for source in source_ids_for_item(item):
            source_index.setdefault(source, []).append(index)
        for prompt_norm in prompt_norms_for_item(item):
            prompt_index.setdefault(prompt_norm, index)

    summary = {
        "incoming_cases": len(incoming_cases),
        "added": 0,
        "enriched_existing": 0,
        "exact_prompt_duplicates": 0,
        "similar_source_duplicates": 0,
        "same_source_distinct_kept": 0,
        "skipped_empty_prompt": 0,
    }

    for incoming_item in incoming_cases:
        ext_prompt = str(incoming_item.get("prompt") or "").strip()
        if not ext_prompt:
            summary["skipped_empty_prompt"] += 1
            continue
        ext_prompt_norm = norm_text(ext_prompt)
        target_index = prompt_index.get(ext_prompt_norm)
        if target_index is not None:
            summary["exact_prompt_duplicates"] += 1
        else:
            ext_source = source_id(incoming_item)
            candidates = source_index.get(ext_source, []) if ext_source else []
            best: tuple[float, int, float, float] | None = None
            for candidate_index in candidates:
                candidate = merged[candidate_index]
                prompt_ratio = similarity(ext_prompt_norm, norm_text(candidate.get("prompt"))) if ext_prompt_norm else 0
                title_ratio = max(
                    similarity(norm_text(incoming_item.get("title")), norm_text(candidate.get("title")), 1000),
                    similarity(norm_text(incoming_item.get("titleEn")), norm_text(candidate.get("titleEn")), 1000),
                )
                score = max(prompt_ratio, title_ratio)
                row = (score, candidate_index, prompt_ratio, title_ratio)
                if best is None or row[0] > best[0]:
                    best = row
            if best and (best[2] >= 0.82 or best[3] >= 0.94):
                target_index = best[1]
                summary["similar_source_duplicates"] += 1
            elif candidates:
                summary["same_source_distinct_kept"] += 1

        if target_index is not None:
            if enrich_prepared_existing(merged[target_index], incoming_item):
                summary["enriched_existing"] += 1
                for source in source_ids_for_item(merged[target_index]):
                    source_index.setdefault(source, []).append(target_index)
                for prompt_norm in prompt_norms_for_item(merged[target_index]):
                    prompt_index.setdefault(prompt_norm, target_index)
            continue

        merged.append(dict(incoming_item))
        new_index = len(merged) - 1
        for source in source_ids_for_item(incoming_item):
            source_index.setdefault(source, []).append(new_index)
        for prompt_norm in prompt_norms_for_item(incoming_item):
            prompt_index.setdefault(prompt_norm, new_index)
        summary["added"] += 1
    return merged, summary


def source_snapshot(item: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "id",
        "caseNum",
        "category",
        "categoryEn",
        "title",
        "titleEn",
        "author",
        "tweetUrl",
        "image",
        "prompt",
        "sourceRepo",
        "sourceCaseId",
        "sourceCategorySlug",
        "githubUrl",
    )
    return {key: item[key] for key in keys if item.get(key)}


def append_alternate_source(target: dict[str, Any], source: dict[str, Any]) -> None:
    snapshot = source_snapshot(source)
    if not snapshot:
        return
    alternates = target.setdefault("alternateSources", [])
    marker = (snapshot.get("tweetUrl"), snapshot.get("sourceRepo"), snapshot.get("sourceCaseId"))
    for existing in alternates:
        existing_marker = (existing.get("tweetUrl"), existing.get("sourceRepo"), existing.get("sourceCaseId"))
        if existing_marker == marker:
            return
    alternates.append(snapshot)


def record_quality_score(item: dict[str, Any]) -> tuple[int, int, int, int, int, int]:
    source_repo = item.get("sourceRepo")
    source_priority = 0
    if source_repo == EVOLINK_REPO:
        source_priority = 3
    elif source_repo == UPSTREAM_REPO:
        source_priority = 2
    elif source_repo:
        source_priority = 1
    return (
        source_priority,
        1 if item.get("sourceRepo") else 0,
        1 if item.get("githubUrl") else 0,
        1 if item.get("titleEn") else 0,
        1 if has_cjk(item.get("title")) else 0,
        len(str(item.get("prompt") or "")),
    )


def dedupe_exact_prompt_records(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    merged: list[dict[str, Any]] = []
    prompt_index: dict[str, int] = {}
    collapsed = 0
    for item in records:
        prompt_norm = norm_text(item.get("prompt"))
        if not prompt_norm:
            merged.append(item)
            continue
        existing_index = prompt_index.get(prompt_norm)
        if existing_index is None:
            prompt_index[prompt_norm] = len(merged)
            merged.append(item)
            continue

        collapsed += 1
        existing = merged[existing_index]
        if record_quality_score(item) > record_quality_score(existing):
            append_alternate_source(item, existing)
            for alternate in existing.get("alternateSources", []):
                append_alternate_source(item, alternate)
            merged[existing_index] = item
        else:
            append_alternate_source(existing, item)
            for alternate in item.get("alternateSources", []):
                append_alternate_source(existing, alternate)

    return merged, {"exact_prompt_duplicates_collapsed": collapsed}


def image_identity(item: dict[str, Any]) -> str:
    image = str(item.get("image") or "").strip()
    if not image:
        return ""
    if image.startswith(("http://", "https://")):
        fallback_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(item.get("id") or "image"))
        path = ROOT / mirror_path_for_url(image, fallback_name)
        if path.exists() and path.is_file():
            return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
        return "url:" + norm_url(image).lower()
    path = ROOT / image
    if not path.exists() or not path.is_file():
        return "missing:" + image
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def local_image_file_for_item(item: dict[str, Any]) -> Path | None:
    image = str(item.get("image") or "").strip()
    if not image:
        return None
    if image.startswith(("http://", "https://")):
        fallback_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(item.get("id") or "image"))
        path = ROOT / mirror_path_for_url(image, fallback_name)
    else:
        path = ROOT / image
    return path if path.exists() and path.is_file() else None


def dedupe_duplicate_image_records(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    merged: list[dict[str, Any]] = []
    image_index: dict[str, int] = {}
    collapsed = 0
    groups = 0
    collapsed_identities: set[str] = set()
    for item in records:
        identity = image_identity(item)
        if not identity:
            merged.append(item)
            continue
        existing_index = image_index.get(identity)
        if existing_index is None:
            image_index[identity] = len(merged)
            merged.append(item)
            continue

        collapsed += 1
        if identity not in collapsed_identities:
            collapsed_identities.add(identity)
            groups += 1
        existing = merged[existing_index]
        if record_quality_score(item) > record_quality_score(existing):
            append_alternate_source(item, existing)
            for alternate in existing.get("alternateSources", []):
                append_alternate_source(item, alternate)
            merged[existing_index] = item
        else:
            append_alternate_source(existing, item)
            for alternate in item.get("alternateSources", []):
                append_alternate_source(existing, alternate)

    return merged, {
        "duplicate_image_groups_collapsed": groups,
        "duplicate_image_records_collapsed": collapsed,
    }


def visual_fingerprint(path: Path) -> tuple[str, bytes] | None:
    try:
        from PIL import Image
    except ImportError:
        return None

    with Image.open(path) as image:
        gray = image.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        get_pixels = getattr(gray, "get_flattened_data", gray.getdata)
        pixels = list(get_pixels())
        bits = []
        for y in range(8):
            row = pixels[y * 9 : (y + 1) * 9]
            for x in range(8):
                bits.append(1 if row[x] > row[x + 1] else 0)
        value = 0
        for bit in bits:
            value = (value << 1) | bit
        thumb = image.convert("RGB").resize((128, 128), Image.Resampling.LANCZOS).tobytes()
    return f"{value:016x}", thumb


def thumbnail_rms(a: bytes, b: bytes) -> float:
    if len(a) != len(b) or not a:
        return float("inf")
    total = 0
    for left, right in zip(a, b):
        diff = left - right
        total += diff * diff
    return (total / len(a)) ** 0.5


def hamming_distance_hex(a: str, b: str) -> int:
    return (int(a, 16) ^ int(b, 16)).bit_count()


def dedupe_perceptual_image_records(
    records: list[dict[str, Any]],
    rms_threshold: float = 4.0,
    max_hash_distance: int = 3,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    merged: list[dict[str, Any]] = []
    visual_index: dict[str, list[tuple[int, bytes]]] = {}
    fingerprint_cache: dict[Path, tuple[str, bytes] | None] = {}
    collapsed = 0
    groups = 0
    grouped_keys: set[str] = set()

    for item in records:
        path = local_image_file_for_item(item)
        fingerprint = None
        if path:
            fingerprint = fingerprint_cache.setdefault(path, visual_fingerprint(path))
        if fingerprint is None:
            merged.append(item)
            continue

        visual_hash, thumb = fingerprint
        target_index = None
        target_visual_hash = visual_hash
        for candidate_hash, candidates in visual_index.items():
            if hamming_distance_hex(visual_hash, candidate_hash) > max_hash_distance:
                continue
            for candidate_index, candidate_thumb in candidates:
                if thumbnail_rms(thumb, candidate_thumb) <= rms_threshold:
                    target_index = candidate_index
                    target_visual_hash = candidate_hash
                    break
            if target_index is not None:
                break

        if target_index is None:
            visual_index.setdefault(visual_hash, []).append((len(merged), thumb))
            merged.append(item)
            continue

        collapsed += 1
        if visual_hash not in grouped_keys:
            grouped_keys.add(visual_hash)
            groups += 1
        existing = merged[target_index]
        if record_quality_score(item) > record_quality_score(existing):
            append_alternate_source(item, existing)
            for alternate in existing.get("alternateSources", []):
                append_alternate_source(item, alternate)
            merged[target_index] = item
            visual_index[target_visual_hash] = [
                (target_index if index == target_index else index, thumb if index == target_index else candidate_thumb)
                for index, candidate_thumb in visual_index.get(target_visual_hash, [])
            ]
        else:
            append_alternate_source(existing, item)
            for alternate in item.get("alternateSources", []):
                append_alternate_source(existing, alternate)

    return merged, {
        "perceptual_image_groups_collapsed": groups,
        "perceptual_image_records_collapsed": collapsed,
    }


def uniquify_ids(records: list[dict[str, Any]]) -> None:
    seen: set[str] = set()
    for item in records:
        item["id"] = str(item["id"])
        original = item["id"]
        if original not in seen:
            seen.add(original)
            continue
        suffix = 2
        while f"{original}-{suffix}" in seen:
            suffix += 1
        item["id"] = f"{original}-{suffix}"
        seen.add(item["id"])


def validate(records: list[dict[str, Any]]) -> None:
    required = ["id", "caseNum", "category", "title", "author", "tweetUrl", "image", "prompt"]
    missing = [(item.get("id"), key) for item in records for key in required if key not in item or item[key] in ("", None)]
    if missing:
        raise ValueError(f"Missing required fields: {missing[:20]!r}")
    ids = [item["id"] for item in records]
    if len(ids) != len(set(ids)):
        raise ValueError("IDs are not unique")
    local_missing = []
    for item in records:
        image = str(item["image"])
        if not image.startswith(("http://", "https://")) and not (ROOT / image).exists():
            local_missing.append((item["id"], image))
    if local_missing:
        raise ValueError(f"Missing local images: {local_missing[:20]!r}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evolink-source-dir", type=Path, default=EVOLINK_SNAPSHOT_PATH, help="Path to an EvoLinkAI checkout or the bundled repo snapshot.")
    parser.add_argument("--sync-evolink-snapshot", action="store_true", help="Copy --evolink-source-dir into ./repo before parsing, preserving local-only files.")
    parser.add_argument("--download-images", action="store_true", help="Mirror remote images into repo/images and rewrite image paths to local files.")
    parser.add_argument("--overwrite-images", action="store_true", help="Re-download mirrored images even if local files already exist.")
    args = parser.parse_args()

    evolink_source_dir = args.evolink_source_dir.resolve()
    if args.sync_evolink_snapshot:
        sync_evolink_snapshot(evolink_source_dir)
        evolink_source_dir = EVOLINK_SNAPSHOT_PATH

    local = load_data_js()
    metadata_summary = normalize_localized_metadata(local)
    repair_summary = repair_existing(local, evolink_source_dir)
    evolink_cases = build_evolink_cases(evolink_source_dir)
    merged, evolink_merge_summary = merge_prepared_records(local, evolink_cases)

    external_doc = fetch_json(UPSTREAM_CASES_URL)
    external_cases = external_doc["cases"]
    merged, freestylefly_merge_summary = merge_records(merged, external_cases)
    merged, dedupe_summary = dedupe_exact_prompt_records(merged)
    merged, image_dedupe_summary = dedupe_duplicate_image_records(merged)
    merged, perceptual_image_dedupe_summary = dedupe_perceptual_image_records(merged)
    post_merge_metadata_summary = normalize_localized_metadata(merged)
    uniquify_ids(merged)

    mirrored_images = 0
    if args.download_images:
        for item in merged:
            if mirror_record_image(item, overwrite=args.overwrite_images):
                mirrored_images += 1

    validate(merged)
    data_js_content = write_data_js(merged)
    data_manifest = write_data_manifest(data_js_content, records_count=len(merged))

    category_counts: dict[str, int] = {}
    for item in merged:
        category_counts[item["category"]] = category_counts.get(item["category"], 0) + 1
    summary = {
        "existing_before": len(local),
        "evolink_source_dir": str(evolink_source_dir),
        **metadata_summary,
        **repair_summary,
        "evolink_merge": evolink_merge_summary,
        "freestylefly_merge": freestylefly_merge_summary,
        **dedupe_summary,
        **image_dedupe_summary,
        **perceptual_image_dedupe_summary,
        "post_merge_category_en_added": post_merge_metadata_summary["category_en_added"],
        "post_merge_title_en_added": post_merge_metadata_summary["title_en_added"],
        "mirrored_images": mirrored_images,
        "data_cache_version": data_manifest["version"],
        "data_manifest": str(DATA_MANIFEST_PATH.relative_to(ROOT)),
        "final_count": len(merged),
        "unique_ids": len({item["id"] for item in merged}),
        "categories": category_counts,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
