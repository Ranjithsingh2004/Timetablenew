from typing import Dict, Any, List
import pandas as pd
import io

from app.core.logging_config import get_logger

logger = get_logger(__name__)


class FormatterError(Exception):
    """Exception raised when formatting fails."""

    pass


def format_timetable_to_csv(timetable_data: Dict[str, Any]) -> bytes:
    """
    Convert LLM-generated timetable JSON to CSV bytes.

    Args:
        timetable_data: Dictionary with 'timetable' and 'unscheduled' arrays

    Returns:
        CSV file as bytes

    Raises:
        FormatterError: If formatting fails
    """
    logger.info("Formatting timetable to CSV")

    try:
        timetable_entries = timetable_data.get("timetable", [])
        unscheduled_entries = timetable_data.get("unscheduled", [])

        if not timetable_entries:
            logger.warning("No timetable entries to format")

        # Convert timetable entries to DataFrame
        timetable_rows = []
        for entry in timetable_entries:
            row = {
                "Day": entry.get("day", ""),
                "Start": entry.get("start", ""),
                "End": entry.get("end", ""),
                "Subject": entry.get("subject", ""),
                "Class": entry.get("class", "General"),
                "Lecturer": entry.get("lecturer_name", entry.get("lecturer", "")),
                "LecturerID": entry.get("lecturer_id", ""),
                "Room": entry.get("room", "TBA"),
                "Topics": ", ".join(entry.get("topics", [])),
                "Duration (minutes)": entry.get("duration_minutes", 60),
            }
            timetable_rows.append(row)

        df_timetable = pd.DataFrame(timetable_rows)

        logger.debug(f"Created timetable DataFrame: {len(df_timetable)} rows")

        # Create CSV in memory
        csv_buffer = io.StringIO()

        # Write main timetable
        df_timetable.to_csv(csv_buffer, index=False)

        # Add unscheduled items if any
        if unscheduled_entries:
            csv_buffer.write("\n\n")
            csv_buffer.write("UNSCHEDULED ITEMS\n")

            unscheduled_rows = []
            for entry in unscheduled_entries:
                row = {
                    "Item": entry.get("item", ""),
                    "Reason": entry.get("reason", ""),
                }
                unscheduled_rows.append(row)

            df_unscheduled = pd.DataFrame(unscheduled_rows)
            df_unscheduled.to_csv(csv_buffer, index=False)

            logger.debug(f"Added {len(unscheduled_entries)} unscheduled items")

        # Get CSV bytes
        csv_string = csv_buffer.getvalue()
        csv_bytes = csv_string.encode("utf-8")

        logger.info(f"CSV formatted successfully: {len(csv_bytes)} bytes")

        return csv_bytes

    except Exception as e:
        logger.error(f"Error formatting timetable to CSV: {str(e)}", exc_info=True)
        raise FormatterError(f"Failed to format timetable: {str(e)}")


def format_timetable_to_dataframe(timetable_data: Dict[str, Any]) -> pd.DataFrame:
    """
    Convert LLM-generated timetable JSON to pandas DataFrame for display.

    Args:
        timetable_data: Dictionary with 'timetable' array

    Returns:
        pandas DataFrame with timetable entries

    Raises:
        FormatterError: If formatting fails
    """
    logger.debug("Formatting timetable to DataFrame")

    try:
        timetable_entries = timetable_data.get("timetable", [])

        if not timetable_entries:
            return pd.DataFrame()

        timetable_rows = []
        for entry in timetable_entries:
            row = {
                "Day": entry.get("day", ""),
                "Start": entry.get("start", ""),
                "End": entry.get("end", ""),
                "Subject": entry.get("subject", ""),
                "Lecturer": entry.get("lecturer_name", entry.get("lecturer", "")),
                "Room": entry.get("room", "TBA"),
                "Duration": f"{entry.get('duration_minutes', 60)} min",
            }
            timetable_rows.append(row)

        df = pd.DataFrame(timetable_rows)

        logger.debug(f"Created DataFrame with {len(df)} rows")

        return df

    except Exception as e:
        logger.error(f"Error formatting timetable to DataFrame: {str(e)}", exc_info=True)
        raise FormatterError(f"Failed to format timetable: {str(e)}")


