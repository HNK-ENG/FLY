from django.conf import settings
import boto3
from botocore.client import Config
from PIL import Image
import io


def get_s3_client():
    return boto3.client(
        "s3",
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None,
        region_name=settings.AWS_S3_REGION_NAME,
        config=Config(signature_version="s3v4"),
    )


def build_public_url(object_key: str) -> str:
    if settings.AWS_S3_PUBLIC_URL:
        return f"{settings.AWS_S3_PUBLIC_URL.rstrip('/')}/{object_key}"
    return (
        f"https://{settings.AWS_STORAGE_BUCKET_NAME}.s3."
        f"{settings.AWS_S3_REGION_NAME}.amazonaws.com/{object_key}"
    )


def upload_image(object_key: str, image_bytes: bytes, content_type: str = "image/jpeg") -> str:
    client = get_s3_client()
    client.put_object(
        Bucket=settings.AWS_STORAGE_BUCKET_NAME,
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
