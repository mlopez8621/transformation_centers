from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .simple_views import (
    api_root, SimpleTenantViewSet, SimpleProgramViewSet,
    SimpleCourseViewSet, SimpleEnrollmentViewSet
)
from .registration_views import register_center, check_slug_availability

router = DefaultRouter()
router.register(r'tenants', SimpleTenantViewSet)
router.register(r'programs', SimpleProgramViewSet)
router.register(r'courses', SimpleCourseViewSet)
router.register(r'enrollments', SimpleEnrollmentViewSet)

urlpatterns = [
    path('', api_root, name='api-root'),
    path('register/center/', register_center, name='register-center'),
    path('check-slug/', check_slug_availability, name='check-slug'),
    path('', include(router.urls)),
]
