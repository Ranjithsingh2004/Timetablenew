import pytest
import pandas as pd
import io

from app.services.parser import (
    parse_csv_bytes,
    validate_parsed_data,
    ParserError,
)


def create_test_csv(data: list[dict]) -> bytes:
    """Helper to create CSV bytes from list of dicts."""
    df = pd.DataFrame(data)
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    return csv_buffer.getvalue().encode("utf-8")


class TestParser:
    """Tests for CSV parser functionality."""

    def test_parse_valid_csv(self):
        """Test parsing a valid CSV with all required fields."""
        data = [
            {
                "Subject": "Mathematics",
                "Lecturer": "Dr. Smith",
                "WeeklyHours": 5,
                "Priority": "high",
            },
            {
                "Subject": "Physics",
                "Lecturer": "Dr. Jones",
                "WeeklyHours": 4,
                "Priority": "medium",
            },
        ]

        csv_bytes = create_test_csv(data)
        result = parse_csv_bytes(csv_bytes)

        assert "subjects" in result
        assert "constraints" in result
        assert len(result["subjects"]) == 2

        # Check first subject
        subject1 = result["subjects"][0]
        assert subject1["subject"] == "Mathematics"
        assert subject1["lecturer"] == "Dr. Smith"
        assert subject1["weekly_hours"] == 5.0
        assert subject1["priority"] == "high"

    def test_parse_with_optional_fields(self):
        """Test parsing CSV with optional fields."""
        data = [
            {
                "Subject": "Computer Science",
                "Lecturer": "Prof. Johnson",
                "LecturerID": "L001",
                "WeeklyHours": 6,
                "Priority": "high",
                "PreferredDays": "Monday,Wednesday,Friday",
                "Topics": "Algorithms,Data Structures",
            }
        ]

        csv_bytes = create_test_csv(data)
        result = parse_csv_bytes(csv_bytes)

        subject = result["subjects"][0]
        assert subject["lecturer_id"] == "L001"
        assert subject["preferred_days"] == ["Monday", "Wednesday", "Friday"]
        assert subject["topics"] == ["Algorithms", "Data Structures"]

    def test_parse_missing_required_column(self):
        """Test that parser raises error when required column is missing."""
        data = [
            {
                "Subject": "Mathematics",
                # Missing Lecturer and WeeklyHours
            }
        ]

        csv_bytes = create_test_csv(data)

        with pytest.raises(ParserError) as exc_info:
            parse_csv_bytes(csv_bytes)

        assert "Missing required columns" in str(exc_info.value)

    def test_parse_empty_csv(self):
        """Test that parser handles empty CSV appropriately."""
        csv_bytes = b""

        with pytest.raises(ParserError) as exc_info:
            parse_csv_bytes(csv_bytes)

        assert "empty" in str(exc_info.value).lower()

    def test_parse_generates_lecturer_id(self):
        """Test that parser generates lecturer ID if not provided."""
        data = [
            {
                "Subject": "Chemistry",
                "Lecturer": "Dr. Brown",
                "WeeklyHours": 3,
            }
        ]

        csv_bytes = create_test_csv(data)
        result = parse_csv_bytes(csv_bytes)

        subject = result["subjects"][0]
        assert "lecturer_id" in subject
        assert subject["lecturer_id"].startswith("L")

    def test_parse_default_priority(self):
        """Test that parser assigns default priority if not provided."""
        data = [
            {
                "Subject": "History",
                "Lecturer": "Dr. Wilson",
                "WeeklyHours": 2,
            }
        ]

        csv_bytes = create_test_csv(data)
        result = parse_csv_bytes(csv_bytes)

        subject = result["subjects"][0]
        assert subject["priority"] == "medium"

    def test_parse_invalid_priority(self):
        """Test that invalid priority defaults to medium."""
        data = [
            {
                "Subject": "Art",
                "Lecturer": "Ms. Davis",
                "WeeklyHours": 2,
                "Priority": "super_urgent",  # Invalid
            }
        ]

        csv_bytes = create_test_csv(data)
        result = parse_csv_bytes(csv_bytes)

        subject = result["subjects"][0]
        assert subject["priority"] == "medium"

    def test_validate_parsed_data_valid(self):
        """Test validation of valid parsed data."""
        parsed_data = {
            "subjects": [
                {
                    "subject": "Math",
                    "lecturer": "Dr. Smith",
                    "weekly_hours": 5,
                    "priority": "high",
                }
            ],
            "constraints": {},
        }

        # Should not raise
        validate_parsed_data(parsed_data)

    def test_validate_parsed_data_no_subjects(self):
        """Test validation fails when no subjects."""
        parsed_data = {
            "subjects": [],
            "constraints": {},
        }

        with pytest.raises(ParserError) as exc_info:
            validate_parsed_data(parsed_data)

        assert "No subjects" in str(exc_info.value)

    def test_validate_parsed_data_invalid_hours(self):
        """Test validation fails for invalid weekly hours."""
        parsed_data = {
            "subjects": [
                {
                    "subject": "Math",
                    "lecturer": "Dr. Smith",
                    "weekly_hours": 0,  # Invalid
                    "priority": "high",
                }
            ],
            "constraints": {},
        }

        with pytest.raises(ParserError) as exc_info:
            validate_parsed_data(parsed_data)

        assert "invalid weekly_hours" in str(exc_info.value)

    def test_parse_constraints_defaults(self):
        """Test that default constraints are set correctly."""
        data = [
            {
                "Subject": "English",
                "Lecturer": "Mr. Taylor",
                "WeeklyHours": 4,
            }
        ]

        csv_bytes = create_test_csv(data)
        result = parse_csv_bytes(csv_bytes)

        constraints = result["constraints"]
        assert constraints["max_hours_per_day"] == 8
        assert "Monday" in constraints["available_days"]
        assert constraints["start_time"] == "09:00"
        assert constraints["end_time"] == "17:00"
        assert constraints["slot_duration_minutes"] == 60
