from django.db import models, transaction
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

User = get_user_model()


class TenantAwareModel(models.Model):
    """Modelo base para todos los modelos que pertenecen a un tenant"""
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE, verbose_name='Centro')
    
    class Meta:
        abstract = True


class TransformationCenter(models.Model):
    """Model for transformation centers."""
    
    name = models.CharField(max_length=200, verbose_name='Nombre')
    description = models.TextField(verbose_name='Descripción')
    address = models.TextField(verbose_name='Dirección')
    city = models.CharField(max_length=100, verbose_name='Ciudad')
    postal_code = models.CharField(max_length=10, verbose_name='Código Postal')
    phone = models.CharField(max_length=20, verbose_name='Teléfono')
    email = models.EmailField(verbose_name='Email')
    website = models.URLField(blank=True, verbose_name='Sitio Web')
    capacity = models.PositiveIntegerField(verbose_name='Capacidad')
    is_active = models.BooleanField(default=True, verbose_name='Activo')
    manager = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='managed_centers',
        verbose_name='Gestor'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Fecha de Actualización')
    
    class Meta:
        verbose_name = 'Centro de Transformación'
        verbose_name_plural = 'Centros de Transformación'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Program(TenantAwareModel):
    """Model for educational programs."""

    class Nivel(models.TextChoices):
        BASICO = 'BASICO', 'Básico'
        AVANZADO = 'AVANZADO', 'Avanzado'
        PL = 'PL', 'Programa de Liderazgo'
    
    PROGRAM_TYPE_CHOICES = [
        ('technical', 'Técnico'),
        ('vocational', 'Vocacional'),
        ('certification', 'Certificación'),
        ('workshop', 'Taller'),
        ('course', 'Curso'),
    ]
    
    name = models.CharField(max_length=200, verbose_name='Nombre')
    nivel = models.CharField(max_length=10, choices=Nivel.choices, verbose_name='Nivel')
    description = models.TextField(verbose_name='Descripción')
    program_type = models.CharField(
        max_length=20, 
        choices=PROGRAM_TYPE_CHOICES, 
        verbose_name='Tipo de Programa'
    )
    duration_hours = models.PositiveIntegerField(verbose_name='Duración (horas)')
    difficulty_level = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='Nivel de Dificultad'
    )
    prerequisites = models.TextField(blank=True, verbose_name='Prerrequisitos')
    is_active = models.BooleanField(default=True, verbose_name='Activo')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Fecha de Actualización')
    
    class Meta:
        verbose_name = 'Programa'
        verbose_name_plural = 'Programas'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Course(TenantAwareModel):
    """Model for specific course instances."""
    
    STATUS_CHOICES = [
        ('scheduled', 'Programado'),
        ('ongoing', 'En Curso'),
        ('completed', 'Completado'),
        ('cancelled', 'Cancelado'),
    ]
    
    program = models.ForeignKey(Program, on_delete=models.CASCADE, verbose_name='Programa')
    center = models.ForeignKey(
        TransformationCenter,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Sede (heredado)',
    )
    name = models.CharField(max_length=200, verbose_name='Nombre del Curso')
    start_date = models.DateTimeField(verbose_name='Fecha de Inicio')
    end_date = models.DateTimeField(verbose_name='Fecha de Fin')
    max_students = models.PositiveIntegerField(verbose_name='Máximo de Estudiantes')
    current_students = models.PositiveIntegerField(default=0, verbose_name='Estudiantes Actuales')
    valor = models.PositiveBigIntegerField(default=0, verbose_name='Valor (COP)')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled', verbose_name='Estado')
    instructor = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='taught_courses',
        verbose_name='Instructor'
    )
    director = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='ediciones_dirigidas',
        verbose_name='Director',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Fecha de Actualización')
    
    class Meta:
        verbose_name = 'Curso'
        verbose_name_plural = 'Cursos'
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.name} - {self.tenant.name}"
    
    @property
    def is_full(self):
        return self.current_students >= self.max_students
    
    @property
    def available_spots(self):
        return self.max_students - self.current_students