def generate_class_wise_timetables(timetable_data: Dict[str, Any]) -> bytes:
    """
    Generate separate timetables for each class from the master timetable.

    Args:
        timetable_data: Dictionary with 'timetable' array

    Returns:
        CSV bytes with class-wise timetables (all classes in one CSV with Class column)

    Raises:
        FormatterError: If formatting fails
    """
    logger.info("Generating class-wise timetables")

    try:
        timetable_entries = timetable_data.get("timetable", [])

        if not timetable_entries:
            logger.warning("No timetable entries for class-wise generation")
            return b"No timetable entries available"

        # Group by class and create rows
        all_rows = []
        for entry in timetable_entries:
            class_name = entry.get("class", "General")
            row = {
                "Class": class_name,
                "Day": entry.get("day", ""),
                "Start": entry.get("start", ""),
                "End": entry.get("end", ""),
                "Subject": entry.get("subject", ""),
                "Lecturer": entry.get("lecturer_name", entry.get("lecturer", "")),
                "LecturerID": entry.get("lecturer_id", ""),
                "Room": entry.get("room", "TBA"),
                "Topics": ", ".join(entry.get("topics", [])),
                "Duration (min)": entry.get("duration_minutes", 60),
            }
            all_rows.append(row)

        # Sort by class, then day, then time
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        all_rows.sort(key=lambda x: (
            x["Class"],
            day_order.index(x["Day"]) if x["Day"] in day_order else 999,
            x["Start"]
        ))

        # Create DataFrame and convert to CSV
        df = pd.DataFrame(all_rows)
        csv_string = df.to_csv(index=False)
        csv_bytes = csv_string.encode("utf-8")

        logger.info(f"Generated class-wise timetables with {len(all_rows)} entries")

        return csv_bytes

    except Exception as e:
        logger.error(f"Error generating class-wise timetables: {str(e)}", exc_info=True)
        raise FormatterError(f"Failed to generate class-wise timetables: {str(e)}")


def generate_lecturer_wise_timetables(timetable_data: Dict[str, Any]) -> bytes:
    """
    Generate separate timetables for each lecturer from the master timetable.

    Args:
        timetable_data: Dictionary with 'timetable' array

    Returns:
        CSV bytes with lecturer-wise timetables (all lecturers in one CSV with Lecturer columns)

    Raises:
        FormatterError: If formatting fails
    """
    logger.info("Generating lecturer-wise timetables")

    try:
        timetable_entries = timetable_data.get("timetable", [])

        if not timetable_entries:
            logger.warning("No timetable entries for lecturer-wise generation")
            return b"No timetable entries available"

        # Create rows for all lecturers
        all_rows = []
        for entry in timetable_entries:
            lecturer_name = entry.get("lecturer_name", entry.get("lecturer", "TBA"))
            lecturer_id = entry.get("lecturer_id", "")

            row = {
                "Lecturer": lecturer_name,
                "LecturerID": lecturer_id,
                "Day": entry.get("day", ""),
                "Start": entry.get("start", ""),
                "End": entry.get("end", ""),
                "Subject": entry.get("subject", ""),
                "Class": entry.get("class", "General"),
                "Room": entry.get("room", "TBA"),
                "Topics": ", ".join(entry.get("topics", [])),
                "Duration (min)": entry.get("duration_minutes", 60),
            }
            all_rows.append(row)

        # Sort by lecturer, then day, then time
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
        all_rows.sort(key=lambda x: (
            x["Lecturer"],
            x["LecturerID"],
            day_order.index(x["Day"]) if x["Day"] in day_order else 999,
            x["Start"]
        ))

        # Create DataFrame and convert to CSV
        df = pd.DataFrame(all_rows)
        csv_string = df.to_csv(index=False)
        csv_bytes = csv_string.encode("utf-8")

        logger.info(f"Generated lecturer-wise timetables with {len(all_rows)} entries")

        return csv_bytes

    except Exception as e:
        logger.error(f"Error generating lecturer-wise timetables: {str(e)}", exc_info=True)
        raise FormatterError(f"Failed to generate lecturer-wise timetables: {str(e)}")
