from django.db import migrations, models


def corregir_pais(apps, schema_editor):
    """Los centros creados hasta ahora quedaron con 'España', el valor por defecto anterior."""
    Tenant = apps.get_model('tenants', 'Tenant')
    Tenant.objects.filter(country='España').update(country='Colombia')


class Migration(migrations.Migration):

    dependencies = [
        ('tenants', '0004_membresias_iniciales'),
    ]

    operations = [
        migrations.AlterField(
            model_name='tenant',
            name='country',
            field=models.CharField(default='Colombia', max_length=100, verbose_name='País'),
        ),
        migrations.RunPython(corregir_pais, migrations.RunPython.noop),
    ]
