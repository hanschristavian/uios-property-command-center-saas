from app.db.models import core as models
from .base import TenantRepository


class LeadsRepository(TenantRepository[models.Lead]):
    model = models.Lead

