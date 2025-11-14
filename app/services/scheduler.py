from typing import Dict, Any

from app.core.logging_config import get_logger
from app.services.parser import parse_csv_bytes, validate_parsed_data, ParserError
from app.services.formatter import (
    format_timetable_to_csv,
    generate_class_wise_timetables,
    generate_lecturer_wise_timetables,
    FormatterError
)
from app.llm.client import get_llm_client, LLMResponseError

logger = get_logger(__name__)


class SchedulerError(Exception):
    """Exception raised when scheduling fails."""

    pass


def generate_timetable(csv_bytes: bytes) -> bytes:
    """
    Orchestrate timetable generation from CSV input to CSV output.

    Steps:
    1. Parse CSV input
    2. Validate parsed data
    3. Call LLM to generate timetable JSON
    4. Format JSON to CSV
    5. Return CSV bytes

    Args:
        csv_bytes: Raw CSV file bytes

    Returns:
        Generated timetable as CSV bytes

    Raises:
        SchedulerError: If any step fails
    """
    logger.info("Starting timetable generation process")

    try:
        # Step 1: Parse CSV
        logger.debug("Step 1: Parsing CSV input")
        parsed_data = parse_csv_bytes(csv_bytes)

        # Step 2: Validate parsed data
        logger.debug("Step 2: Validating parsed data")
        validate_parsed_data(parsed_data)

        # Step 3: Generate timetable with LLM
        logger.debug("Step 3: Generating timetable with LLM")
        llm_client = get_llm_client()
        timetable_json = llm_client.generate_timetable_json(parsed_data)

        # Step 4: Format to CSV
        logger.debug("Step 4: Formatting timetable to CSV")
        csv_output = format_timetable_to_csv(timetable_json)

        logger.info("Timetable generation process completed successfully")

        return csv_output

    except ParserError as e:
        logger.error(f"Parser error: {str(e)}")
        raise SchedulerError(f"Failed to parse input CSV: {str(e)}")

    except LLMResponseError as e:
        logger.error(f"LLM error: {str(e)}")
        raise SchedulerError(f"Failed to generate timetable with LLM: {str(e)}")

    except FormatterError as e:
        logger.error(f"Formatter error: {str(e)}")
        raise SchedulerError(f"Failed to format timetable output: {str(e)}")

    except Exception as e:
        logger.error(f"Unexpected error in scheduler: {str(e)}", exc_info=True)
        raise SchedulerError(f"Unexpected error during timetable generation: {str(e)}")


def generate_all_timetables(csv_bytes: bytes) -> Dict[str, bytes]:
    """
    Generate master, class-wise, and lecturer-wise timetables.

    Args:
        csv_bytes: Raw CSV file bytes

    Returns:
        Dictionary with keys 'master', 'class_wise', 'lecturer_wise' containing CSV bytes

    Raises:
        SchedulerError: If any step fails
    """
    logger.info("Starting comprehensive timetable generation (master + class-wise + lecturer-wise)")

    try:
        # Step 1: Parse CSV
        logger.debug("Step 1: Parsing CSV input")
        parsed_data = parse_csv_bytes(csv_bytes)

        # Step 2: Validate parsed data
        logger.debug("Step 2: Validating parsed data")
        validate_parsed_data(parsed_data)

        # Step 3: Generate timetable with LLM
        logger.debug("Step 3: Generating timetable with LLM")
        llm_client = get_llm_client()
        timetable_json = llm_client.generate_timetable_json(parsed_data)

        # Step 4: Format to different types
        logger.debug("Step 4: Formatting master timetable")
        master_csv = format_timetable_to_csv(timetable_json)

        logger.debug("Step 5: Generating class-wise timetables")
        class_wise_csv = generate_class_wise_timetables(timetable_json)

        logger.debug("Step 6: Generating lecturer-wise timetables")
        lecturer_wise_csv = generate_lecturer_wise_timetables(timetable_json)

        logger.info("All timetables generated successfully")

        return {
            "master": master_csv,
            "class_wise": class_wise_csv,
            "lecturer_wise": lecturer_wise_csv,
        }

    except ParserError as e:
        logger.error(f"Parser error: {str(e)}")
        raise SchedulerError(f"Failed to parse input CSV: {str(e)}")

    except LLMResponseError as e:
        logger.error(f"LLM error: {str(e)}")
        raise SchedulerError(f"Failed to generate timetable with LLM: {str(e)}")

    except FormatterError as e:
        logger.error(f"Formatter error: {str(e)}")
        raise SchedulerError(f"Failed to format timetable output: {str(e)}")

    except Exception as e:
        logger.error(f"Unexpected error in scheduler: {str(e)}", exc_info=True)
        raise SchedulerError(f"Unexpected error during timetable generation: {str(e)}")
