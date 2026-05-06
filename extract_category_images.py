import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote
from urllib.parse import urlparse

import django


INPUT_HTML = Path("temp.html")
OUTPUT_JSON = Path("category_images_map.json")
BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR / "backend"

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

django.setup()

from core.models import Category  # noqa: E402


def decode_js_string(value: str) -> str:
    # Convert escaped sequences like \u002F into plain text.
    try:
        return value.encode("utf-8").decode("unicode_escape")
    except UnicodeDecodeError:
        return value


def normalize_url(url: str) -> str:
    value = decode_js_string((url or "").strip())
    value = value.replace("\\/", "/")
    if value.startswith("https://www.myntra.com"):
        value = value.replace("https://www.myntra.com", "", 1)
    if value.startswith("http://www.myntra.com"):
        value = value.replace("http://www.myntra.com", "", 1)
    return unquote(value)


def url_path(url: str) -> str:
    value = normalize_url(url)
    if value.startswith("/"):
        return value.split("?", 1)[0]
    parsed = urlparse(value)
    return parsed.path or value.split("?", 1)[0]


def extract_navigation_tree(html: str):
    match = re.search(
        r"window\.__myx_navigationData__\s*=\s*(\{.*?\});\s*window\.__myx_instrumentation_env",
        html,
        re.DOTALL,
    )
    if not match:
        return {}

    navigation_obj = json.loads(match.group(1))
    by_url = {}

    def walk(nodes):
        for node in nodes:
            props = node.get("props", {})
            title = (props.get("title") or "").strip()
            url = normalize_url(props.get("url") or "")
            if title and url:
                by_url[url] = title
            walk(node.get("children") or [])

    walk(navigation_obj.get("children") or [])
    return by_url


def extract_link_image_pairs(html: str):
    # We look for objects containing both link/url and image fields inside __myx payload.
    myx_match = re.search(
        r"window\.__myx\s*=\s*(\{.*?\})\s*;\s*window\.__myx_navigationData__",
        html,
        re.DOTALL,
    )
    if not myx_match:
        return {}

    myx_blob = myx_match.group(1)
    pattern = re.compile(
        r'"(?:link|url|href)"\s*:\s*"(?P<link>[^"]+?)"'
        r'[\s\S]{0,1400}?'
        r'"(?:image|imageUrl|src|imageSrc|webpImageUrl)"\s*:\s*"(?P<image>https?:[^"]+?)"',
        re.DOTALL,
    )

    pairs = {}
    for hit in pattern.finditer(myx_blob):
        link = normalize_url(hit.group("link"))
        image = decode_js_string(hit.group("image")).replace("\\/", "/")
        if link and image and link not in pairs:
            pairs[link] = image
    return pairs


def build_image_lookup(rows: list[dict]) -> tuple[dict[str, str], dict[str, str]]:
    image_by_url = {}
    image_by_path = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        url = normalize_url(row.get("url", ""))
        image = (row.get("image", "") or "").strip()
        if not url or not image:
            continue
        image_by_url[url] = image
        path = url_path(url)
        if path and path not in image_by_path:
            image_by_path[path] = image
    return image_by_url, image_by_path


def sync_category_images_to_db(rows: list[dict]) -> tuple[int, int, int]:
    image_by_url, image_by_path = build_image_lookup(rows)

    updated = 0
    matched = 0
    categories = Category.objects.all()
    total = categories.count()

    for category in categories:
        category_url = normalize_url(category.source_url)
        image = ""
        if category_url:
            image = image_by_url.get(category_url, "")
            if not image:
                image = image_by_path.get(url_path(category_url), "")

        if image:
            matched += 1
        if category.image_url != image:
            category.image_url = image
            category.save(update_fields=["image_url", "updated_at"])
            updated += 1

    return total, matched, updated


def main():
    if not INPUT_HTML.exists():
        raise FileNotFoundError(f"{INPUT_HTML} not found")

    html = INPUT_HTML.read_text(encoding="utf-8")
    nav_by_url = extract_navigation_tree(html)
    image_by_url = extract_link_image_pairs(html)
    image_by_path = {}
    for raw_url, image in image_by_url.items():
        path = url_path(raw_url)
        if path and path not in image_by_path:
            image_by_path[path] = image

    merged = []
    for url, title in sorted(nav_by_url.items(), key=lambda item: item[1].lower()):
        image = image_by_url.get(url, "")
        if not image:
            image = image_by_path.get(url_path(url), "")
        merged.append(
            {
                "title": title,
                "url": url,
                "image": image,
            }
        )

    OUTPUT_JSON.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(merged)} categories to {OUTPUT_JSON}")
    print(f"With images: {sum(1 for item in merged if item['image'])}")
    total, matched, updated = sync_category_images_to_db(merged)
    print(
        f"DB sync done. Processed categories: {total}, "
        f"matched images: {matched}, updated rows: {updated}"
    )


if __name__ == "__main__":
    main()
