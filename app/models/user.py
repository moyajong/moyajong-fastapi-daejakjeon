from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.databases import Base
from app.core.db.models import TimestampMixin


class User(Base, TimestampMixin):
    """REQ-USER-* 파트 소유 모델. xray_images.uploader_id FK 참조 및 alembic 스키마 동기화 목적으로
    기존 DB에 이미 적용되어 있는 테이블 구조를 그대로 반영만 한다 (인증/가입 로직은 이 Stage 범위 밖)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    hashed_password: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="평문 저장 X -> 해시화 된 비밀번호 저장"
    )
    name: Mapped[str] = mapped_column(String(20), nullable=False)
    phone_number: Mapped[str] = mapped_column(
        String(20), nullable=False, unique=True, comment="유저 휴대폰 번호"
    )
    gender: Mapped[str] = mapped_column(String(10), nullable=False, comment="성별 선택")
    department: Mapped[str] = mapped_column(String(20), nullable=False, comment="부서 선택")
    role: Mapped[str] = mapped_column(String(20), nullable=False, comment="부여된 역할 권한")
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, comment="계정 활성화 여부"
    )
