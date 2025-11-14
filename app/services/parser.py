import io
from typing import Dict, Any, List
import pandas as pd

from app.core.logging_config import get_logger

logger = get_logger(__name__)


class ParserError(Exception):
    """Exception raised when CSV parsing fails."""

    pass


def parse_csv_bytes(csv_bytes: bytes) -> Dict[str, Any]:
    """
    Parse CSV bytes into structured data for timetable generation.

    Expected CSV columns (flexible):
    - Subject: Subject name
    - Class: Class/Section name (e.g., CSE-A, Year-1) (optional)
    - Lecturer: Lecturer name
    - LecturerID: Unique lecturer identifier (optional)
    - WeeklyHours: Hours per week for this subject
    - Priority: high/medium/low (optional, defaults to medium)
    - PreferredDays: Comma-separated days (optional)
    - Topics: Comma-separated topics (optional)

    Args:
        csv_bytes: Raw CSV file bytes

    Returns:
        Dictionary with 'subjects' list and 'constraints' dict

    Raises:
        ParserError: If CSV cannot be parsed or is invalid
    """
    logger.info("Parsing CSV input")

    try:
        # Read CSV into DataFrame
        df = pd.read_csv(io.BytesIO(csv_bytes))

        logger.debug(f"CSV loaded: {len(df)} rows, {len(df.columns)} columns")
        logger.debug(f"Columns: {list(df.columns)}")

        # Validate required columns
        required_columns = ["Subject", "Lecturer", "WeeklyHours"]
        missing_columns = [col for col in required_columns if col not in df.columns]

        if missing_columns:
            raise ParserError(
                f"Missing required columns: {', '.join(missing_columns)}. "
                f"Required: {', '.join(required_columns)}"
            )

        # Parse subjects
        subjects = []
        for idx, row in df.iterrows():
            try:
                subject_data = {
                    "subject": str(row["Subject"]).strip(),
                    "lecturer": str(row["Lecturer"]).strip(),
                    "weekly_hours": float(row["WeeklyHours"]),
                }

                # Optional fields
                if "Class" in df.columns and pd.notna(row.get("Class")):
                    subject_data["class"] = str(row["Class"]).strip()
                else:
                    subject_data["class"] = "General"

                if "LecturerID" in df.columns and pd.notna(row.get("LecturerID")):
                    subject_data["lecturer_id"] = str(row["LecturerID"]).strip()
                else:
                    # Generate ID from name
                    subject_data["lecturer_id"] = (
                        "L" + str(row["Lecturer"]).strip().replace(" ", "")[:10].upper()
                    )

                if "Priority" in df.columns and pd.notna(row.get("Priority")):
                    priority = str(row["Priority"]).strip().lower()
                    if priority not in ["high", "medium", "low"]:
                        priority = "medium"
                    subject_data["priority"] = priority
                else:
                    subject_data["priority"] = "medium"

                if "PreferredDays" in df.columns and pd.notna(row.get("PreferredDays")):
                    days = str(row["PreferredDays"]).split(",")
                    subject_data["preferred_days"] = [d.strip() for d in days]

                if "Topics" in df.columns and pd.notna(row.get("Topics")):
                    topics = str(row["Topics"]).split(",")
                    subject_data["topics"] = [t.strip() for t in topics]
                else:
                    subject_data["topics"] = []

                subjects.append(subject_data)

            except Exception as e:
                logger.warning(f"Error parsing row {idx}: {str(e)}, skipping")
                continue

        if not subjects:
            raise ParserError("No valid subjects found in CSV")

        logger.info(f"Parsed {len(subjects)} subjects successfully")

        # Parse or set default constraints
        constraints = {
            "max_hours_per_day": 8,
            "available_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
            "start_time": "09:00",
            "end_time": "17:00",
            "slot_duration_minutes": 60,
        }

        # Check if constraints are provided in CSV (as separate rows or columns)
        # For simplicity, using defaults here; can be extended to read from CSV

        return {
            "subjects": subjects,
            "constraints": constraints,
        }

    except pd.errors.EmptyDataError:
        logger.error("Empty CSV file")
        raise ParserError("CSV file is empty")

    except pd.errors.ParserError as e:
        logger.error(f"CSV parsing error: {str(e)}")
        raise ParserError(f"Invalid CSV format: {str(e)}")

    except Exception as e:
        logger.error(f"Unexpected error parsing CSV: {str(e)}", exc_info=True)
        raise ParserError(f"Failed to parse CSV: {str(e)}")


def validate_parsed_data(parsed_data: Dict[str, Any]) -> None:
    """
    Validate parsed data structure and contents.

    Args:
        parsed_data: Dictionary from parse_csv_bytes

    Raises:
        ParserError: If data is invalid
    """
    if "subjects" not in parsed_data:
        raise ParserError("Parsed data missing 'subjects' field")

    if not isinstance(parsed_data["subjects"], list):
        raise ParserError("'subjects' must be a list")

    if len(parsed_data["subjects"]) == 0:
        raise ParserError("No subjects found in input data")

    # Validate each subject
    for i, subject in enumerate(parsed_data["subjects"]):
        if "weekly_hours" in subject and subject["weekly_hours"] <= 0:
            raise ParserError(f"Subject {i} has invalid weekly_hours: {subject['weekly_hours']}")

    logger.debug("Parsed data validation passed")
