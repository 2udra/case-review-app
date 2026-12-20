from django import forms

from .models import Case


class CaseForm(forms.ModelForm):
    """The only two things a reviewer can change on a case."""

    class Meta:
        model = Case
        fields = ["status", "note"]
        widgets = {"note": forms.Textarea(attrs={"rows": 4})}
