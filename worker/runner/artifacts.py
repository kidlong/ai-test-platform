import os
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.artifact import Artifact
from app.config import settings


async def save_artifacts(run_id: str, artifact_dir: str, db: AsyncSession) -> None:
    for root, _, files in os.walk(artifact_dir):
        for filename in files:
            filepath = os.path.join(root, filename)
            size = os.path.getsize(filepath)
            rel_path = os.path.relpath(filepath, artifact_dir)

            artifact_type = _guess_type(filename)
            artifact = Artifact(
                run_id=run_id,
                type=artifact_type,
                path=filepath,
                size_bytes=size,
            )
            db.add(artifact)

    await db.commit()

    # Upload to S3 if configured
    if settings.artifact_storage == "s3":
        await _upload_to_s3(run_id, artifact_dir, db)


def _guess_type(filename: str) -> str:
    if filename.endswith(".png"):
        return "screenshot"
    elif filename.endswith(".webm"):
        return "video"
    elif filename.endswith(".zip"):
        return "trace"
    elif filename.endswith(".har"):
        return "har"
    elif filename.endswith(".log"):
        return "log"
    return "other"


async def _upload_to_s3(run_id: str, artifact_dir: str, db: AsyncSession) -> None:
    try:
        import boto3

        s3 = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint or None,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
        )

        for root, _, files in os.walk(artifact_dir):
            for filename in files:
                filepath = os.path.join(root, filename)
                s3_key = f"artifacts/{run_id}/{filename}"
                s3.upload_file(filepath, settings.s3_bucket, s3_key)

                # Update artifact records with S3 URL
                result = await db.execute(
                    select(Artifact).where(Artifact.run_id == run_id, Artifact.path == filepath)
                )
                for artifact in result.scalars().all():
                    artifact.url = f"s3://{settings.s3_bucket}/{s3_key}"

        await db.commit()
    except Exception:
        # Fail silently - local artifacts are still available
        pass
