import json
import functools
from django.http import JsonResponse, HttpResponseNotAllowed
from django.views.decorators.csrf import csrf_exempt

from user import User
from team import Team
from project_board import ProjectBoard
from exceptions import (
    ValidationError,
    EntityNotFoundError,
    DuplicateEntityError,
    BusinessRuleViolationError,
    ProjectPlannerException,
)

user_service = User()
team_service = Team()
board_service = ProjectBoard()


def api_error_handler(view_func):
    @functools.wraps(view_func)
    def wrapper(request, *args, **kwargs):
        try:
            return view_func(request, *args, **kwargs)
        except ValidationError as e:
            return JsonResponse({"error": str(e)}, status=400)
        except EntityNotFoundError as e:
            return JsonResponse({"error": str(e)}, status=404)
        except DuplicateEntityError as e:
            return JsonResponse({"error": str(e)}, status=409)
        except BusinessRuleViolationError as e:
            return JsonResponse({"error": str(e)}, status=400)
        except ProjectPlannerException as e:
            return JsonResponse({"error": str(e)}, status=400)
        except Exception as e:
            return JsonResponse({"error": f"Internal server error: {str(e)}"}, status=500)
    return wrapper


@csrf_exempt
@api_error_handler
def user_list_create(request):
    if request.method == "GET":
        res_str = user_service.list_users()
        return JsonResponse(json.loads(res_str), safe=False, status=200)
    elif request.method == "POST":
        payload = request.body.decode("utf-8")
        res_str = user_service.create_user(payload)
        return JsonResponse(json.loads(res_str), status=201)
    return HttpResponseNotAllowed(["GET", "POST"])


@csrf_exempt
@api_error_handler
def user_detail(request, user_id):
    if request.method == "GET":
        res_str = user_service.describe_user(json.dumps({"id": user_id}))
        return JsonResponse(json.loads(res_str), status=200)
    elif request.method in ["PUT", "PATCH"]:
        body = json.loads(request.body.decode("utf-8")) if request.body else {}
        user_data = body.get("user", body)
        req_str = json.dumps({"id": user_id, "user": user_data})
        res_str = user_service.update_user(req_str)
        return JsonResponse(json.loads(res_str), status=200)
    return HttpResponseNotAllowed(["GET", "PUT", "PATCH"])


@csrf_exempt
@api_error_handler
def user_teams(request, user_id):
    if request.method == "GET":
        res_str = user_service.get_user_teams(json.dumps({"id": user_id}))
        return JsonResponse(json.loads(res_str), safe=False, status=200)
    return HttpResponseNotAllowed(["GET"])


@csrf_exempt
@api_error_handler
def team_list_create(request):
    if request.method == "GET":
        res_str = team_service.list_teams()
        return JsonResponse(json.loads(res_str), safe=False, status=200)
    elif request.method == "POST":
        payload = request.body.decode("utf-8")
        res_str = team_service.create_team(payload)
        return JsonResponse(json.loads(res_str), status=201)
    return HttpResponseNotAllowed(["GET", "POST"])


@csrf_exempt
@api_error_handler
def team_detail(request, team_id):
    if request.method == "GET":
        res_str = team_service.describe_team(json.dumps({"id": team_id}))
        return JsonResponse(json.loads(res_str), status=200)
    elif request.method in ["PUT", "PATCH"]:
        body = json.loads(request.body.decode("utf-8")) if request.body else {}
        team_data = body.get("team", body)
        req_str = json.dumps({"id": team_id, "team": team_data})
        res_str = team_service.update_team(req_str)
        return JsonResponse(json.loads(res_str), status=200)
    return HttpResponseNotAllowed(["GET", "PUT", "PATCH"])


@csrf_exempt
@api_error_handler
def team_users(request, team_id):
    if request.method == "GET":
        res_str = team_service.list_team_users(json.dumps({"id": team_id}))
        return JsonResponse(json.loads(res_str), safe=False, status=200)
    elif request.method == "POST":
        body = json.loads(request.body.decode("utf-8")) if request.body else {}
        users = body.get("users", [])
        req_str = json.dumps({"id": team_id, "users": users})
        res_str = team_service.add_users_to_team(req_str)
        return JsonResponse(json.loads(res_str), status=200)
    elif request.method == "DELETE":
        body = json.loads(request.body.decode("utf-8")) if request.body else {}
        users = body.get("users", [])
        req_str = json.dumps({"id": team_id, "users": users})
        res_str = team_service.remove_users_from_team(req_str)
        return JsonResponse(json.loads(res_str), status=200)
    return HttpResponseNotAllowed(["GET", "POST", "DELETE"])


@csrf_exempt
@api_error_handler
def team_boards(request, team_id):
    if request.method == "GET":
        res_str = board_service.list_boards(json.dumps({"id": team_id}))
        return JsonResponse(json.loads(res_str), safe=False, status=200)
    return HttpResponseNotAllowed(["GET"])


@csrf_exempt
@api_error_handler
def board_create(request):
    if request.method == "POST":
        payload = request.body.decode("utf-8")
        res_str = board_service.create_board(payload)
        return JsonResponse(json.loads(res_str), status=201)
    return HttpResponseNotAllowed(["POST"])


@csrf_exempt
@api_error_handler
def board_close(request, board_id):
    if request.method == "POST":
        res_str = board_service.close_board(json.dumps({"id": board_id}))
        return JsonResponse(json.loads(res_str), status=200)
    return HttpResponseNotAllowed(["POST"])


@csrf_exempt
@api_error_handler
def board_tasks(request, board_id):
    if request.method == "POST":
        body = json.loads(request.body.decode("utf-8")) if request.body else {}
        body["board_id"] = board_id
        res_str = board_service.add_task(json.dumps(body))
        return JsonResponse(json.loads(res_str), status=201)
    return HttpResponseNotAllowed(["POST"])


@csrf_exempt
@api_error_handler
def task_status(request, task_id):
    if request.method in ["POST", "PUT", "PATCH"]:
        body = json.loads(request.body.decode("utf-8")) if request.body else {}
        status = body.get("status")
        res_str = board_service.update_task_status(json.dumps({"id": task_id, "status": status}))
        return JsonResponse(json.loads(res_str), status=200)
    return HttpResponseNotAllowed(["POST", "PUT", "PATCH"])


@csrf_exempt
@api_error_handler
def board_export(request, board_id):
    if request.method in ["GET", "POST"]:
        res_str = board_service.export_board(json.dumps({"id": board_id}))
        return JsonResponse(json.loads(res_str), status=200)
    return HttpResponseNotAllowed(["GET", "POST"])
