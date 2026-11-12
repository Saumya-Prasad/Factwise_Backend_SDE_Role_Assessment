class ProjectPlannerException(Exception):
    pass


class ValidationError(ProjectPlannerException):
    pass


class EntityNotFoundError(ProjectPlannerException):
    pass


class DuplicateEntityError(ProjectPlannerException):
    pass


class BusinessRuleViolationError(ProjectPlannerException):
    pass
