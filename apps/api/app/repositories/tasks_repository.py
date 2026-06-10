from app.db.models import core as models
from .base import TenantRepository


class TasksRepository(TenantRepository[models.Task]):
    model = models.Task

