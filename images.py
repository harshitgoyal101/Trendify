import re
import time
import io
import json
import os
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import django
import requests
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

# ----------------- Paths -----------------
BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR / "backend"
TREE_FILE = BASE_DIR / "tree.js"

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

django.setup()

from core.models import Category  # noqa: E402


def safe_name(name: str) -> str:
    return re.sub(r'[\\/*?:"<>|]+', "_", name).strip()


def fetch_image_urls(query: str, max_results: int) -> list[str]:
    from ddgs import DDGS

    with DDGS() as client:
        results = list(client.images(query, max_results=max_results))
    urls = []
    for r in results:
        url = r.get("image")
        if url:
            urls.append(url)
    return urls


TARGET_IMAGE_SIZE = (1080, 1080)
CATEGORY_IMAGE_ROOT = "categories"


def load_category_targets_from_tree(tree_file: Path) -> list[tuple[str, Path]]:
    if not tree_file.exists():
        raise FileNotFoundError(f"{tree_file} not found")

    data = json.loads(tree_file.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("tree.js must contain a JSON array")

    targets = []
    seen = set()

    def walk(node: dict, parent_parts: list[str]) -> None:
        slug = str(node.get("slug") or "").strip()
        if not slug:
            return

        safe_slug = safe_name(slug)
        children = [child for child in (node.get("children") or []) if isinstance(child, dict)]
        has_children = bool(children)

        if has_children:
            # Parent categories are represented as folders with an image inside.
            current_parts = [*parent_parts, safe_slug]
            out_file = Path(*current_parts) / "image.jpg"
        else:
            # Leaf categories stay as files under their parent folder.
            current_parts = parent_parts
            out_file = Path(*current_parts) / f"{safe_slug}.jpg"

        if slug not in seen:
            seen.add(slug)
            targets.append((slug, out_file))

        for child in children:
            walk(child, current_parts)

    for item in data:
        if isinstance(item, dict):
            walk(item, [])

    return targets


def process_and_save_image(content: bytes, out_path: Path) -> bool:
    try:
        with Image.open(io.BytesIO(content)) as image:
            # Normalize orientation using EXIF metadata before resizing.
            image = ImageOps.exif_transpose(image).convert("RGB")
            image = ImageOps.fit(
                image,
                TARGET_IMAGE_SIZE,
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            )
            image = image.filter(ImageFilter.UnsharpMask(radius=1.2, percent=140, threshold=3))
            image = ImageEnhance.Contrast(image).enhance(1.04)
            image.save(out_path, format="JPEG", quality=95, optimize=True, progressive=True)
        return True
    except Exception:
        return False


def download_file(url: str, out_path: Path, timeout: int = 20) -> bool:
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
        return process_and_save_image(resp.content, out_path)
    except Exception:
        return False


def download_for_category_slug(slug: str, out_file: Path, retries: int = 3) -> tuple[str, int]:
    """
    Returns: (slug, downloaded_count)
    Retries full workflow up to `retries`.
    """
    out_file.parent.mkdir(parents=True, exist_ok=True)

    for attempt in range(1, retries + 1):
        try:
            urls = fetch_image_urls(query=slug, max_results=3)
            if not urls:
                raise RuntimeError("No image URLs returned")

            downloaded = 0
            first_downloaded_path = None
            seen = set()

            for url in urls:
                if url in seen:
                    continue
                seen.add(url)

                ok = download_file(url, out_file)
                if not ok:
                    continue

                downloaded += 1
                if first_downloaded_path is None:
                    first_downloaded_path = out_file

                if downloaded >= 1:
                    break

            if downloaded == 0 or first_downloaded_path is None:
                raise RuntimeError("No images downloaded")

            print(f"[OK] {slug}: downloaded {downloaded}")
            return slug, downloaded

        except Exception as e:
            print(f"[WARN] {slug} attempt {attempt}/{retries} failed: {e}")
            if attempt < retries:
                time.sleep(2 * attempt)

    print(f"[FAIL] {slug}: failed after {retries} attempts")
    return slug, 0


def sync_category_image_urls_to_db(category_targets: list[tuple[str, Path]], output_root: Path) -> tuple[int, int]:
    path_by_slug = {
        slug: (output_root / relative_out_path).relative_to(BASE_DIR).as_posix()
        for slug, relative_out_path in category_targets
    }

    updated = 0
    missing_in_db = 0
    categories = Category.objects.filter(slug__in=path_by_slug.keys())
    for category in categories:
        new_path = path_by_slug.get(category.slug, "")
        if category.image_url != new_path:
            category.image_url = new_path
            category.save(update_fields=["image_url", "updated_at"])
            updated += 1

    missing_in_db = len(path_by_slug) - categories.count()
    return updated, missing_in_db


def main():
    output_root = BASE_DIR / "downloaded_images" / CATEGORY_IMAGE_ROOT
    output_root.mkdir(parents=True, exist_ok=True)

    category_targets = load_category_targets_from_tree(TREE_FILE)

    if not category_targets:
        print(f"No category slugs found in {TREE_FILE}.")
        return

    print(f"Found {len(category_targets)} categories in {TREE_FILE.name}")
    max_workers = 8
    retries = 3

    total_downloaded = 0
    success_categories = 0

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(
                download_for_category_slug,
                slug,
                output_root / relative_out_path,
                retries,
            ): slug
            for slug, relative_out_path in category_targets
        }

        for future in as_completed(futures):
            slug = futures[future]
            try:
                _, count = future.result()
                total_downloaded += count
                if count > 0:
                    success_categories += 1
            except Exception as e:
                print(f"[ERR] {slug}: unexpected worker error: {e}")

    print(
        f"Done. Categories updated: {success_categories}/{len(category_targets)}, "
        f"total images downloaded: {total_downloaded}"
    )
    updated, missing = sync_category_image_urls_to_db(category_targets, output_root)
    print(f"DB sync done. Updated rows: {updated}, missing slugs in DB: {missing}")


if __name__ == "__main__":
    main()