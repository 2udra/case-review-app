import json
import math

from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CaseForm
from .models import Case, CaseChange

MAX_MEASUREMENTS = 20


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


def is_point(value):
    """True for a list of three numbers, for example [12.5, -40, 810.2]."""
    return (
        isinstance(value, list)
        and len(value) == 3
        and all(isinstance(number, (int, float)) for number in value)
    )


def is_pair_of_points(value):
    """True for two points, for example [[0, 0, 0], [30, 40, 0]]."""
    return isinstance(value, list) and len(value) == 2 and all(is_point(point) for point in value)


def distance_text(points):
    """The length of a measurement as text, for example '384.1 mm'."""
    return f"{math.dist(*points):.1f} mm"


@require_POST
def measurement_add(request, case_id):
    """Add one measurement to the case. The page sends its two points as JSON."""
    case = get_own_case(request, case_id)
    try:
        points = json.loads(request.body)
    except ValueError:
        return JsonResponse({"error": "The data was not valid JSON."}, status=400)
    too_many = len(case.measurements) >= MAX_MEASUREMENTS
    # Two identical points would be a measurement of 0.0 mm, so that is refused as well.
    if not is_pair_of_points(points) or points[0] == points[1] or too_many:
        return JsonResponse({"error": "The measurement was not valid."}, status=400)

    # The server chooses the number: the next one for this case. A number is never
    # used twice, so the history can still be followed after a delete.
    case.measurements_made += 1
    number = case.measurements_made
    case.measurements.append({"number": number, "points": points})
    case.save()
    record_change(case, request.user, f"measurement {number}", "", distance_text(points))
    return JsonResponse({"number": number})


@require_POST
def measurement_delete(request, case_id, number):
    """Delete one measurement from the case, by its number."""
    case = get_own_case(request, case_id)
    for measurement in case.measurements:
        if measurement["number"] == number:
            case.measurements.remove(measurement)
            case.save()
            old_value = distance_text(measurement["points"])
            record_change(case, request.user, f"measurement {number}", old_value, "deleted")
            return JsonResponse({"deleted": number})
    raise Http404("This case has no measurement with that number.")
