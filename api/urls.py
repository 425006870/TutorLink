from django.urls import path
from . import views

app_name = "api"

urlpatterns = [
    path("token/", views.TokenView.as_view(), name="token"),
    path("tutors/", views.TutorListView.as_view(), name="tutor-list"),
    path("tutors/<int:pk>/status/", views.TutorStatusView.as_view(), name="tutor-status"),
    path("sessions/", views.SessionListView.as_view(), name="session-list"),
    path("sessions/<int:pk>/delete/", views.SessionDeleteView.as_view(), name="session-delete"),
    path("subjects/", views.SubjectListView.as_view(), name="subject-list"),
]
