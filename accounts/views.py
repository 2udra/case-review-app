from django.contrib import messages
from django.shortcuts import redirect, render

from .forms import ProfileForm


def profile(request):
    """Show the logged-in user's own profile and let them edit their name."""
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your name was updated.")
            return redirect("profile")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "profile.html", {"form": form})
