from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.db.models import Avg, Q
from .models import TutoringSession, Subject, Booking, Feedback
from .forms import SessionForm, FeedbackForm


def home(request):
    """List open sessions."""
    query = request.GET.get("q", "").strip()
    selected_subject = request.GET.get("subject", "")

    sessions = TutoringSession.objects.filter(
        status=TutoringSession.STATUS_OPEN
    ).select_related('tutor', 'subject').order_by('date', 'start_time')

    if query:
        sessions = sessions.filter(
            Q(subject__name__icontains=query) |
            Q(topic__icontains=query) |
            Q(tutor__username__icontains=query) |
            Q(tutor__first_name__icontains=query) |
            Q(tutor__last_name__icontains=query)
        )

    if selected_subject:
        sessions = sessions.filter(subject_id=selected_subject)

    subjects = Subject.objects.all()

    context = {
        "sessions": sessions,
        "subjects": subjects,
        "query": query,
        "selected_subject": int(selected_subject) if selected_subject else None,
    }
    return render(request, "tutoring/home.html", context)


@login_required
def dashboard(request):
    """User dashboard showing tutor sessions and student bookings."""

    # Create profile if user is a superuser and doesn't have one
    if not hasattr(request.user, 'profile'):
        from accounts.models import Profile
        Profile.objects.get_or_create(user=request.user, defaults={'role': Profile.ROLE_TUTOR, 'approval_status': Profile.STATUS_APPROVED})

    profile = request.user.profile
    tutor_sessions = TutoringSession.objects.filter(
        tutor=request.user
    ).select_related('subject').order_by('-date', '-start_time')

    student_bookings = Booking.objects.filter(
        student=request.user
    ).select_related('session__subject', 'session__tutor').order_by('-created_at')

    # Tutor stats
    average_rating = None
    review_count = 0
    if not profile.is_student and profile.approval_status == profile.STATUS_APPROVED:
        feedback_qs = Feedback.objects.filter(session__tutor=request.user)
        review_count = feedback_qs.count()
        if review_count > 0:
            average_rating = feedback_qs.aggregate(avg=Avg('rating'))['avg']
            if average_rating is not None:
                average_rating = round(average_rating, 1)

    context = {
        "sessions": tutor_sessions,
        "student_bookings": student_bookings,
        "profile": profile,
        "average_rating": average_rating,
        "review_count": review_count,
    }
    return render(request, "tutoring/dashboard.html", context)


@login_required
def session_create(request):
    """Create a new tutoring session (tutors only)."""
    if not request.user.profile.can_post_sessions:
        messages.error(request, "Only approved tutors can create sessions.")
        return redirect("dashboard")

    if request.method == "POST":
        form = SessionForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.tutor = request.user
            session.save()
            messages.success(request, "Session created successfully!")
            return redirect("dashboard")
        else:
            messages.error(request, "There were errors creating the session.")
    else:
        form = SessionForm()

    subjects = Subject.objects.all()
    return render(request, "tutoring/session_form.html", {
        "form": form,
        "subjects": subjects,
        "heading": "Post a Session"
    })


@login_required
def session_detail(request, pk):
    """View session details."""
    session = get_object_or_404(
        TutoringSession.objects.select_related('tutor', 'subject'),
        pk=pk
    )
    is_tutor = session.tutor == request.user
    is_owner = is_tutor
    booking = None
    is_booked = False

    if request.user.is_authenticated and not is_tutor:
        booking = Booking.objects.filter(
            session=session,
            student=request.user
        ).first()
        if booking:
            is_booked = booking.status == Booking.STATUS_BOOKED

    # For tutors - get roster of booked students
    roster = None
    if is_tutor:
        roster = Booking.objects.filter(
            session=session
        ).exclude(status=Booking.STATUS_CANCELLED).select_related('student')

    # Get feedback list
    feedback_list = Feedback.objects.filter(session=session).select_related('student').order_by('-created_at')

    # Average rating
    average_rating = None
    if feedback_list.exists():
        average_rating = feedback_list.aggregate(avg=Avg('rating'))['avg']
        if average_rating is not None:
            average_rating = round(average_rating, 1)

    context = {
        "session": session,
        "is_tutor": is_tutor,
        "is_owner": is_owner,
        "is_booked": is_booked,
        "booking": booking,
        "roster": roster,
        "feedback_list": feedback_list,
        "average_rating": average_rating,
    }
    return render(request, "tutoring/session_detail.html", context)


