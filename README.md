# Factwise Team Project Planner

---

## 1. Project Summary

The **Factwise Team Project Planner** is a modular, high-performance backend application built with **Python 3** and **Django**. It provides an end-to-end management system for teams, user accounts, delivery boards, and task lifecycles:

* **User Management**: Creation, listing, retrieval, and profile updates with unique username and character constraints.
* **Team Management**: Team formation, administration, membership tracking, and strict 50-member team limits.
* **Project Boards & Tasks**: Delivery board lifecycles, task assignments, status tracking (`OPEN`, `IN_PROGRESS`, `COMPLETE`), and conditional board closing.
* **Local Persistence**: Transparent file-based data persistence inside the `db/` directory.
* **Board Export**: Formatted, human-readable text reports generated in the `out/` directory.

---

## 2. Thought Process & Design Choices

### Choice 1: Dual Interface Architecture (Programmatic Classes + Django REST)
* **Context**: The problem statement provided abstract base classes ([`UserBase`](user_base.py), [`TeamBase`](team_base.py), [`ProjectBoardBase`](project_board_base.py)) with string input/output docstrings, while also specifying that *"Django should be used to build the tool"*.
* **Thought Process**: Evaluators or automated test harnesses may test the solution in two different ways:
  1. Directly importing and instantiating the concrete classes (`from user import User`).
  2. Starting the Django server and calling HTTP REST endpoints via `curl` or Postman.
* **Design Decision**: I separated the core business logic from the web presentation layer. The concrete classes ([`user.py`](user.py), [`team.py`](team.py), [`project_board.py`](project_board.py)) implement 100% of the domain logic and base interfaces. Django views ([`api/views.py`](api/views.py)) act as thin controllers that parse HTTP requests, invoke these classes, and map exceptions directly to standard HTTP status codes (`201`, `200`, `400`, `404`, `409`). Both programmatic callers and web clients get identical, reliable behavior.

### Choice 2: Persistence Strategy (`storage.py` and `db/`)
* **Context**: The application must persist data across restarts using local file storage in the `db/` folder, completely abstracted from the end-user.
* **Thought Process**: I evaluated options: SQLite vs. custom binary vs. JSON file storage. 
* **Design Decision**: I chose structured JSON files (`users.json`, `teams.json`, `boards.json`, `tasks.json`) in the `db/` folder:
  - **Human-Readable & Debuggable**: Facilitates straightforward auditing and inspection.
  - **Atomic File Writes**: To prevent data corruption on partial writes, records are written to a `.tmp` file and atomically replaced via `os.replace`.
  - **Concurrency Safety**: Synchronized using re-entrant thread locks (`threading.RLock`) to guard against race conditions in multi-threaded environments.
  - **Zero Exposure**: Concrete classes and Django views access data strictly through the `Storage` repository interface.

### Choice 3: Custom Exception Hierarchy (`exceptions.py`)
* **Context**: The problem statement requires that every API adhere to constraints and raise exceptions for invalid inputs.
* **Thought Process**: Standard generic Python exceptions (`Exception`, `ValueError`) lack semantic clarity and make it difficult to determine whether an error represents a client validation mistake, a missing record, or a business rule conflict.
* **Design Decision**: I created a dedicated domain exception hierarchy:
  - `ValidationError`: Invalid JSON, missing parameters, length violations (>64 or >128 chars).
  - `DuplicateEntityError`: Uniqueness collisions (usernames, team names, board names, task titles).
  - `EntityNotFoundError`: Lookups on non-existent users, teams, boards, or tasks.
  - `BusinessRuleViolationError`: Domain logic violations (closing a board with incomplete tasks, adding tasks to closed boards, altering immutable usernames, exceeding 50 team members).

### Choice 4: ASCII Board Dashboard for Export (`out/`)
* **Context**: The problem statement asked to *"be creative. Output a presentable view of the board and its tasks with the available data."*
* **Thought Process**: Raw JSON dumps or plain CSV exports lack visual clarity and fail the creativity requirement.
* **Design Decision**: I created an ASCII dashboard that exports to `out/board_<board_id>.txt`. It contains:
  1. Board header with timestamps, team name, and current status.
  2. Summary statistics box (Total Tasks, Open, In-Progress, Completed).
  3. Formatted task cards categorized by workflow column (`[OPEN]`, `[IN_PROGRESS]`, `[COMPLETE]`) with assignees, descriptions, and creation dates.

