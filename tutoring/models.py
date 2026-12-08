from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class TutoringSession(models.Model):
    STATUS_OPEN, STATUS_FULL, STATUS_COMPLETED, STATUS_CANCELLED = "open", "full", "completed", "cancelled"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_FULL, "Full"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    tutor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tutoring_sessions",
    )
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="sessions")
    topic = models.CharField(max_length=150, blank=True)
    date = models.DateField()
    start_time = models.TimeField()
    duration_minutes = models.PositiveSmallIntegerField(
        default=60, validators=[MinValueValidator(15), MaxValueValidator(480)]
    )
    slots = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(50)])
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN)
    location = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("date", "start_time")
        indexes = [
            models.Index(fields=["date", "status"]),
            models.Index(fields=["tutor", "date"]),
        ]

    def __str__(self):
        label = self.topic or self.subject.name
        return f"{label} - {self.date} {self.start_time:%H:%M}"

    @property
    def booked_count(self):
        if hasattr(self, "active_bookings"):
            return self.active_bookings
        return self.bookings.exclude(status=Booking.STATUS_CANCELLED).count()

    @property
    def slots_left(self):
        return max(self.slots - self.booked_count, 0)


class Booking(models.Model):
    STATUS_BOOKED, STATUS_ATTENDED, STATUS_CANCELLED = "booked", "attended", "cancelled"
    STATUS_CHOICES = [
        (STATUS_BOOKED, "Booked"),
        (STATUS_ATTENDED, "Attended"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    session = models.ForeignKey(TutoringSession, on_delete=models.CASCADE, related_name="bookings")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_BOOKED)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    feedback = models.ForeignKey('Feedback', on_delete=models.SET_NULL, null=True, blank=True, related_name='booking_link')

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(fields=["session", "student"], name="unique_booking_per_student_session"),
        ]

    def __str__(self):
        return f"{self.student} -> {self.session}"


class Feedback(models.Model):
    session = models.ForeignKey(TutoringSession, on_delete=models.CASCADE, related_name="feedbacks")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="feedbacks")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(fields=["session", "student"], name="unique_feedback_per_student_session"),
        ]

    def __str__(self):
        return f"{self.session} - {self.rating}/5"