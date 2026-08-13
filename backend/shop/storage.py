from django.conf import settings
import boto3
from botocore.client import Config
from PIL import Image
import io


def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=f"{'https' if settings.MINIO_USE_SSL else 'http'}://{settings.MINIO_ENDPOINT}",
        aws_access_key_id=settings.MINIO_ROOT_USER,
        aws_secret_access_key=settings.MINIO_ROOT_PASSWORD,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )


def ensure_bucket_exists():
    client = get_s3_client()
    bucket = settings.MINIO_BUCKET
    existing = client.list_buckets().get("Buckets", [])
    if not any(b["Name"] == bucket for b in existing):
        client.create_bucket(Bucket=bucket)


def build_public_url(object_key: str) -> str:
    return f"{settings.MINIO_PUBLIC_URL.rstrip('/')}/{settings.MINIO_BUCKET}/{object_key}"


def upload_image(object_key: str, image_bytes: bytes, content_type: str = "image/jpeg") -> str:
    client = get_s3_client()
    ensure_bucket_exists()
    client.put_object(
        Bucket=settings.MINIO_BUCKET,
        Key=object_key,
        Body=image_bytes,
        ContentType=content_type,
    )
    return build_public_url(object_key)


def generate_placeholder_image(
    width: int = 400,
    height: int = 500,
    color: tuple[int, int, int] = (200, 210, 220),
    label: str = "",
) -> bytes:
    image = Image.new("RGB", (width, height), color=color)
    if label:
        from PIL import ImageDraw, ImageFont

        draw = ImageDraw.Draw(image)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
        except OSError:
            font = ImageFont.load_default()
        draw.text((20, height // 2), label[:40], fill=(60, 60, 60), font=font)

    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()
