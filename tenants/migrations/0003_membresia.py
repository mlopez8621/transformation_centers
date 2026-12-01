from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


ROLES_ANTERIORES = {
    'admin': 'ADMIN_CENTRO',
    'manager': 'REGISTRO',
    'instructor': 'STAFF',
    'student': 'ESTUDIANTE',
}


def convertir_roles(apps, schema_editor):
    Membresia = apps.get_model('tenants', 'Membresia')
    for anterior, nuevo in ROLES_ANTERIORES.items():
        Membresia.objects.filter(role=anterior).update(role=nuevo)


def revertir_roles(apps, schema_editor):
    Membresia = apps.get_model('tenants', 'Membresia')
    for anterior, nuevo in ROLES_ANTERIORES.items():
        Membresia.objects.filter(role=nuevo).update(role=anterior)


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('tenants', '0002_initial'),
    ]

    operations = [
        migrations.RenameModel(old_name='TenantUser', new_name='Membresia'),
        migrations.AlterUniqueTogether(name='membresia', unique_together=set()),
        migrations.AlterField(
            model_name='membresia',
            name='tenant',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='membresias',
                to='tenants.tenant',
                verbose_name='Centro',
            ),
        ),
        migrations.AlterField(
            model_name='membresia',
            name='user',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='membresias',
                to=settings.AUTH_USER_MODEL,
                verbose_name='Usuario',
            ),
        ),
        migrations.AlterField(
            model_name='membresia',
            name='role',
            field=models.CharField(
                choices=[
                    ('ADMIN_CENTRO', 'Administrador del centro'),
                    ('REGISTRO', 'Registro (oficina)'),
                    ('STAFF', 'Staff'),
                    ('ESTUDIANTE', 'Estudiante'),
                ],
                max_length=20,
                verbose_name='Rol',
            ),
        ),
        migrations.RunPython(convertir_roles, revertir_roles),
        migrations.AlterModelOptions(
            name='membresia',
            options={
                'ordering': ['tenant__name', 'user__email', 'role'],
                'verbose_name': 'Membresía',
                'verbose_name_plural': 'Membresías',
            },
        ),
        migrations.AddConstraint(
            model_name='membresia',
            constraint=models.UniqueConstraint(
                fields=('tenant', 'user', 'role'),
                name='membresia_unica_por_centro_usuario_rol',
            ),
        ),
    ]
