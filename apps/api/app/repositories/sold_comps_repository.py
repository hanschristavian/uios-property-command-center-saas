from app.db.models import core as models
from .base import TenantRepository


class SoldCompsRepository(TenantRepository[models.SoldComp]):
    model = models.SoldComp


class ValueChecksRepository(TenantRepository[models.ValueCheck]):
    model = models.ValueCheck

