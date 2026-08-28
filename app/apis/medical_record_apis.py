from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.databases import async_get_db
from app.models import MedicalRecord
from app.schemas.medical_record import (
    MedicalRecordCreate,
    MedicalRecordDetailResponse,
    MedicalRecordListItem,
)
from app.services.medical_record_service import MedicalRecordService

router = APIRouter(tags=["진료기록"])


def _to_detail_response(record: MedicalRecord) -> MedicalRecordDetailResponse:
    latest_xray_image = record.xray_images[-1] if record.xray_images else None
    return MedicalRecordDetailResponse(
        id=record.id,
        patient_id=record.patient_id,
        chart_number=record.chart_number,
        symptoms=record.symptoms,
        xray_image_url=latest_xray_image.image_url if latest_xray_image else None,
        created_at=record.created_at,
    )


@router.post(
    "/medical-records",
    response_model=MedicalRecordDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_medical_record(
    patient_id: Annotated[int, Form(description="환자 고유 ID")],
    chart_number: Annotated[str, Form(min_length=1, max_length=50, description="진료 차트 넘버")],
    symptoms: Annotated[str, Form(min_length=1, description="진료된 증상")],
    xray_image: Annotated[UploadFile, File(description="촬영된 흉부 X-Ray 이미지")],
    db: Annotated[AsyncSession, Depends(async_get_db)],
) -> MedicalRecordDetailResponse:
    """REQ-MDR-001 진료기록 등록"""
    payload = MedicalRecordCreate(
        patient_id=patient_id, chart_number=chart_number, symptoms=symptoms
    )
    record = await MedicalRecordService(db).create(payload, xray_image)
    return _to_detail_response(record)


@router.get(
    "/patients/{patient_id}/medical-records",
    response_model=list[MedicalRecordListItem],
)
async def list_patient_medical_records(
    patient_id: int, db: Annotated[AsyncSession, Depends(async_get_db)]
) -> list[MedicalRecordListItem]:
    """REQ-MDR-002 진료기록 목록 조회"""
    records = await MedicalRecordService(db).list_by_patient(patient_id)
    return [MedicalRecordListItem.model_validate(record) for record in records]


@router.get("/medical-records/{record_id}", response_model=MedicalRecordDetailResponse)
async def get_medical_record_detail(
    record_id: int, db: Annotated[AsyncSession, Depends(async_get_db)]
) -> MedicalRecordDetailResponse:
    """REQ-MDR-003 진료기록 상세 조회"""
    record = await MedicalRecordService(db).get_detail(record_id)
    return _to_detail_response(record)
