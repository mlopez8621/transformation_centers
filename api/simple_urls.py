from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .simple_views import (
    api_root, SimpleTenantViewSet, SimpleProgramViewSet,
    SimpleCourseViewSet, SimpleEnrollmentViewSet, EntrenadorViewSet, PersonaViewSet, PagoViewSet,
    ProspectoViewSet, LlamadaInvitacionViewSet, DiaEdicionViewSet, AlertaDesercionViewSet, MiGrupoViewSet,
    NotaObservadorViewSet, LlamadaSeguimientoViewSet, EstudianteViewSet, AspectoRuedaViewSet, RuedaViewSet,
    ConversacionViewSet, PiezasAvanzadoViewSet, FundacionViewSet, EquipoPLViewSet, LegadoViewSet, RecaudoLegadoViewSet,
    MiembroViewSet,
)
from .auth_views import CambiarClaveView, LoginView, LogoutView, MeView
from .registration_views import register_center, check_slug_availability

router = DefaultRouter()
router.register(r'tenants', SimpleTenantViewSet)
router.register(r'programs', SimpleProgramViewSet)
router.register(r'courses', SimpleCourseViewSet)
router.register(r'enrollments', SimpleEnrollmentViewSet)
router.register(r'entrenadores', EntrenadorViewSet)
router.register(r'personas', PersonaViewSet)
router.register(r'pagos', PagoViewSet)
router.register(r'prospectos', ProspectoViewSet, basename='prospecto')
router.register(r'llamadas-invitacion', LlamadaInvitacionViewSet)
router.register(r'dias', DiaEdicionViewSet)
router.register(r'alertas-desercion', AlertaDesercionViewSet, basename='alerta-desercion')
router.register(r'mi-grupo', MiGrupoViewSet, basename='mi-grupo')
router.register(r'notas', NotaObservadorViewSet)
router.register(r'llamadas-seguimiento', LlamadaSeguimientoViewSet)
router.register(r'estudiante', EstudianteViewSet, basename='estudiante')
router.register(r'aspectos-rueda', AspectoRuedaViewSet)
router.register(r'rueda', RuedaViewSet, basename='rueda')
router.register(r'conversaciones', ConversacionViewSet)
router.register(r'piezas-avanzado', PiezasAvanzadoViewSet)
router.register(r'fundaciones', FundacionViewSet)
router.register(r'equipos-pl', EquipoPLViewSet)
router.register(r'legados', LegadoViewSet)
router.register(r'recaudos-legado', RecaudoLegadoViewSet)
router.register(r'miembros', MiembroViewSet, basename='miembro')

urlpatterns = [
    path('', api_root, name='api-root'),
    path('auth/login/', LoginView.as_view(), name='auth-login'),
    path('auth/logout/', LogoutView.as_view(), name='auth-logout'),
    path('auth/me/', MeView.as_view(), name='auth-me'),
    path('auth/cambiar-clave/', CambiarClaveView.as_view(), name='auth-cambiar-clave'),
    path('register/center/', register_center, name='register-center'),
    path('check-slug/', check_slug_availability, name='check-slug'),
    path('', include(router.urls)),
]
