from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import MedicalRecord


class MedicalRecordRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **fields) -> MedicalRecord:
        record = MedicalRecord(**fields)
        self.db.add(record)
        await self.db.commit()
        await self.db.refresh(record)
        return record

    async def get_by_id(self, record_id: int) -> MedicalRecord | None:
        stmt = (
            select(MedicalRecord)
            .options(selectinload(MedicalRecord.xray_images))
            .where(MedicalRecord.id == record_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_patient(self, patient_id: int) -> list[MedicalRecord]:
        stmt = (
            select(MedicalRecord)
            .options(selectinload(MedicalRecord.xray_images))
            .where(MedicalRecord.patient_id == patient_id)
            .order_by(MedicalRecord.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
