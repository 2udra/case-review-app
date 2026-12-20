from django.shortcuts import render


def case_list(request):
    """The page a user lands on after login."""
    return render(request, "case_list.html")
