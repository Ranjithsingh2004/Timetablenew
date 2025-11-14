import pytest
import json
from unittest.mock import Mock, patch

from app.llm.client import LLMClient, LLMResponseError


class TestJSONParsing:
    """Tests for LLM JSON response parsing."""

    @pytest.fixture
    def mock_client(self, monkeypatch):
        """Create a mock LLM client without initializing the actual LLM."""
        # Set valid API key for testing
        monkeypatch.setenv("GEMINI_API_KEY", "test_valid_key")

        with patch('app.llm.client.ChatGoogleGenerativeAI'):
            # Reset settings to pick up new env var
            import app.core.config
            app.core.config._settings = None

            client = LLMClient()
            return client

    def test_extract_json_from_clean_response(self, mock_client):
        """Test extracting JSON from clean response without code fences."""
        client = mock_client

        response_text = '''
        {
          "timetable": [
            {
              "day": "Monday",
              "start": "09:00",
              "end": "10:00",
              "subject": "Mathematics",
              "lecturer_id": "L001",
              "lecturer_name": "Dr. Smith",
              "room": "Room 101",
              "topics": ["Calculus"],
              "duration_minutes": 60,
              "slot_id": "MON_0900_MATH"
            }
          ],
          "unscheduled": []
        }
        '''

        result = client._extract_json_from_response(response_text)

        assert "timetable" in result
        assert "unscheduled" in result
        assert len(result["timetable"]) == 1
        assert result["timetable"][0]["subject"] == "Mathematics"

    def test_extract_json_with_markdown_fences(self, mock_client):
        """Test extracting JSON wrapped in markdown code fences."""
        client = mock_client

        response_text = '''
        Here is the timetable:

        ```json
        {
          "timetable": [
            {
              "day": "Tuesday",
              "start": "10:00",
              "end": "11:00",
              "subject": "Physics",
              "lecturer_id": "L002",
              "lecturer_name": "Dr. Jones",
              "room": "Lab 1",
              "topics": ["Mechanics"],
              "duration_minutes": 60,
              "slot_id": "TUE_1000_PHYS"
            }
          ],
          "unscheduled": []
        }
        ```

        This schedule is optimal.
        '''

        result = client._extract_json_from_response(response_text)

        assert "timetable" in result
        assert len(result["timetable"]) == 1
        assert result["timetable"][0]["subject"] == "Physics"

    def test_extract_json_with_plain_code_fences(self, mock_client):
        """Test extracting JSON with plain code fences (no json specifier)."""
        client = mock_client

        response_text = '''
        ```
        {
          "timetable": [
            {
              "day": "Wednesday",
              "start": "14:00",
              "end": "15:00",
              "subject": "Chemistry",
              "lecturer_id": "L003",
              "lecturer_name": "Dr. Brown",
              "room": "Lab 2",
              "topics": ["Organic Chemistry"],
              "duration_minutes": 60,
              "slot_id": "WED_1400_CHEM"
            }
          ],
          "unscheduled": []
        }
        ```
        '''

        result = client._extract_json_from_response(response_text)

        assert "timetable" in result
        assert result["timetable"][0]["subject"] == "Chemistry"

    def test_extract_json_no_json_found(self, mock_client):
        """Test error when no JSON is found in response."""
        client = mock_client

        response_text = "This is just plain text with no JSON."

        with pytest.raises(LLMResponseError) as exc_info:
            client._extract_json_from_response(response_text)

        assert "No JSON object found" in str(exc_info.value)

    def test_extract_json_invalid_json(self, mock_client):
        """Test error when JSON is malformed."""
        client = mock_client

        response_text = '''
        {
          "timetable": [
            {
              "day": "Monday",
              "subject": "Math",
            }
          ],
          "extra_comma": "causes error",
        }
        '''

        with pytest.raises(LLMResponseError) as exc_info:
            client._extract_json_from_response(response_text)

        assert ("Invalid JSON" in str(exc_info.value) or
                "No JSON" in str(exc_info.value))

    def test_validate_response_structure_valid(self, mock_client):
        """Test validation of valid response structure."""
        client = mock_client

        data = {
            "timetable": [
                {
                    "day": "Monday",
                    "start": "09:00",
                    "end": "10:00",
                    "subject": "Math",
                }
            ],
            "unscheduled": [],
        }

        # Should not raise
        client._validate_response_structure(data)

    def test_validate_response_structure_missing_timetable(self, mock_client):
        """Test validation fails when timetable field is missing."""
        client = mock_client

        data = {
            "unscheduled": [],
        }

        with pytest.raises(LLMResponseError) as exc_info:
            client._validate_response_structure(data)

        assert "missing 'timetable' field" in str(exc_info.value)

    def test_validate_response_structure_timetable_not_list(self, mock_client):
        """Test validation fails when timetable is not a list."""
        client = mock_client

        data = {
            "timetable": "not a list",
            "unscheduled": [],
        }

        with pytest.raises(LLMResponseError) as exc_info:
            client._validate_response_structure(data)

        assert "'timetable' must be a list" in str(exc_info.value)

    def test_validate_response_structure_missing_required_field(self, mock_client):
        """Test validation fails when timetable entry missing required field."""
        client = mock_client

        data = {
            "timetable": [
                {
                    "day": "Monday",
                    "start": "09:00",
                    # Missing 'end' and 'subject'
                }
            ],
            "unscheduled": [],
        }

        with pytest.raises(LLMResponseError) as exc_info:
            client._validate_response_structure(data)

        assert "missing required field" in str(exc_info.value)

    def test_validate_response_structure_adds_unscheduled(self, mock_client):
        """Test validation adds empty unscheduled list if missing."""
        client = mock_client

        data = {
            "timetable": [
                {
                    "day": "Monday",
                    "start": "09:00",
                    "end": "10:00",
                    "subject": "Math",
                }
            ],
            # Missing 'unscheduled'
        }

        # Should not raise, and should add unscheduled
        client._validate_response_structure(data)

        assert "unscheduled" in data
        assert data["unscheduled"] == []

    def test_parse_multiple_timetable_entries(self, mock_client):
        """Test parsing response with multiple timetable entries."""
        client = mock_client

        response_text = '''
        {
          "timetable": [
            {
              "day": "Monday",
              "start": "09:00",
              "end": "10:00",
              "subject": "Math",
              "lecturer_id": "L001",
              "lecturer_name": "Dr. Smith",
              "room": "101",
              "topics": [],
              "duration_minutes": 60,
              "slot_id": "MON_09_MATH"
            },
            {
              "day": "Monday",
              "start": "10:00",
              "end": "11:00",
              "subject": "Physics",
              "lecturer_id": "L002",
              "lecturer_name": "Dr. Jones",
              "room": "102",
              "topics": [],
              "duration_minutes": 60,
              "slot_id": "MON_10_PHYS"
            }
          ],
          "unscheduled": [
            {
              "reason": "No available time slot",
              "item": "Advanced Chemistry"
            }
          ]
        }
        '''

        result = client._extract_json_from_response(response_text)

        assert len(result["timetable"]) == 2
        assert len(result["unscheduled"]) == 1
        assert result["timetable"][0]["subject"] == "Math"
        assert result["timetable"][1]["subject"] == "Physics"
        assert result["unscheduled"][0]["item"] == "Advanced Chemistry"
