from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.FactoryIQLoginView.as_view(), name="login"),
    path("logout/", views.FactoryIQLogoutView.as_view(), name="logout"),
    path("profile/", views.profile_view, name="profile"),
    path("users/", views.user_list, name="user_list"),
    path("users/add/", views.user_create, name="user_create"),
    path("users/<int:pk>/edit/", views.user_update, name="user_update"),
    path("users/<int:pk>/delete/", views.user_delete, name="user_delete"),
    path("notifications/", views.notification_list, name="notification_list"),
    path("notifications/<int:pk>/read/", views.notification_mark_read, name="notification_mark_read"),
    path("notifications/read-all/", views.notification_mark_all_read, name="notification_mark_all_read"),
    path("api/notifications/summary/", views.notification_summary_api, name="notification_summary_api"),
    path("audit-logs/", views.audit_log_list, name="audit_log_list"),
]
