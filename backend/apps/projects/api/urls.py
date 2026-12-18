from django.urls import path

from . import views

urlpatterns = [
    path("projects/", views.ProjectList.as_view()),
    path("projects/<uuid:pk>/", views.ProjectDetail.as_view()),
    path("projects/<uuid:project_id>/upload/", views.ProjectUpload.as_view()),
]