@login_required
def session_book(request, session_id):
    """Book a session (students only)."""
    if request.method == "POST":
        try:
            with transaction.atomic():
                # Lock the session row to prevent concurrent booking
                session = TutoringSession.objects.select_for_update().get(pk=session_id)

                if not request.user.profile.is_student:
                    messages.error(request, "Only students can book sessions.")
                elif session.status != TutoringSession.STATUS_OPEN:
                    messages.error(request, "Session is not open for booking.")
                elif session.slots_left <= 0:
                    messages.error(request, "No slots available.")
                elif session.tutor == request.user:
                    messages.error(request, "Cannot book your own session.")
                else:
                    booking, created = Booking.objects.get_or_create(
                        session=session,
                        student=request.user,
                        defaults={"status": Booking.STATUS_BOOKED}
                    )
                    if not created:
                        if booking.status == Booking.STATUS_BOOKED:
                            messages.error(request, "Already booked.")
                        else:
                            booking.status = Booking.STATUS_BOOKED
                            booking.save()
                            messages.success(request, "Booking confirmed!")
                    else:
                        messages.success(request, "Booking confirmed!")
        except TutoringSession.DoesNotExist:
            messages.error(request, "Session not found.")

    return redirect("session_detail", pk=session_id)

def about(request):
    return render(request, "tutoring/about.html")


@login_required
def session_edit(request, pk):
    """Edit a tutoring session (tutor only)."""
    session = get_object_or_404(TutoringSession, pk=pk)
    if session.tutor != request.user:
        messages.error(request, "Not authorized to edit this session.")
        return redirect("dashboard")

    if request.method == "POST":
        form = SessionForm(request.POST, instance=session)
        if form.is_valid():
            form.save()
            messages.success(request, "Session updated successfully!")
            return redirect("dashboard")
        else:
            messages.error(request, "There were errors updating the session.")
    else:
        form = SessionForm(instance=session)

    subjects = Subject.objects.all()
    return render(request, "tutoring/session_form.html", {
        "form": form,
        "subjects": subjects,
        "heading": "Edit Session",
        "session": session
    })


@login_required
def session_complete(request, pk):
    """Mark a session as completed (tutor only)."""
    session = get_object_or_404(TutoringSession, pk=pk)
    if session.tutor != request.user:
        messages.error(request, "Not authorized.")
        return redirect("dashboard")

    if request.method == "POST":
        session.status = TutoringSession.STATUS_COMPLETED
        session.save()
        # Mark all bookings as attended
        session.bookings.filter(status=Booking.STATUS_BOOKED).update(status=Booking.STATUS_ATTENDED)
        messages.success(request, "Session marked as completed.")
    return redirect("dashboard")


@login_required
def session_delete(request, pk):
    """Delete a session (tutor only)."""
    session = get_object_or_404(TutoringSession, pk=pk)
    if session.tutor != request.user:
        messages.error(request, "Not authorized.")
        return redirect("dashboard")

    if request.method == "POST":
        session.delete()
        messages.success(request, "Session deleted.")
    return redirect("dashboard")


@login_required
def cancel_booking(request, pk):
    """Cancel a booking (student only)."""
    booking = get_object_or_404(Booking, pk=pk, student=request.user)

    if request.method == "POST":
        if booking.status != Booking.STATUS_CANCELLED:
            booking.status = Booking.STATUS_CANCELLED
            booking.save()
            messages.success(request, "Booking cancelled.")
        else:
            messages.info(request, "Booking was already cancelled.")
    return redirect("dashboard")


@login_required
def feedback_create(request, pk):
    """Create feedback for a booking (student only)."""
    from .forms import FeedbackForm  # We'll need to create this

    booking = get_object_or_404(Booking, pk=pk, student=request.user)
    if booking.status != Booking.STATUS_ATTENDED:
        messages.error(request, "Can only rate attended sessions.")
        return redirect("dashboard")
    if booking.feedback:
        messages.error(request, "Feedback already submitted.")
        return redirect("dashboard")

    if request.method == "POST":
        form = FeedbackForm(request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.session = booking.session
            feedback.student = request.user
            feedback.save()
            booking.feedback = feedback
            booking.save()
            messages.success(request, "Thank you for your feedback!")
            return redirect("dashboard")
    else:
        form = FeedbackForm()

    return render(request, "tutoring/feedback_form.html", {"form": form, "booking": booking})


