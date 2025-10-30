from pydantic import BaseModel
from datetime import datetime

class GalleryCreate(BaseModel):
    name: str

class GalleryRead(BaseModel):
    id: int
    name: str

    class Config:
        orm_mode = True  

class PhotoRead(BaseModel):
    id: int
    original_filename: str
    description: str | None = None
    upload_at: datetime
    original_url: str
    gallery_id: int

    class Config:
        orm_mode = True   