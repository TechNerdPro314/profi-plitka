from django.urls import path

from . import views

app_name = "designer"

urlpatterns = [
    path("", views.planner_view, name="planner"),
    path("api/projects/", views.api_projects_list, name="api_projects_list"),
    path("api/projects/save/", views.api_project_save, name="api_project_save"),
    path("api/projects/<int:project_id>/", views.api_project_detail, name="api_project_detail"),
    path("api/calculate/", views.api_calculate, name="api_calculate"),
]