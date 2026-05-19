import os
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.artifact import Artifact


async def save_artifacts(run_id: str, artifact_dir: str, db: AsyncSession) -> None:
    for root, _, files in os.walk(artifact_dir):
        for filename in files:
            filepath = os.path.join(root, filename)
            size = os.path.getsize(filepath)

            artifact_type = _guess_type(filename)
            artifact = Artifact(
                run_id=run_id,
                type=artifact_type,
                path=filepath,
                size_bytes=size,
            )
            db.add(artifact)

    await db.commit()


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