class Enrollment(TenantAwareModel):
    """Model for student enrollments in courses."""
    
    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('approved', 'Aprobado'),
        ('rejected', 'Rechazado'),
        ('completed', 'Completado'),
        ('dropped', 'Abandonado'),
    ]

    class EstadoPago(models.TextChoices):
        PENDIENTE = 'PENDIENTE', 'Pendiente'
        ACUERDO = 'ACUERDO', 'Acuerdo de pago'
        COMPLETO = 'COMPLETO', 'Pago completo'

    student = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='enrollments',
        verbose_name='Estudiante'
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments', verbose_name='Curso')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='Estado')
    enrollment_date = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Inscripción')
    completion_date = models.DateTimeField(null=True, blank=True, verbose_name='Fecha de Finalización')
    grade = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Calificación'
    )
    notes = models.TextField(blank=True, verbose_name='Notas')
    valor = models.PositiveBigIntegerField(default=0, verbose_name='Valor a pagar (COP)')
    estado_pago = models.CharField(
        max_length=10, choices=EstadoPago.choices, default=EstadoPago.PENDIENTE, verbose_name='Estado de pago',
    )
    staff = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='grupo', verbose_name='Staff a cargo',
    )

    class Meta:
        verbose_name = 'Inscripción'
        verbose_name_plural = 'Inscripciones'
        unique_together = ['student', 'course']
        ordering = ['-enrollment_date']
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.course.name}"

    @property
    def pagado(self):
        return sum(pago.valor for pago in self.pagos.all())

    @property
    def saldo(self):
        return max(self.valor - self.pagado, 0)

    @property
    def puede_ingresar(self):
        """Con pago completo o acuerdo de pago la persona pasa al registro de llegada."""
        return self.estado_pago != self.EstadoPago.PENDIENTE

    def calcular_estado_pago(self):
        pagado = self.pagado
        if pagado == 0:
            return self.EstadoPago.PENDIENTE
        if pagado < self.valor:
            return self.EstadoPago.ACUERDO
        return self.EstadoPago.COMPLETO

    def actualizar_estado_pago(self):
        self.estado_pago = self.calcular_estado_pago()
        type(self).objects.filter(pk=self.pk).update(estado_pago=self.estado_pago)


class Schedule(TenantAwareModel):
    """Model for course schedules."""
    
    DAY_CHOICES = [
        ('monday', 'Lunes'),
        ('tuesday', 'Martes'),
        ('wednesday', 'Miércoles'),
        ('thursday', 'Jueves'),
        ('friday', 'Viernes'),
        ('saturday', 'Sábado'),
        ('sunday', 'Domingo'),
    ]
    
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='schedules', verbose_name='Curso')
    day_of_week = models.CharField(max_length=10, choices=DAY_CHOICES, verbose_name='Día de la Semana')
    start_time = models.TimeField(verbose_name='Hora de Inicio')
    end_time = models.TimeField(verbose_name='Hora de Fin')
    classroom = models.CharField(max_length=100, verbose_name='Aula')
    
    class Meta:
        verbose_name = 'Horario'
        verbose_name_plural = 'Horarios'
        ordering = ['day_of_week', 'start_time']
    
    def __str__(self):
        return f"{self.course.name} - {self.get_day_of_week_display()} {self.start_time}-{self.end_time}"


