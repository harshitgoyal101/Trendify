import json
from pathlib import Path
from urllib.parse import urlparse

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import Category


def normalize_url(value: str) -> str:
    url = (value or "").strip()
    if not url:
        return ""
    if url.startswith("https://www.myntra.com"):
        url = url.replace("https://www.myntra.com", "", 1)
    if url.startswith("http://www.myntra.com"):
        url = url.replace("http://www.myntra.com", "", 1)
    return url


def url_path(value: str) -> str:
    normalized = normalize_url(value)
    if normalized.startswith("/"):
        return normalized.split("?", 1)[0]
    parsed = urlparse(normalized)
    return parsed.path or normalized.split("?", 1)[0]


class Command(BaseCommand):
    help = "Sync Category.image_url from category_images_map.json."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            dest="file_path",
            default=str(settings.BASE_DIR.parent / "category_images_map.json"),
            help="Path to category_images_map.json",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        file_path = Path(options["file_path"]).expanduser().resolve()
        if not file_path.exists():
            raise CommandError(f"File not found: {file_path}")

        try:
            rows = json.loads(file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CommandError(f"Invalid JSON in {file_path}: {exc}") from exc

        if not isinstance(rows, list):
            raise CommandError("Expected a JSON array in category_images_map.json")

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

        updated = 0
        matched = 0
        categories = Category.objects.all()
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

        self.stdout.write(
            self.style.SUCCESS(
                f"Processed {categories.count()} categories, matched images: {matched}, updated rows: {updated}"
            )
        )