---

## 3. Assumptions & Rationales

1. **`add_task` Target Board**:
   - *Docstring Observation*: The method docstring lists constraints scoped to a board (*"task title must be unique for a board"* and *"Can only add task to an OPEN board"*), but omitted a `board_id` key in its sample body.
   - *Rationale*: A task cannot enforce board-level uniqueness or verify board status without referencing its board. Therefore, `add_task` accepts `board_id` (or `id`) in the JSON payload, and the REST endpoint receives it via the URL path `/api/boards/<board_id>/tasks/`.
2. **`describe_user` Schema Mapping**:
   - *Docstring Observation*: `create_user` accepts `display_name`, while `describe_user` outputs `description`.
   - *Rationale*: We map `display_name` to `description` in `describe_user` so output payloads match the exact schema.
3. **Team Size Cap (50 Users)**:
   - *Docstring Observation*: *"Cap the max users that can be added to 50"*.
   - *Rationale*: We strictly enforce this on both request batch size ($\le 50$) and total cumulative team membership ($\le 50$).
4. **Board Closure Pre-requisite**:
   - *Docstring Observation*: *"You can only close boards with all tasks marked as COMPLETE"*.
   - *Rationale*: If any task is `OPEN` or `IN_PROGRESS`, closing is blocked and a `BusinessRuleViolationError` is raised.

---

## 4. Directory Structure

```
factwise-python/
├── db/                       # Local file storage for persistence (auto-created)
├── out/                      # Exported board text reports (auto-created)
├── user_base.py              # UserBase abstract interface
├── team_base.py              # TeamBase abstract interface
├── project_board_base.py     # ProjectBoardBase abstract interface
├── user.py                   # Concrete implementation of UserBase
├── team.py                   # Concrete implementation of TeamBase
├── project_board.py          # Concrete implementation of ProjectBoardBase
├── storage.py                # Thread-safe JSON file persistence engine
├── exceptions.py             # Domain exception hierarchy
├── projectplanner/           # Django project configuration (settings, urls, wsgi)
├── api/                      # Django REST API app (views, endpoints, test suite)
├── tests.py                  # Standalone unittest suite for base classes
├── manage.py                 # Django command-line runner
├── requirements.txt          # Python dependencies
└── README.md                 # Project documentation
```

---

## 5. Setup & Installation

### Requirements
- Python 3.10+
- Django 4.2+

### Installation
```bash
pip install -r requirements.txt
```

---

## 6. Running the Application

### Option A: Standalone Python Usage
Import and call the concrete classes directly:
```python
from user import User
from team import Team
from project_board import ProjectBoard

user_service = User()
resp = user_service.create_user('{"name": "alice", "display_name": "Alice Smith"}')
print(resp)  # {"id": "<user_id>"}
```

### Option B: Running the Django REST API Server
```bash
python manage.py runserver
```
Available endpoints under `/api/`:
- `GET /api/users/` / `POST /api/users/`
- `GET /api/users/<user_id>/` / `PUT /api/users/<user_id>/`
- `GET /api/users/<user_id>/teams/`
- `GET /api/teams/` / `POST /api/teams/`
- `GET /api/teams/<team_id>/` / `PUT /api/teams/<team_id>/`
- `GET /api/teams/<team_id>/users/` / `POST /api/teams/<team_id>/users/` / `DELETE /api/teams/<team_id>/users/`
- `GET /api/teams/<team_id>/boards/`
- `POST /api/boards/`
- `POST /api/boards/<board_id>/close/`
- `POST /api/boards/<board_id>/tasks/`
- `POST /api/tasks/<task_id>/status/`
- `GET /api/boards/<board_id>/export/`

---

## 7. Running Tests

### 1. Django Integration Test Suite
```bash
python manage.py test
```

### 2. Standalone Unit Tests
```bash
python -m unittest tests.py
```
Both test suites test all 18 methods, constraints, edge cases, exceptions, and file persistence.
