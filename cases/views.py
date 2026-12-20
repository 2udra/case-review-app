from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CaseForm
from .models import Case, CaseChange


def get_own_case(request, case_id):
    """The one ownership check, used by every page that opens a case.

    It returns the case only if it is assigned to the logged-in user. Someone
    else's case and a case that does not exist both give the same "not found"
    page, so a user cannot even learn that another case is there.
    """
    return get_object_or_404(Case, pk=case_id, assigned_to=request.user)


def record_change(case, user, field, old_value, new_value):
    """Add a row to the case history, but only if the value really changed."""
    if old_value != new_value:
        CaseChange.objects.create(
            case=case, user=user, field=field, old_value=old_value, new_value=new_value
        )


def case_list(request):
    """The page a user lands on after login: only the cases assigned to them."""
    cases = Case.objects.filter(assigned_to=request.user).order_by("patient_name")
    return render(request, "case_list.html", {"cases": cases})


def case_review(request, case_id):
    """The review page for one case."""
    case = get_own_case(request, case_id)
    form = CaseForm(instance=case)
    changes = case.changes.select_related("user")
    return render(request, "case_review.html", {"case": case, "form": form, "changes": changes})


@require_POST
def case_save(request, case_id):
    """Save the note and status from the form on the review page."""
    case = get_own_case(request, case_id)
    old_status, old_note = case.get_status_display(), case.note
    form = CaseForm(request.POST, instance=case)
    if form.is_valid():
        case = form.save()
        record_change(case, request.user, "status", old_status, case.get_status_display())
        record_change(case, request.user, "note", old_note, case.note)
        messages.success(request, "Note and status saved.")
    else:
        messages.error(request, "Could not save. Please check the status.")
    return redirect("case_review", case_id=case.id)
