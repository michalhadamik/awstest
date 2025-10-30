from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.database import Base

class Gallery(Base):
    __tablename__ = "galleries"

    id   = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)

    photos = relationship("Photo", back_populates="gallery", cascade="all, delete")

class Photo(Base):
    __tablename__ = "photos"

    id                = Column(Integer, primary_key=True, index=True)
    original_filename = Column(String)
    description       = Column(String, nullable=True)
    upload_at         = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    original_url      = Column(String)
    thumbnail_250_url = Column(String, nullable=True)
    thumbnail_750_url = Column(String, nullable=True)
    gallery_id        = Column(Integer, ForeignKey("galleries.id"))

    gallery = relationship("Gallery", back_populates="photos")
