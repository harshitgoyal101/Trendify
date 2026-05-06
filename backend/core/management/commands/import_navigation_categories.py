import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from core.models import Category


class Command(BaseCommand):
    help = "Import nested categories from structured_data.json navigation."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            dest="file_path",
            default=str(settings.BASE_DIR.parent / "structured_data.json"),
            help="Path to structured_data.json",
        )

    def _unique_slug(self, base_slug):
        candidate = base_slug or "category"
        index = 2
        while Category.objects.filter(slug=candidate).exists():
            candidate = f"{base_slug}-{index}" if base_slug else f"category-{index}"
            index += 1
        return candidate

    def _upsert_node(self, node, parent, ancestry):
        title = (node.get("title") or "").strip()
        if not title:
            return

        source_url = (node.get("url") or "").strip()
        path_titles = [*ancestry, title]
        category = Category.objects.filter(parent=parent, name=title).first()
        created = category is None

        if created:
            base_slug = slugify("-".join(path_titles))[:130]
            slug = self._unique_slug(base_slug)
            category = Category.objects.create(
                name=title,
                slug=slug,
                description="",
                source_url=source_url,
                parent=parent,
            )
        else:
            category.name = title
            category.parent = parent
            category.source_url = source_url
            category.save(update_fields=["name", "parent", "source_url", "updated_at"])
            slug = category.slug

        self.stdout.write(
            self.style.SUCCESS(
                f"{'Created' if created else 'Updated'} category: "
                f"{' > '.join(path_titles)} ({slug})"
            )
        )

        for child in node.get("sub_sections") or []:
            self._upsert_node(child, category, path_titles)

    @transaction.atomic
    def handle(self, *args, **options):
        file_path = Path(options["file_path"]).expanduser().resolve()
        if not file_path.exists():
            raise CommandError(f"File not found: {file_path}")

        try:
            payload = json.loads(file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CommandError(f"Invalid JSON in {file_path}: {exc}") from exc

        navigation = payload.get("navigation") or []
        if not isinstance(navigation, list):
            raise CommandError("Expected `navigation` to be a list in structured_data.json")

        for node in navigation:
            self._upsert_node(node, parent=None, ancestry=[])

        self.stdout.write(self.style.SUCCESS("Navigation categories import completed."))
