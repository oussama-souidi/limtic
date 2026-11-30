"""BM25 indexes (pg_search 0.27.1). Text fields: lowercase + ASCII folding (no stemming, see
docs/EVALUATION.md). Filter columns are literals so visibility/status filters are pushed into
the index scan, before ranking (§23.3)."""

from django.db import migrations

TEXT = "pdb.simple('ascii_folding=true')"

DOCUMENT_INDEX = f"""
CREATE INDEX documents_document_bm25 ON documents_document USING bm25 (
    id,
    (titre::{TEXT}),
    (mots_cles_texte::{TEXT}),
    (resume_auteur_fr::{TEXT}),
    (resume_auteur_en::{TEXT}),
    (resume_auto::{TEXT}),
    (auteurs_texte::{TEXT}),
    (texte::{TEXT}),
    (bibliographie::{TEXT}),
    (statut::pdb.literal),
    (visibilite::pdb.literal),
    (type::pdb.literal),
    (langue::pdb.literal),
    annee
);
"""

PASSAGE_INDEX = f"""
CREATE INDEX documents_passage_bm25 ON documents_passage USING bm25 (
    id, (texte::{TEXT}), document_id
);
"""


class Migration(migrations.Migration):
    dependencies = [("documents", "0001_initial")]

    operations = [
        migrations.RunSQL("CREATE EXTENSION IF NOT EXISTS pg_search;", migrations.RunSQL.noop),
        migrations.RunSQL(DOCUMENT_INDEX, "DROP INDEX IF EXISTS documents_document_bm25;"),
        migrations.RunSQL(PASSAGE_INDEX, "DROP INDEX IF EXISTS documents_passage_bm25;"),
    ]
