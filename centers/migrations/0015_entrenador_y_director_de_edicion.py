from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    """El «director» que se elegía del directorio era el entrenador de la sala: se renombra sin perder el historial.

    El director pasa a ser un usuario del área administrativa del centro, uno por edición.
    """

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('centers', '0014_equipos_legados_pl'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='directoredicion',
            name='un_director_vigente_por_edicion',
        ),
        migrations.RenameModel(old_name='DirectorEdicion', new_name='EntrenadorEdicion'),
        migrations.AlterModelOptions(
            name='entrenadoredicion',
            options={
                'ordering': ['-desde'],
                'verbose_name': 'Entrenador de la edición',
                'verbose_name_plural': 'Entrenadores de las ediciones',
            },
        ),
        migrations.AlterField(
            model_name='entrenadoredicion',
            name='course',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE, related_name='entrenadores', to='centers.course',
                verbose_name='Edición',
            ),
        ),
        migrations.AlterField(
            model_name='entrenadoredicion',
            name='entrenador',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, related_name='ediciones', to='centers.entrenador',
                verbose_name='Entrenador',
            ),
        ),
        migrations.AddConstraint(
            model_name='entrenadoredicion',
            constraint=models.UniqueConstraint(
                condition=models.Q(('hasta__isnull', True)), fields=('course',), name='un_entrenador_vigente_por_edicion',
            ),
        ),
        migrations.AddField(
            model_name='course',
            name='director',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='ediciones_dirigidas', to=settings.AUTH_USER_MODEL, verbose_name='Director',
            ),
        ),
    ]
