from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db.databases import Base

if TYPE_CHECKING:
    from app.models.medical_record import MedicalRecord


class XrayImage(Base):
    __tablename__ = "xray_images"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    record_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("medical_records.id", ondelete="CASCADE"),
        nullable=False,
    )
    uploader_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    image_url: Mapped[str] = mapped_column(
        String(2048), nullable=False, comment="업로드된 X-Ray 이미지 URL"
    )
    shooting_datetime: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="X-Ray 촬영 일시"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC),
        server_default=text("current_timestamp(0)"),
        comment="이미지 등록(업로드) 일시",
    )

    medical_record: Mapped["MedicalRecord"] = relationship(back_populates="xray_images")
