import io
import zipfile
from typing import Optional

from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.logging_config import get_logger
from app.services.scheduler import generate_all_timetables, SchedulerError
from app.core.config import get_settings

logger = get_logger(__name__)
router = APIRouter()


class GenerateOptions(BaseModel):
    """Optional parameters for timetable generation."""

    target_hours: Optional[int] = Field(
        None, ge=1, le=168, description="Target total hours for the timetable"
    )


@router.post("/generate")
async def generate_timetable_endpoint(
    file: UploadFile = File(..., description="CSV file with scheduling requirements"),
) -> StreamingResponse:
    """
    Generate all timetables from uploaded CSV file.

    Args:
        file: CSV file containing subjects, lecturers, hours, preferences, etc.

    Returns:
        StreamingResponse with ZIP file containing:
        - master_timetable.csv: Complete timetable for all classes
        - class_wise_timetables.csv: Separate timetables for each class
        - lecturer_wise_timetables.csv: Separate timetables for each lecturer

    Raises:
        HTTPException: 400 for invalid input, 500 for processing errors
    """
    settings = get_settings()
    logger.info(f"Received timetable generation request: {file.filename}")

    # Validate file type
    if not file.filename or not file.filename.lower().endswith(".csv"):
        logger.warning(f"Invalid file type uploaded: {file.filename}")
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Please upload a CSV file.",
        )

    try:
        # Read file contents
        contents = await file.read()
        file_size_mb = len(contents) / (1024 * 1024)

        logger.debug(f"File size: {file_size_mb:.2f} MB")

        # Validate file size
        if file_size_mb > settings.MAX_UPLOAD_SIZE_MB:
            logger.warning(f"File too large: {file_size_mb:.2f} MB")
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size is {settings.MAX_UPLOAD_SIZE_MB} MB.",
            )

        # Validate file is not empty
        if len(contents) == 0:
            logger.warning("Empty file uploaded")
            raise HTTPException(
                status_code=400,
                detail="File is empty. Please upload a valid CSV file.",
            )

        # Generate all timetables (master, class-wise, lecturer-wise)
        logger.info("Starting comprehensive timetable generation")
        timetables = generate_all_timetables(contents)
        logger.info("All timetables generated successfully")

        # Create ZIP file containing all three timetables
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            zip_file.writestr("master_timetable.csv", timetables["master"])
            zip_file.writestr("class_wise_timetables.csv", timetables["class_wise"])
            zip_file.writestr("lecturer_wise_timetables.csv", timetables["lecturer_wise"])

        zip_buffer.seek(0)

        # Create streaming response
        response = StreamingResponse(
            iter([zip_buffer.getvalue()]),
            media_type="application/zip",
            headers={
                "Content-Disposition": "attachment; filename=timetables_generated.zip"
            },
        )

        return response

    except SchedulerError as e:
        logger.error(f"Scheduler error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate timetable: {str(e)}",
        )

    except ValueError as e:
        logger.error(f"Validation error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=400,
            detail=f"Invalid input data: {str(e)}",
        )

    except Exception as e:
        logger.error(f"Unexpected error during timetable generation: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred. Please check the logs for details.",
        )

    finally:
        await file.close()


@router.get("/health")
async def health_check():
    """
    Health check endpoint.

    Returns:
        Status message indicating service health
    """
    return {"status": "healthy", "service": "timetable-agent"}
