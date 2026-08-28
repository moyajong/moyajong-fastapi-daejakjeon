from datetime import datetime

from pydantic import BaseModel, Field, field_validator

SYMPTOMS_SUMMARY_MAX_LENGTH = 100


class MedicalRecordCreate(BaseModel):
    patient_id: int = Field(..., description="환자 고유 ID")
    chart_number: str = Field(..., min_length=1, max_length=50, description="진료 차트 넘버")
    symptoms: str = Field(..., min_length=1, description="진료된 증상")


class MedicalRecordListItem(BaseModel):
    id: int
    chart_number: str
    symptoms: str
    created_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("symptoms")
    @classmethod
    def truncate_symptoms(cls, value: str) -> str:
        if len(value) > SYMPTOMS_SUMMARY_MAX_LENGTH:
            return value[:SYMPTOMS_SUMMARY_MAX_LENGTH] + "..."
        return value


class MedicalRecordDetailResponse(BaseModel):
    id: int
    patient_id: int
    chart_number: str
    symptoms: str
    xray_image_url: str | None
    created_at: datetime
