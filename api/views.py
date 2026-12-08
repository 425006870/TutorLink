import hashlib
import json
import secrets
from datetime import timedelta

from django.contrib.auth import authenticate
from django.http import HttpResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from accounts.models import Profile
from tutoring.models import Subject, TutoringSession
from .models import ApiToken


def json_response(data, status=200):
    body = json.dumps(data, ensure_ascii=False)
    return HttpResponse(body, status=status, content_type="application/json")


def json_message(tag, text, status=200):
    return json_response({tag: text}, status)


def json_list(root_tag, item_tag, rows):
    return json_response({root_tag: [{item_tag: row} for row in rows]})


def hash_token(raw):
    # Only the hash is saved, so the database never holds the real token.
    return hashlib.sha256(raw.encode()).hexdigest()


@method_decorator(csrf_exempt, name="dispatch")
class TokenView(View):

    def post(self, request):
        user = authenticate(
            request,
            username=request.POST.get("username", ""),
            password=request.POST.get("password", ""),
        )
        if user is None or not user.is_staff:
            return json_message("error", "Invalid admin credentials", 401)
        raw = secrets.token_urlsafe(32)
        ApiToken.objects.create(
            user=user,
            token=hash_token(raw),
            expires_at=timezone.now() + timedelta(hours=8),
        )
        return json_message("token", raw, 201)


@method_decorator(csrf_exempt, name="dispatch")
class AdminApiView(View):

    def dispatch(self, request, *args, **kwargs):
        parts = request.headers.get("Authorization", "").split()
        token = None
        if len(parts) == 2 and parts[0] == "Token":
            token = ApiToken.objects.select_related("user").filter(
                token=hash_token(parts[1]), is_active=True
            ).first()
        if (
            token is None
            or (token.expires_at and token.expires_at <= timezone.now())
            or not token.user.is_active
            or not token.user.is_staff
        ):
            return json_message("error", "Valid admin token required", 401)
        return super().dispatch(request, *args, **kwargs)


class TutorListView(AdminApiView):
    def get(self, request):
        tutors = Profile.objects.filter(role=Profile.ROLE_TUTOR).select_related("user")
        return json_list("tutors", "tutor", [
            {
                "id": p.id,
                "username": p.user.username,
                "course": p.course,
                "year_level": p.year_level,
                "status": p.approval_status,
            }
            for p in tutors
        ])


class TutorStatusView(AdminApiView):
    def post(self, request, pk):
        status = request.POST.get("status")
        if status not in (Profile.STATUS_APPROVED, Profile.STATUS_REJECTED):
            return json_message("error", "Status must be approved or rejected", 400)
        updated = Profile.objects.filter(pk=pk, role=Profile.ROLE_TUTOR).update(
            approval_status=status
        )
        if not updated:
            return json_message("error", "Tutor not found", 404)
        return json_message("message", "Tutor updated")


class SessionListView(View):

    def get(self, request):
        sessions = TutoringSession.objects.select_related("tutor", "subject")
        return json_list("sessions", "session", [
            {
                "id": s.id,
                "tutor": s.tutor.username,
                "subject": s.subject.name,
                "topic": s.topic,
                "date": s.date.isoformat(),
                "start_time": s.start_time.strftime("%H:%M"),
                "slots": s.slots,
                "slots_left": s.slots_left,
                "status": s.status,
                "location": s.location,
            }
            for s in sessions
        ])


class SessionDeleteView(AdminApiView):
    def post(self, request, pk):
        session = TutoringSession.objects.filter(pk=pk).first()
        if session is None:
            return json_message("error", "Session not found", 404)
        session.delete()
        return json_message("message", "Session deleted")


class SubjectListView(View):
    def get(self, request):
        return json_list("subjects", "subject", [
            {"id": s.id, "name": s.name, "description": s.description}
            for s in Subject.objects.all()
        ])