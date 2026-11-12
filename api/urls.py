from django.urls import path
from . import views

urlpatterns = [
    path("users/", views.user_list_create, name="user_list_create"),
    path("users/<str:user_id>/", views.user_detail, name="user_detail"),
    path("users/<str:user_id>/teams/", views.user_teams, name="user_teams"),

    path("teams/", views.team_list_create, name="team_list_create"),
    path("teams/<str:team_id>/", views.team_detail, name="team_detail"),
    path("teams/<str:team_id>/users/", views.team_users, name="team_users"),
    path("teams/<str:team_id>/boards/", views.team_boards, name="team_boards"),

    path("boards/", views.board_create, name="board_create"),
    path("boards/<str:board_id>/close/", views.board_close, name="board_close"),
    path("boards/<str:board_id>/tasks/", views.board_tasks, name="board_tasks"),
    path("boards/<str:board_id>/export/", views.board_export, name="board_export"),

    path("tasks/<str:task_id>/status/", views.task_status, name="task_status"),
]
