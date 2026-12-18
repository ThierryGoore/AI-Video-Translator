from django.shortcuts import get_object_or_404

from apps.projects.models import Project


def owned_project(request, project_id) -> Project:
    """404 (not 403) for projects the user does not own, so ids are not enumerable."""
    return get_object_or_404(Project, pk=project_id, owner=request.user)
