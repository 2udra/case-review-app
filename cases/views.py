from django.shortcuts import render

from .models import Case


def case_list(request):
    """The page a user lands on after login: only the cases assigned to them."""
    cases = Case.objects.filter(assigned_to=request.user).order_by("patient_name")
    return render(request, "case_list.html", {"cases": cases})