class Entrenador(TenantAwareModel):
    """Entrenador del directorio del centro. No tiene usuario: no entra a la aplicación."""

    nombre = models.CharField(max_length=200, verbose_name='Nombre')
    telefono = models.CharField(max_length=30, verbose_name='Teléfono')
    email = models.EmailField(blank=True, verbose_name='Correo')
    notas = models.TextField(blank=True, verbose_name='Notas')
    activo = models.BooleanField(default=True, verbose_name='Activo')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Fecha de Actualización')

    class Meta:
        verbose_name = 'Entrenador'
        verbose_name_plural = 'Entrenadores'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class EntrenadorEdicion(TenantAwareModel):
    """Periodo en que un entrenador lleva la sala de una edición. El vigente es el que no tiene `hasta`."""

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='entrenadores', verbose_name='Edición')
    entrenador = models.ForeignKey(
        Entrenador, on_delete=models.PROTECT, related_name='ediciones', verbose_name='Entrenador',
    )
    desde = models.DateTimeField(default=timezone.now, verbose_name='Desde')
    hasta = models.DateTimeField(null=True, blank=True, verbose_name='Hasta')
    asignado_por = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='+', verbose_name='Asignado por',
    )

    class Meta:
        verbose_name = 'Entrenador de la edición'
        verbose_name_plural = 'Entrenadores de las ediciones'
        ordering = ['-desde']
        constraints = [
            models.UniqueConstraint(
                fields=['course'],
                condition=models.Q(hasta__isnull=True),
                name='un_entrenador_vigente_por_edicion',
            ),
        ]

    def __str__(self):
        return f'{self.entrenador} · {self.course.name}'

    @classmethod
    def asignar(cls, course, entrenador, user=None):
        """Cierra al entrenador vigente (si lo hay) y deja a `entrenador` como el nuevo."""
        with transaction.atomic():
            vigente = cls.objects.select_for_update().filter(course=course, hasta__isnull=True).first()
            if vigente and vigente.entrenador_id == entrenador.id:
                return vigente
            ahora = timezone.now()
            if vigente:
                vigente.hasta = ahora
                vigente.save(update_fields=['hasta'])
            return cls.objects.create(
                tenant=course.tenant, course=course, entrenador=entrenador, desde=ahora, asignado_por=user,
            )

    @classmethod
    def quitar(cls, course):
        """Deja la edición sin entrenador, conservando el historial."""
        return cls.objects.filter(course=course, hasta__isnull=True).update(hasta=timezone.now())


