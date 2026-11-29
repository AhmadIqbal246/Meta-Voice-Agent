from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ai.clients.embedding_model import get_embedding_model
from ai.clients.pinecone_client import ensure_pinecone_index
from ai.exceptions import AIServiceError


class Command(BaseCommand):
    help = (
        "Download/verify the embedding model and create the Pinecone serverless index "
        "(if missing)."
    )

    def handle(self, *args, **options):
        self.stdout.write(f"Loading embedding model '{settings.EMBEDDING_MODEL}' (first run downloads it)...")
        try:
            get_embedding_model()
        except AIServiceError as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Embedding model ready ({settings.EMBEDDING_DIMENSION} dimensions)."))

        try:
            created = ensure_pinecone_index()
        except AIServiceError as exc:
            raise CommandError(str(exc)) from exc
        except Exception as exc:  # Pinecone SDK errors
            raise CommandError(f"Pinecone error: {exc}") from exc
        name = settings.PINECONE_INDEX
        if created:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Created index '{name}' (dimension={settings.EMBEDDING_DIMENSION}, cosine)."
                )
            )
        else:
            self.stdout.write(
                f"Index '{name}' already exists. Make sure its dimension is "
                f"{settings.EMBEDDING_DIMENSION}."
            )
