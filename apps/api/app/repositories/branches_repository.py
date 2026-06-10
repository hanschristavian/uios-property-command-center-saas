from app.db.models import core as models
from .base import TenantRepository


class BranchesRepository(TenantRepository[models.Branch]):
    model = models.Branch

