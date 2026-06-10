from app.db.models import core as models
from .base import TenantRepository


class ApprovalsRepository(TenantRepository[models.Approval]):
    model = models.Approval


class ApprovalEventsRepository(TenantRepository[models.ApprovalEvent]):
    model = models.ApprovalEvent

