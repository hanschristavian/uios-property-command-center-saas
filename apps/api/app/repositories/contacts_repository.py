from app.db.models import core as models
from .base import TenantRepository


class ContactsRepository(TenantRepository[models.Contact]):
    model = models.Contact

