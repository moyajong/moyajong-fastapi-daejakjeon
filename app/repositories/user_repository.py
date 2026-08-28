from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


class UserRepository:
    """REQ-USER-* 파트 소유. 인증 구현 전까지 업로더 조회 등 최소 용도로만 사용."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, user_id: int) -> User | None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_first(self) -> User | None:
        result = await self.db.execute(select(User).order_by(User.id).limit(1))
        return result.scalar_one_or_none()
