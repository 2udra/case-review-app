from django import forms

from .models import User


class ProfileForm(forms.ModelForm):
    """Only the name can be edited. Role and email are not in this form,
    so they cannot be changed here, whatever a request sends."""

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)

    class Meta:
        model = User
        fields = ["first_name", "last_name"]
