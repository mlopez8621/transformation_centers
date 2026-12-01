import unicodedata

import django.db.models.deletion
from django.db import migrations, models


def _normalizar(texto):
    sin_tildes = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode()
    return sin_tildes.lower()


def nivel_por_nombre(nombre):
    """Deduce el nivel de un programa existente a partir de su nombre."""
    texto = _normalizar(nombre)
    if 'avanzado' in texto:
        return 'AVANZADO'
    if 'liderazgo' in texto or texto.split()[:1] == ['pl']:
        return 'PL'
    return 'BASICO'


def asignar_niveles(apps, schema_editor):
    Program = apps.get_model('centers', 'Program')
    for programa in Program.objects.all():
        programa.nivel = nivel_por_nombre(programa.name)
        programa.save(update_fields=['nivel'])


class Migration(migrations.Migration):

    dependencies = [
        ('centers', '0002_course_tenant_enrollment_tenant_program_tenant_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='program',
            name='nivel',
            field=models.CharField(
                choices=[('BASICO', 'Básico'), ('AVANZADO', 'Avanzado'), ('PL', 'Programa de Liderazgo')],
                default='BASICO',
                max_length=10,
                verbose_name='Nivel',
            ),
            preserve_default=False,
        ),
        migrations.RunPython(asignar_niveles, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='course',
            name='center',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                to='centers.transformationcenter',
                verbose_name='Sede (heredado)',
            ),
        ),
    ]
