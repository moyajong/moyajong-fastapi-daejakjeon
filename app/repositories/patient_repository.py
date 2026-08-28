from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Patient


class PatientRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **fields) -> Patient:
        patient = Patient(**fields)
        self.db.add(patient)
        await self.db.commit()
        await self.db.refresh(patient)
        return patient

    async def get_by_id(self, patient_id: int) -> Patient | None:
        result = await self.db.execute(select(Patient).where(Patient.id == patient_id))
        return result.scalar_one_or_none()

    async def list(
        self,
        name: str | None = None,
        gender: str | None = None,
        min_age: int | None = None,
        max_age: int | None = None,
    ) -> list[Patient]:
        stmt = select(Patient)
        if name:
            stmt = stmt.where(Patient.name.like(f"%{name}%"))
        if gender:
            stmt = stmt.where(Patient.gender == gender)
        if min_age is not None:
            stmt = stmt.where(Patient.age >= min_age)
        if max_age is not None:
            stmt = stmt.where(Patient.age <= max_age)
        stmt = stmt.order_by(Patient.created_at.desc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def update(self, patient: Patient, **fields) -> Patient:
        for key, value in fields.items():
            if value is not None:
                setattr(patient, key, value)
        await self.db.commit()
        await self.db.refresh(patient)
        return patient

    async def delete(self, patient: Patient) -> None:
        await self.db.delete(patient)
        await self.db.commit()
