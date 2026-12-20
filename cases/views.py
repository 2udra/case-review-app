from django.shortcuts import get_object_or_404, render

from .models import Case


def get_own_case(request, case_id):
    """The one ownership check, used by every page that opens a case.

    It returns the case only if it is assigned to the logged-in user. Someone
    else's case and a case that does not exist both give the same "not found"
    page, so a user cannot even learn that another case is there.
    """
    return get_object_or_404(Case, pk=case_id, assigned_to=request.user)


def case_list(request):
    """The page a user lands on after login: only the cases assigned to them."""
    cases = Case.objects.filter(assigned_to=request.user).order_by("patient_name")
    return render(request, "case_list.html", {"cases": cases})


def case_review(request, case_id):
    """The review page for one case."""
    case = get_own_case(request, case_id)
    return render(request, "case_review.html", {"case": case})
