from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, TransformationCenterViewSet, ProgramViewSet,
    CourseViewSet, EnrollmentViewSet, ScheduleViewSet
)
from tenants.views import TenantViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'tenants', TenantViewSet)
router.register(r'centers', TransformationCenterViewSet)
router.register(r'programs', ProgramViewSet)
router.register(r'courses', CourseViewSet)
router.register(r'enrollments', EnrollmentViewSet)
router.register(r'schedules', ScheduleViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
