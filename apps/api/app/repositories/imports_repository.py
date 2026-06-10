from __future__ import annotations

from sqlalchemy import select

from app.db.models import core as models
from .base import TenantRepository, model_to_dict, to_uuid


class ImportJobsRepository(TenantRepository[models.ImportJob]):
    model = models.ImportJob


class ImportFilesRepository(TenantRepository[models.ImportFile]):
    model = models.ImportFile

    def list_for_job(self, organization_id: str, import_job_id: str) -> list[dict]:
        stmt = select(models.ImportFile).where(models.ImportFile.organization_id == to_uuid(organization_id), models.ImportFile.import_job_id == to_uuid(import_job_id)).order_by(models.ImportFile.created_at)
        return [model_to_dict(row) for row in self.db.scalars(stmt).all()]


class ImportRowsRepository(TenantRepository[models.ImportRow]):
    model = models.ImportRow

    def list_for_file(self, organization_id: str, import_file_id: str) -> list[dict]:
        stmt = select(models.ImportRow).where(models.ImportRow.organization_id == to_uuid(organization_id), models.ImportRow.import_file_id == to_uuid(import_file_id)).order_by(models.ImportRow.row_number)
        return [model_to_dict(row) for row in self.db.scalars(stmt).all()]

    def list_for_job(self, organization_id: str, import_job_id: str) -> list[dict]:
        files = ImportFilesRepository(self.db).list_for_job(organization_id, import_job_id)
        rows: list[dict] = []
        for file in files:
            rows.extend(self.list_for_file(organization_id, file["id"]))
        return rows
