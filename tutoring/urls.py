from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("session/create/", views.session_create, name="session_create"),
    path("session/<int:pk>/", views.session_detail, name="session_detail"),
    path("session/<int:session_id>/book/", views.session_book, name="session_book"),
    path("session/<int:pk>/edit/", views.session_edit, name="session_edit"),
    path("session/<int:pk>/complete/", views.session_complete, name="session_complete"),
    path("session/<int:pk>/delete/", views.session_delete, name="session_delete"),
    path("booking/<int:pk>/cancel/", views.cancel_booking, name="cancel_booking"),
    path("booking/<int:pk>/feedback/", views.feedback_create, name="feedback_create"),
]