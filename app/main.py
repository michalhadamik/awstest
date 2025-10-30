import boto3
import os
from app import models
from app.schemas import PhotoRead, GalleryRead, GalleryCreate
from app.database import engine, Base, get_db

from fastapi import FastAPI, HTTPException, Depends, UploadFile, File

from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import delete, text

from datetime import datetime, timezone
from typing import List

# AWS S3 setup
S3_BUCKET = os.getenv("S3_BUCKET", "photo-gallery")
S3_ENDPOINT = os.getenv("S3_ENDPOINT", "http://localstack:4566")
s3_client = boto3.client(
    "s3",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "test"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "test"),
    endpoint_url=S3_ENDPOINT,
)

# Ensure bucket exists
try:
    s3_client.head_bucket(Bucket=S3_BUCKET)
except:
    s3_client.create_bucket(Bucket=S3_BUCKET)

UPLOAD_DIR = "uploads"
os.makedirs("uploads", exist_ok=True)

app = FastAPI(title="Gallery API", version="1.0.0")

# create table on startup
@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)           

# routes
@app.post("/galleries", response_model=GalleryRead)
async def create_gallery(gallery: GalleryCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Gallery).where(models.Gallery.name == gallery.name))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Gallery name must be unique")

    new_gallery = models.Gallery(name=gallery.name)
    db.add(new_gallery)
    await db.commit()
    await db.refresh(new_gallery)
    return new_gallery


@app.get("/galleries", response_model=list[GalleryRead])
async def list_galleries(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Gallery))
    return result.scalars().all()   

@app.post("/galleries/{gallery_id}/photos")
async def upload_photos(
    gallery_id: int,
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db)
):
    # Check gallery exists
    result = await db.execute(select(models.Gallery).where(models.Gallery.id == gallery_id))
    gallery = result.scalar_one_or_none()
    if not gallery:
        raise HTTPException(status_code=404, detail="Gallery not found")

    uploaded_photos = []

    for file in files:
        if not file.filename.lower().endswith(".jpg"):
            raise HTTPException(status_code=400, detail=f"{file.filename} is not a .jpg")

        # S3 path
        s3_key = f"galleries/{gallery_id}/original/{file.filename}"

        # Upload to S3
        s3_client.upload_fileobj(file.file, os.environ.get("S3_BUCKET"), s3_key)

        # Save record in DB (thumbnails will be updated by Lambda)
        new_photo = models.Photo(
            original_filename=file.filename,
            upload_at=datetime.now(timezone.utc),
            original_url=f"s3://{os.environ.get('S3_BUCKET')}/{s3_key}",
            gallery_id=gallery_id
        )
        db.add(new_photo)
        await db.commit()
        await db.refresh(new_photo)

        uploaded_photos.append(new_photo)

    return uploaded_photos


@app.get("/galleries/{gallery_id}/photos", response_model=list[PhotoRead])
async def list_photos(gallery_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Photo).where(models.Photo.gallery_id == gallery_id))
    photos = result.scalars().all()
    if not photos:
        raise HTTPException(status_code=404, detail="No photos found in this gallery")
    return photos


@app.delete("/galleries/cleanup", status_code=204)
async def cleanup_galleries(db: AsyncSession = Depends(get_db)):
    # delete all galleries (and cascade photos)
    await db.execute(delete(models.Photo))
    await db.execute(delete(models.Gallery))
    
    await db.commit()

    # reset auto-increment sequences for galleries and photos
    await db.execute(text("ALTER SEQUENCE galleries_id_seq RESTART WITH 1;"))
    await db.execute(text("ALTER SEQUENCE photos_id_seq RESTART WITH 1;"))
    await db.commit()

    return {"message": "All galleries and photos deleted, IDs reset."}