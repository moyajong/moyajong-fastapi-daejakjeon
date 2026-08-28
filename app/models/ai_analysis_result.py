from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.databases import Base
from app.core.db.models import TimestampMixin


class AIAnalysisResult(Base, TimestampMixin):
    """REQ-PRED-* 파트 소유 모델. alembic 스키마 동기화 목적으로 기존 DB 테이블 구조만 반영한다."""

    __tablename__ = "ai_analysis_results"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    record_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("medical_records.id", ondelete="CASCADE"),
        nullable=False,
    )
    is_pneumonia: Mapped[bool] = mapped_column(
        Boolean, nullable=False, comment="AI 모델의 폐렴 여부 예측 결과"
    )
    confidence: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, comment="예측 신뢰도(확률, %)"
    )
    heatmap_url: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="AI가 근거로 삼은 부위를 표시한 히트맵 이미지 URL"
    )
    ai_model: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="분석에 사용된 AI 모델명/버전"
    )
