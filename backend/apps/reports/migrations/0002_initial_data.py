from django.db import migrations

from apps.reports.gabarit import CORRESPONDANCES_INITIALES, MODELE_2025


def seed(apps, schema_editor):
    Table = apps.get_model("reports", "TableCorrespondance")
    Gabarit = apps.get_model("reports", "GabaritRapport")
    for table, mapping in CORRESPONDANCES_INITIALES.items():
        for cle, valeur in mapping.items():
            Table.objects.get_or_create(table=table, cle=cle, defaults={"valeur": valeur})
    Gabarit.objects.get_or_create(version="Modèle 2025", defaults={"structure": MODELE_2025})


class Migration(migrations.Migration):
    dependencies = [("reports", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
