from sqlalchemy.ext.asyncio import AsyncSession

from app.models import XrayImage


class XrayImageRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **fields) -> XrayImage:
        xray_image = XrayImage(**fields)
        self.db.add(xray_image)
        await self.db.commit()
        await self.db.refresh(xray_image)
        return xray_image
