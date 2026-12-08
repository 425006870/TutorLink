from django import forms
from .models import TutoringSession, Feedback


class SessionForm(forms.ModelForm):
    class Meta:
        model = TutoringSession
        fields = ["subject", "topic", "date", "start_time", "duration_minutes", "slots", "location"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "duration_minutes": forms.NumberInput(attrs={"min": 15, "max": 480}),
            "slots": forms.NumberInput(attrs={"min": 1, "max": 50}),
            "topic": forms.TextInput(attrs={"placeholder": "e.g., Algebra basics, Essay writing"}),
            "location": forms.TextInput(attrs={"placeholder": "Room number or 'Online'"}),
        }


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ["rating", "comment"]
        widgets = {
            "rating": forms.Select(choices=[(i, f"{i} star{'s' if i != 1 else ''}") for i in range(1, 6)]),
            "comment": forms.Textarea(attrs={"rows": 4}),
        }