import boto3
from PIL import Image
from io import BytesIO
import os
import requests


THUMBNAIL_SIZES = [(250, 250), (750, 750)]

API_BASE = os.getenv("API_BASE", "http://host.docker.internal:8000")


AWS_REGION = os.getenv("AWS_REGION", "eu-central-1")
LOCALSTACK_URL = os.getenv("S3_ENDPOINT_URL", "http://localhost:4566")
S3_BUCKET = os.getenv("S3_BUCKET", "photo-gallery")
S3_ROOT = os.getenv("S3_ROOT", "galleries")

s3 = boto3.client("s3", endpoint_url=LOCALSTACK_URL)

def _public_url(key: str) -> str:
    base = LOCALSTACK_URL.rstrip("/")
    return f"{base}/{S3_BUCKET}/{key}"

def _resize(image_bytes: bytes, size: tuple[int, int]) -> bytes:
    image = Image.open(BytesIO(image_bytes))
    image.thumbnail(size)
    out = BytesIO()
    image.save(out, format="JPEG", quality=90)
    out.seek(0)
    return out.getvalue()

def handler(event, context):
    print("Event received:", event)

    for record in event.get("Records", []):
        key = record["s3"]["object"]["key"]

        parts = key.split("/")
        if len(parts) < 4 or parts[0] != S3_ROOT or parts[2] != "original" or not key.lower().endswith(".jpg"):
            print("Skipping key:", key)
            continue

        gallery_id = parts[1]
        filename = parts[-1]

        original = s3.get_object(Bucket=S3_BUCKET, Key=key)["Body"].read()

        thumb_urls = {}
        for (w, h) in THUMBNAIL_SIZES:
            bytes_out = _resize(original, (w, h))
            thumb_key = f"{S3_ROOT}/{gallery_id}/thumbnails/{w}x{h}/{filename}"
            s3.put_object(Bucket=S3_BUCKET, Key=thumb_key, Body=bytes_out, ContentType="image/jpeg")
            thumb_urls[f"{w}x{h}"] = _public_url(thumb_key)

        try:
            photos = requests.get(f"{API_BASE}/galleries/{gallery_id}", timeout=5).json()
        except Exception as e:
            print("Error calling API to list photos:", e)
            continue

        match = next((p for p in photos if p.get("original_filename") == filename), None)
        if not match:
            print(f"Photo not found in API for gallery {gallery_id} and filename {filename}")
            continue

        photo_id = match["id"]

        try:
            requests.post(
                f"{API_BASE}/galleries/photos/{photo_id}/thumbnails",
                data={
                    "thumb250": thumb_urls.get("250x250"),
                    "thumb750": thumb_urls.get("750x750"),
                },
                timeout=5,
            )
            print(f"Updated photo {photo_id} with thumbnails")
        except Exception as e:
            print("Error updating thumbnails in API:", e)

    return {"status": "ok"}