class Persona(TenantAwareModel):
    """Ficha de una persona en un centro. Es la misma a lo largo de Básico, Avanzado y PL.

    El nombre y el correo viven en el usuario; aquí va lo propio del centro.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='personas', verbose_name='Usuario')
    celular = models.CharField(max_length=30, blank=True, verbose_name='Celular')
    documento = models.CharField(max_length=30, blank=True, verbose_name='Documento')
    notas = models.TextField(blank=True, verbose_name='Notas')
    angel_nombre = models.CharField(max_length=200, blank=True, verbose_name='Nombre del ángel')
    angel_celular = models.CharField(max_length=30, blank=True, verbose_name='Celular del ángel')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Fecha de Actualización')

    class Meta:
        verbose_name = 'Persona'
        verbose_name_plural = 'Personas'
        ordering = ['user__first_name', 'user__last_name']
        constraints = [
            models.UniqueConstraint(fields=['tenant', 'user'], name='persona_unica_por_centro'),
        ]

    def __str__(self):
        return self.user.get_full_name() or self.user.email

    @classmethod
    def de(cls, tenant, user):
        persona, _ = cls.objects.get_or_create(tenant=tenant, user=user)
        return persona


class Pago(TenantAwareModel):
    """Abono que oficina registra sobre una inscripción. La aplicación no cobra: anota lo ya cobrado."""

    class Medio(models.TextChoices):
        EFECTIVO = 'EFECTIVO', 'Efectivo'
        TRANSFERENCIA = 'TRANSFERENCIA', 'Transferencia'
        DATAFONO = 'DATAFONO', 'Datáfono'
        OTRO = 'OTRO', 'Otro'

    inscripcion = models.ForeignKey(
        Enrollment, on_delete=models.PROTECT, related_name='pagos', verbose_name='Inscripción',
    )
    fecha = models.DateTimeField(default=timezone.now, verbose_name='Fecha y hora')
    medio = models.CharField(max_length=15, choices=Medio.choices, verbose_name='Medio')
    valor = models.PositiveBigIntegerField(validators=[MinValueValidator(1)], verbose_name='Valor (COP)')
    nota = models.CharField(max_length=255, blank=True, verbose_name='Nota')
    registrado_por = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='+', verbose_name='Registrado por',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de registro')

    class Meta:
        verbose_name = 'Pago'
        verbose_name_plural = 'Pagos'
        ordering = ['-fecha']

    def __str__(self):
        return f'{self.inscripcion} · {self.valor}'


class LlamadaInvitacion(TenantAwareModel):
    """Llamada a un prospecto para invitarlo al próximo entrenamiento."""

    class Resultado(models.TextChoices):
        INTERESADO = 'INTERESADO', 'Interesado'
        VOLVER_A_LLAMAR = 'VOLVER_A_LLAMAR', 'Volver a llamar'
        NO_CONTESTA = 'NO_CONTESTA', 'No contesta'
        NO_INTERESADO = 'NO_INTERESADO', 'No le interesa'
        NUMERO_EQUIVOCADO = 'NUMERO_EQUIVOCADO', 'Número equivocado'

    persona = models.ForeignKey(Persona, on_delete=models.CASCADE, related_name='llamadas_invitacion', verbose_name='Persona')
    fecha = models.DateTimeField(default=timezone.now, verbose_name='Fecha y hora')
    resultado = models.CharField(max_length=20, choices=Resultado.choices, verbose_name='Resultado')
    edicion_invitada = models.ForeignKey(
        Course, on_delete=models.SET_NULL, null=True, blank=True, related_name='+', verbose_name='Edición a la que se invitó',
    )
    nota = models.TextField(blank=True, verbose_name='Nota')
    registrado_por = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='+', verbose_name='Registrado por',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de registro')

    class Meta:
        verbose_name = 'Llamada de invitación'
        verbose_name_plural = 'Llamadas de invitación'
        ordering = ['-fecha']

    def __str__(self):
        return f'{self.persona} · {self.get_resultado_display()}'


class DiaEdicion(TenantAwareModel):
    """Un día de una edición. `bloque` agrupa días seguidos: en PL, cada fin de semana."""

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='dias', verbose_name='Edición')
    numero = models.PositiveSmallIntegerField(verbose_name='Día')
    fecha = models.DateField(verbose_name='Fecha')
    bloque = models.PositiveSmallIntegerField(default=1, verbose_name='Bloque (fin de semana)')

    class Meta:
        verbose_name = 'Día de edición'
        verbose_name_plural = 'Días de edición'
        ordering = ['course', 'fecha']
        constraints = [
            models.UniqueConstraint(fields=['course', 'fecha'], name='dia_unico_por_fecha'),
        ]

    def __str__(self):
        return f'{self.course.name} · día {self.numero}'

    @classmethod
    def renumerar(cls, course):
        """Numera los días en orden de fecha y agrupa en bloques los que van seguidos."""
        anterior = None
        bloque = 0
        for numero, dia in enumerate(cls.objects.filter(course=course).order_by('fecha'), start=1):
            if anterior is None or (dia.fecha - anterior).days > 1:
                bloque += 1
            cls.objects.filter(pk=dia.pk).update(numero=numero, bloque=bloque)
            anterior = dia.fecha


class Asistencia(TenantAwareModel):
    """Los dos momentos de llegada de una persona en un día: oficina y sala."""

    dia = models.ForeignKey(DiaEdicion, on_delete=models.PROTECT, related_name='asistencias', verbose_name='Día')
    inscripcion = models.ForeignKey(
        Enrollment, on_delete=models.CASCADE, related_name='asistencias', verbose_name='Inscripción',
    )
    llego_oficina = models.DateTimeField(null=True, blank=True, verbose_name='Llegó a la oficina')
    oficina_por = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='+', verbose_name='Oficina marcada por',
    )
    entro_sala = models.DateTimeField(null=True, blank=True, verbose_name='Entró a la sala')
    sala_por = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='+', verbose_name='Sala marcada por',
    )

    class Meta:
        verbose_name = 'Asistencia'
        verbose_name_plural = 'Asistencias'
        constraints = [
            models.UniqueConstraint(fields=['dia', 'inscripcion'], name='asistencia_unica_por_dia'),
        ]

    def __str__(self):
        return f'{self.inscripcion} · {self.dia}'


class NotaObservador(TenantAwareModel):
    """Lo que el staff observa de un estudiante en una edición. El estudiante no la ve."""

    class Tipo(models.TextChoices):
        OBSERVACION = 'OBSERVACION', 'Observación'
        FALTA = 'FALTA', 'Falta'

    inscripcion = models.ForeignKey(
        Enrollment, on_delete=models.PROTECT, related_name='notas_observador', verbose_name='Inscripción',
    )
    tipo = models.CharField(max_length=12, choices=Tipo.choices, default=Tipo.OBSERVACION, verbose_name='Tipo')
    texto = models.TextField(verbose_name='Texto')
    autor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='+', verbose_name='Autor')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha y hora')

    class Meta:
        verbose_name = 'Nota del observador'
        verbose_name_plural = 'Notas del observador'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.inscripcion} · {self.get_tipo_display()}'


class LlamadaSeguimiento(TenantAwareModel):
    """Llamada agendada entre un entrenamiento y el siguiente. La hace el estudiante; el staff la espera.

    Reprogramar no cambia la llamada que no se hizo: crea otra que apunta a ella.
    """

    class Estado(models.TextChoices):
        PROGRAMADA = 'PROGRAMADA', 'Programada'
        REALIZADA = 'REALIZADA', 'Realizada'
        NO_REALIZADA = 'NO_REALIZADA', 'No realizada'

    inscripcion = models.ForeignKey(
        Enrollment, on_delete=models.PROTECT, related_name='llamadas_seguimiento', verbose_name='Inscripción',
    )
    staff = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='llamadas_que_espera', verbose_name='Staff',
    )
    fecha_hora = models.DateTimeField(verbose_name='Fecha y hora')
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PROGRAMADA, verbose_name='Estado')
    nota = models.TextField(blank=True, verbose_name='Nota')
    reprogramada_desde = models.OneToOneField(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='reprogramacion',
        verbose_name='Reprograma a',
    )
    creada_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='+', verbose_name='Creada por')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de registro')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')

    class Meta:
        verbose_name = 'Llamada de seguimiento'
        verbose_name_plural = 'Llamadas de seguimiento'
        ordering = ['fecha_hora']

    def __str__(self):
        return f'{self.inscripcion} · {self.fecha_hora:%Y-%m-%d %H:%M}'


class AspectoRueda(TenantAwareModel):
    """Aspecto de la rueda de la vida. La lista la ajusta cada centro; se desactiva en vez de borrarse."""

    INICIALES = [
        'Salud', 'Familia', 'Pareja y afecto', 'Trabajo y profesión', 'Dinero y finanzas',
        'Amistades y vida social', 'Desarrollo personal', 'Espiritualidad',
    ]

    nombre = models.CharField(max_length=100, verbose_name='Nombre')
    orden = models.PositiveSmallIntegerField(default=0, verbose_name='Orden')
    activo = models.BooleanField(default=True, verbose_name='Activo')

    class Meta:
        verbose_name = 'Aspecto de la rueda'
        verbose_name_plural = 'Aspectos de la rueda'
        ordering = ['orden', 'id']
        constraints = [
            models.UniqueConstraint(fields=['tenant', 'nombre'], name='aspecto_unico_por_centro'),
        ]

    def __str__(self):
        return self.nombre

    @classmethod
    def del_centro(cls, tenant):
        """Aspectos activos del centro. La primera vez crea la lista inicial."""
        if not cls.objects.filter(tenant=tenant).exists():
            cls.objects.bulk_create([
                cls(tenant=tenant, nombre=nombre, orden=orden) for orden, nombre in enumerate(cls.INICIALES, start=1)
            ], ignore_conflicts=True)
        return cls.objects.filter(tenant=tenant, activo=True)


class DeclaracionAspecto(TenantAwareModel):
    """Lo que la persona declara en un aspecto. Todas juntas forman su carta de logros."""

    persona = models.ForeignKey(Persona, on_delete=models.CASCADE, related_name='declaraciones', verbose_name='Persona')
    aspecto = models.ForeignKey(AspectoRueda, on_delete=models.PROTECT, related_name='declaraciones', verbose_name='Aspecto')
    texto = models.TextField(verbose_name='Declaración')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')

    class Meta:
        verbose_name = 'Declaración'
        verbose_name_plural = 'Declaraciones'
        constraints = [
            models.UniqueConstraint(fields=['persona', 'aspecto'], name='declaracion_unica_por_aspecto'),
        ]

    def __str__(self):
        return f'{self.persona} · {self.aspecto}'


class EvaluacionRueda(TenantAwareModel):
    """Una puntuación completa de la rueda en una fecha. Las anteriores se conservan."""

    persona = models.ForeignKey(Persona, on_delete=models.CASCADE, related_name='evaluaciones_rueda', verbose_name='Persona')
    fecha = models.DateTimeField(default=timezone.now, verbose_name='Fecha')
    registrada_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='+', verbose_name='Registrada por')

    class Meta:
        verbose_name = 'Evaluación de la rueda'
        verbose_name_plural = 'Evaluaciones de la rueda'
        ordering = ['-fecha', '-id']

    def __str__(self):
        return f'{self.persona} · {self.fecha:%Y-%m-%d}'


class PuntajeAspecto(models.Model):
    PUNTAJE_MAXIMO = 10

    evaluacion = models.ForeignKey(EvaluacionRueda, on_delete=models.CASCADE, related_name='puntajes', verbose_name='Evaluación')
    aspecto = models.ForeignKey(AspectoRueda, on_delete=models.PROTECT, related_name='puntajes', verbose_name='Aspecto')
    valor = models.PositiveSmallIntegerField(validators=[MaxValueValidator(PUNTAJE_MAXIMO)], verbose_name='Puntaje')

    class Meta:
        verbose_name = 'Puntaje'
        verbose_name_plural = 'Puntajes'
        constraints = [
            models.UniqueConstraint(fields=['evaluacion', 'aspecto'], name='puntaje_unico_por_aspecto'),
        ]


class Conversacion(TenantAwareModel):
    """Chat de un staff: directo con un estudiante de su grupo, o con todo su grupo de una edición."""

    class Tipo(models.TextChoices):
        DIRECTA = 'DIRECTA', 'Directa'
        GRUPO = 'GRUPO', 'Grupo'

    tipo = models.CharField(max_length=8, choices=Tipo.choices, verbose_name='Tipo')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='conversaciones', verbose_name='Edición')
    staff = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conversaciones_staff', verbose_name='Staff')
    inscripcion = models.ForeignKey(
        Enrollment, on_delete=models.CASCADE, null=True, blank=True, related_name='conversaciones', verbose_name='Inscripción',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')

    class Meta:
        verbose_name = 'Conversación'
        verbose_name_plural = 'Conversaciones'
        constraints = [
            models.UniqueConstraint(
                fields=['staff', 'inscripcion'], condition=models.Q(tipo='DIRECTA'), name='una_directa_por_estudiante_y_staff',
            ),
            models.UniqueConstraint(
                fields=['staff', 'course'], condition=models.Q(tipo='GRUPO'), name='un_grupo_por_edicion_y_staff',
            ),
        ]

    def __str__(self):
        return f'{self.get_tipo_display()} · {self.staff} · {self.course.name}'


class Mensaje(TenantAwareModel):
    conversacion = models.ForeignKey(Conversacion, on_delete=models.CASCADE, related_name='mensajes', verbose_name='Conversación')
    autor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='+', verbose_name='Autor')
    texto = models.TextField(verbose_name='Texto')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha y hora')

    class Meta:
        verbose_name = 'Mensaje'
        verbose_name_plural = 'Mensajes'
        ordering = ['id']


class LecturaConversacion(models.Model):
    """Hasta qué mensaje leyó cada participante, para contar los no leídos."""

    conversacion = models.ForeignKey(Conversacion, on_delete=models.CASCADE, related_name='lecturas')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='+')
    ultimo_leido = models.PositiveBigIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['conversacion', 'user'], name='una_lectura_por_participante'),
        ]


class PiezasAvanzado(TenantAwareModel):
    """Las cuatro piezas propias del Avanzado de un estudiante. Se completan y corrigen durante el taller."""

    CAMPOS = ('contrato_empoderante', 'estiramiento', 'cancion_cuna', 'cancion_estiramiento')

    inscripcion = models.OneToOneField(Enrollment, on_delete=models.CASCADE, related_name='piezas_avanzado', verbose_name='Inscripción')
    contrato_empoderante = models.TextField(blank=True, verbose_name='Contrato empoderante')
    estiramiento = models.TextField(blank=True, verbose_name='Estiramiento')
    cancion_cuna = models.TextField(blank=True, verbose_name='Canción de cuna')
    cancion_estiramiento = models.TextField(blank=True, verbose_name='Canción de estiramiento')
    actualizado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='+', verbose_name='Actualizado por')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')

    class Meta:
        verbose_name = 'Piezas del Avanzado'
        verbose_name_plural = 'Piezas del Avanzado'

    def __str__(self):
        return str(self.inscripcion)


class Fundacion(TenantAwareModel):
    """Fundación que recibe los legados del Programa de Liderazgo."""

    nombre = models.CharField(max_length=150, verbose_name='Nombre')
    descripcion = models.TextField(blank=True, verbose_name='A qué se dedica')
    contacto_nombre = models.CharField(max_length=150, blank=True, verbose_name='Contacto')
    contacto_celular = models.CharField(max_length=20, blank=True, verbose_name='Celular del contacto')
    activa = models.BooleanField(default=True, verbose_name='Activa')

    class Meta:
        verbose_name = 'Fundación'
        verbose_name_plural = 'Fundaciones'
        ordering = ['nombre']
        constraints = [
            models.UniqueConstraint(fields=['tenant', 'nombre'], name='fundacion_unica_por_centro'),
        ]

    def __str__(self):
        return self.nombre


class EquipoPL(TenantAwareModel):
    """Equipo dentro de una edición del Programa de Liderazgo, por ejemplo «lidera larum pl 5»."""

    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name='equipos', verbose_name='Edición')
    nombre = models.CharField(max_length=150, verbose_name='Nombre')
    integrantes = models.ManyToManyField(Enrollment, blank=True, related_name='equipos_pl', verbose_name='Integrantes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Equipo del PL'
        verbose_name_plural = 'Equipos del PL'
        ordering = ['course', 'nombre']
        constraints = [
            models.UniqueConstraint(fields=['course', 'nombre'], name='equipo_unico_por_edicion'),
        ]

    def __str__(self):
        return self.nombre


class Legado(TenantAwareModel):
    """Legado que hace un equipo del PL para una fundación."""

    equipo = models.ForeignKey(EquipoPL, on_delete=models.PROTECT, related_name='legados', verbose_name='Equipo')
    nombre = models.CharField(max_length=150, verbose_name='Nombre del legado')
    fundacion = models.ForeignKey(Fundacion, on_delete=models.PROTECT, related_name='legados', verbose_name='Fundación')
    descripcion = models.TextField(blank=True, verbose_name='Descripción')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Legado'
        verbose_name_plural = 'Legados'
        ordering = ['equipo', 'nombre']

    def __str__(self):
        return f'{self.nombre} · {self.equipo}'


class RecaudoLegado(TenantAwareModel):
    """Lo recolectado para un legado en donaciones: la inspiración o enrolamiento."""

    legado = models.ForeignKey(Legado, on_delete=models.PROTECT, related_name='recaudos', verbose_name='Legado')
    fecha = models.DateField(default=timezone.localdate, verbose_name='Fecha')
    valor = models.PositiveBigIntegerField(validators=[MinValueValidator(1)], verbose_name='Valor (COP)')
    nota = models.CharField(max_length=255, blank=True, verbose_name='Nota')
    registrado_por = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='+', verbose_name='Registrado por',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Recaudo de legado'
        verbose_name_plural = 'Recaudos de legados'
        ordering = ['-fecha', '-created_at']

    def __str__(self):
        return f'{self.legado} · {self.valor}'