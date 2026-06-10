from app.db.models import core as models
from .base import TenantRepository


class BuyerRequestsRepository(TenantRepository[models.BuyerRequest]):
    model = models.BuyerRequest

