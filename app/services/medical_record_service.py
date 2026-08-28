import uuid as uuid_pkg
from datetime import UTC, datetime
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import MedicalRecord
from app.repositories.medical_record_repository import MedicalRecordRepository
from app.repositories.patient_repository import PatientRepository
from app.repositories.user_repository import UserRepository
from app.repositories.xray_image_repository import XrayImageRepository
from app.schemas.medical_record import MedicalRecordCreate

BASE_DIR = Path(__file__).resolve().parent.parent.parent
XRAY_DIR = BASE_DIR / "media" / "xray"

ALLOWED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png"}


class MedicalRecordService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = MedicalRecordRepository(db)
        self.patient_repository = PatientRepository(db)
        self.xray_image_repository = XrayImageRepository(db)
        self.user_repository = UserRepository(db)

    async def create(self, payload: MedicalRecordCreate, xray_image: UploadFile) -> MedicalRecord:
        patient = await self.patient_repository.get_by_id(payload.patient_id)
        if patient is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "환자 정보를 찾을 수 없습니다.")

        if xray_image.content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                "흉부 X-Ray 이미지는 JPEG 또는 PNG 형식만 업로드할 수 있습니다.",
            )

        # TODO(REQ-USER): 인증 구현 후 JWT에서 추출한 로그인 사용자 ID로 교체.
        uploader = await self.user_repository.get_first()
        if uploader is None:
            raise HTTPException(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                "이미지 업로더로 지정할 사용자가 없습니다. users 테이블에 최소 1명이 필요합니다.",
            )

        try:
            record = await self.repository.create(
                patient_id=payload.patient_id,
                chart_number=payload.chart_number,
                symptoms=payload.symptoms,
            )
        except IntegrityError as exc:
            await self.db.rollback()
            raise HTTPException(
                status.HTTP_409_CONFLICT, "이미 존재하는 진료 차트 번호입니다."
            ) from exc

        image_url = await self._save_xray_image(xray_image)
        await self.xray_image_repository.create(
            record_id=record.id,
            uploader_id=uploader.id,
            image_url=image_url,
            shooting_datetime=datetime.now(UTC),
        )

        return await self.get_detail(record.id)

    async def _save_xray_image(self, xray_image: UploadFile) -> str:
        XRAY_DIR.mkdir(parents=True, exist_ok=True)
        extension = Path(xray_image.filename or "").suffix
        stored_filename = f"{uuid_pkg.uuid4()}{extension}"
        destination = XRAY_DIR / stored_filename
        content = await xray_image.read()
        destination.write_bytes(content)
        return f"/media/xray/{stored_filename}"

    async def list_by_patient(self, patient_id: int) -> list[MedicalRecord]:
        patient = await self.patient_repository.get_by_id(patient_id)
        if patient is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "환자 정보를 찾을 수 없습니다.")
        return await self.repository.list_by_patient(patient_id)

    async def get_detail(self, record_id: int) -> MedicalRecord:
        record = await self.repository.get_by_id(record_id)
        if record is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "진료기록을 찾을 수 없습니다.")
        return record
