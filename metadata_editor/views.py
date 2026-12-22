from pathlib import Path
from datetime import datetime
from django.contrib import messages
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from .services import inspect_metadata, update_metadata, MetadataError

@require_http_methods(["GET"])
def index(request):
    return render(request, "metadata_editor/index.html", {"metadata": None})

@require_http_methods(["POST"])
def inspect_file(request):
    path = request.POST.get("path", "").strip().strip('"')
    try:
        data = inspect_metadata(path)
        return render(request, "metadata_editor/index.html", {"metadata": data, "path": str(Path(path).resolve())})
    except (MetadataError, OSError, ValueError) as exc:
        messages.error(request, str(exc))
        return render(request, "metadata_editor/index.html", {"metadata": None, "path": path})

@require_http_methods(["POST"])
def update_file(request):
    path = request.POST.get("path", "").strip().strip('"')
    if request.POST.get("confirm_edit") != "yes":
        messages.error(request, "Tick the confirmation box before saving.")
        return redirect("index")
    try:
        update_metadata(path, **{k: request.POST.get(k, "").strip() for k in
            ("created", "modified", "accessed", "title", "author", "subject", "keywords")})
        messages.success(request, "Changes saved. A timestamped backup was created beside the original.")
        return render(request, "metadata_editor/index.html", {"metadata": inspect_metadata(path), "path": str(Path(path).resolve())})
    except (MetadataError, OSError, ValueError) as exc:
        messages.error(request, str(exc))
        return render(request, "metadata_editor/index.html", {"metadata": None, "path": path})
