from rest_framework.routers import DefaultRouter

from .views import ApplicationViewSet, CompanyViewSet, ContactViewSet, InteractionLogViewSet, ReminderViewSet

router = DefaultRouter()
router.register("companies", CompanyViewSet, basename="company")
router.register("applications", ApplicationViewSet, basename="application")
router.register("contacts", ContactViewSet, basename="contact")
router.register("interactions", InteractionLogViewSet, basename="interaction")
router.register("reminders", ReminderViewSet, basename="reminder")

urlpatterns = router.urls
