"""Generate and store vector embeddings for curriculum chunks using the active AI provider."""
import time
from django.core.management.base import BaseCommand, CommandError

from apps.curriculum.models import ContentChunk
from apps.tutor.providers.factory import get_ai_provider


class Command(BaseCommand):
    help = "Compute vector embeddings for ContentChunk rows using the configured AI_PROVIDER."

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=20)
        parser.add_argument("--force", action="store_true", help="Re-embed chunks that already have vectors.")

    def handle(self, *args, **options):
        provider = get_ai_provider()
        if not provider.is_configured():
            raise CommandError(
                f"Provider '{provider.provider_name}' is not configured. {provider.configuration_hint()}"
            )

        qs = ContentChunk.objects.all().order_by("id")
        if not options["force"]:
            qs = qs.filter(embedding__isnull=True)

        chunks = list(qs)
        if not chunks:
            self.stdout.write("All chunks already have embeddings.")
            return

        batch_size = max(1, options["batch_size"])
        updated = 0
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]
            vectors = provider.embed_texts([c.content for c in batch])
            if not vectors or len(vectors) != len(batch):
                raise CommandError(
                    f"Embedding batch starting at index {start} failed for provider '{provider.provider_name}'."
                )
            for chunk, vec in zip(batch, vectors):
                chunk.embedding = vec
            ContentChunk.objects.bulk_update(batch, ["embedding"])
            updated += len(batch)
            self.stdout.write(f"Embedded {updated}/{len(chunks)} chunks...")
            time.sleep(1.0)

        self.stdout.write(self.style.SUCCESS(f"Successfully embedded {updated} chunks."))
