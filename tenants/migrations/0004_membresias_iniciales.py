from django.db import migrations


def crear_membresias_iniciales(apps, schema_editor):
    """Da membresía a quienes ya usan un centro, sin borrar ni cambiar usuarios.

    - El administrador guardado en cada centro pasa a ADMIN_CENTRO.
    - Cada persona inscrita en una edición del centro pasa a ESTUDIANTE.

    El Superadmin no recibe membresía: se reconoce por ``is_superuser``.
    """
    Tenant = apps.get_model('tenants', 'Tenant')
    Membresia = apps.get_model('tenants', 'Membresia')
    Enrollment = apps.get_model('centers', 'Enrollment')

    for tenant in Tenant.objects.all():
        if not tenant.admin.is_superuser:
            Membresia.objects.get_or_create(
                tenant=tenant, user=tenant.admin, role='ADMIN_CENTRO'
            )

    for enrollment in Enrollment.objects.select_related('student'):
        if enrollment.student.is_superuser:
            continue
        Membresia.objects.get_or_create(
            tenant_id=enrollment.tenant_id,
            user_id=enrollment.student_id,
            role='ESTUDIANTE',
        )


class Migration(migrations.Migration):

    dependencies = [
        ('tenants', '0003_membresia'),
        ('centers', '0002_course_tenant_enrollment_tenant_program_tenant_and_more'),
    ]

    operations = [
        migrations.RunPython(crear_membresias_iniciales, migrations.RunPython.noop),
    ]
