from django.urls import path

from . import views

urlpatterns = [
    path("projects/<uuid:project_id>/runs/", views.RunList.as_view()),
    path("projects/<uuid:project_id>/runs/<uuid:run_id>/", views.RunDetail.as_view()),
    path("projects/<uuid:project_id>/runs/<uuid:run_id>/cancel", views.RunCancel.as_view()),
    path("projects/<uuid:project_id>/runs/<uuid:run_id>/retry", views.RunRetry.as_view()),
    path("projects/<uuid:project_id>/runs/<uuid:run_id>/events", views.RunEvents.as_view()),
]
