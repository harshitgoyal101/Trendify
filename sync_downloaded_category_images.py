import json
import os
import re
import sys
from pathlib import Path

import django

# ----------------- Paths -----------------
BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR / "backend"
TREE_FILE = BASE_DIR / "tree.js"
OUTPUT_ROOT = BASE_DIR / "downloaded_images" / "categories"

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

django.setup()

from core.models import Category  # noqa: E402


def safe_name(name: str) -> str:
    return re.sub(r'[\\/*?:"<>|]+', "_", name).strip()


def load_category_targets_from_tree(tree_file: Path) -> list[tuple[str, Path]]:
    if not tree_file.exists():
        raise FileNotFoundError(f"{tree_file} not found")

    data = json.loads(tree_file.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("tree.js must contain a JSON array")

    targets: list[tuple[str, Path]] = []
    seen: set[str] = set()

    def walk(node: dict, parent_parts: list[str]) -> None:
        slug = str(node.get("slug") or "").strip()
        if not slug:
            return

        safe_slug = safe_name(slug)
        children = [child for child in (node.get("children") or []) if isinstance(child, dict)]
        has_children = bool(children)

        if has_children:
            current_parts = [*parent_parts, safe_slug]
            out_file = Path(*current_parts) / "image.jpg"
        else:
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


def main() -> None:
    targets = load_category_targets_from_tree(TREE_FILE)
    if not targets:
        print("No category targets found in tree.js")
        return

    updated = 0
    unchanged = 0
    missing_in_db = 0
    missing_file = 0

    path_by_slug = {slug: OUTPUT_ROOT / rel_path for slug, rel_path in targets}
    categories = Category.objects.filter(slug__in=path_by_slug.keys())
    categories_by_slug = {category.slug: category for category in categories}

    for slug, abs_path in path_by_slug.items():
        category = categories_by_slug.get(slug)
        if category is None:
            missing_in_db += 1
            continue

        if not abs_path.exists():
            missing_file += 1
            continue

        rel_path = abs_path.relative_to(BASE_DIR).as_posix()
        if category.image_url == rel_path:
            unchanged += 1
            continue

        category.image_url = rel_path
        category.save(update_fields=["image_url", "updated_at"])
        updated += 1

    print(
        f"Done. total_targets={len(targets)} updated={updated} "
        f"unchanged={unchanged} missing_in_db={missing_in_db} missing_file={missing_file}"
    )


if __name__ == "__main__":
    main()
