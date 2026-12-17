from django.urls import path
from .premium import views

urlpatterns = [
    path("", views.dashboard, name="premium_root"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("login/", views.WorkspaceLogin.as_view(), name="premium_login"),
    path("logout/", views.WorkspaceLogout.as_view(), name="premium_logout"),
    path("employees/", views.employees, name="employees"),
    path("employees/add/", views.employee_form, name="employee_add"),
    path("employees/<int:pk>/edit/", views.employee_form, name="employee_edit"),
    path("employees/<int:pk>/reference/", views.reference_form, name="reference_add"),
    path("recordings/", views.recordings, name="recordings"),
    path("recordings/upload/", views.upload, name="recording_upload"),
    path("recordings/<int:pk>/queue/", views.queue, name="recording_queue"),
    path("review/", views.review, name="review"),
    path("evidence/<int:suggestion_id>/", views.evidence, name="evidence"),
    path("review/<int:suggestion_id>/decision/", views.review_decision, name="review_decision"),
    path("report/", views.report, name="daily_report"),
    path("report/export/", views.export_csv, name="export_csv"),
    path("report/data/", views.dashboard_data, name="dashboard_data"),
]
