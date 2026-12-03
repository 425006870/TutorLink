from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import Profile

User = get_user_model()

class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES)
    course = forms.CharField(max_length=100)
    year_level = forms.IntegerField(min_value=1, max_value=6)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            role = self.cleaned_data["role"]
            status = Profile.STATUS_PENDING if role == Profile.ROLE_TUTOR else Profile.STATUS_APPROVED
            Profile.objects.create(
                user=user, role=role, course=self.cleaned_data["course"],
                year_level=self.cleaned_data["year_level"], approval_status=status
            )
        return user
