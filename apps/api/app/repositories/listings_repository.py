from app.db.models import core as models
from .base import TenantRepository


class ListingsRepository(TenantRepository[models.Listing]):
    model = models.Listing

