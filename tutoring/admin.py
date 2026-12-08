from django.contrib import admin

from .models import Booking, Feedback, Subject, TutoringSession


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "description")


@admin.register(TutoringSession)
class TutoringSessionAdmin(admin.ModelAdmin):
    list_display = ("subject", "topic", "tutor", "date", "start_time", "status", "slots")
    list_filter = ("status", "subject", "date")
    search_fields = ("topic", "subject__name", "tutor__username")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("student", "session", "status", "created_at")
    list_filter = ("status",)


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ("session", "student", "rating", "created_at")