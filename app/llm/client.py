import json
import re
from typing import Dict, Any

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.schema import SystemMessage, HumanMessage
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.llm.prompt_builder import build_prompt

logger = get_logger(__name__)


class LLMResponseError(Exception):
    """Exception raised when LLM response cannot be parsed or is invalid."""

    pass


class LLMClient:
    """
    Wrapper around LangChain's ChatGoogleGenerativeAI for timetable generation.
    Handles prompt building, retries, and response parsing.
    """

    def __init__(self):
        """Initialize the LLM client with configuration from settings."""
        settings = get_settings()

        if not settings.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY environment variable not set. "
                "Please set a valid API key in .env file."
            )

        logger.info(f"Initializing LLM client with model: {settings.GEMINI_MODEL}")

        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            temperature=settings.GEMINI_TEMPERATURE,
            google_api_key=settings.GEMINI_API_KEY,
        )

        self.max_retries = settings.GEMINI_MAX_RETRIES
        logger.debug(f"LLM client initialized with {self.max_retries} max retries")

    def _extract_json_from_response(self, response_text: str) -> Dict[str, Any]:
        """
        Extract and parse JSON from LLM response, handling markdown code fences.

        Args:
            response_text: Raw response text from LLM

        Returns:
            Parsed JSON dictionary

        Raises:
            LLMResponseError: If JSON cannot be extracted or parsed
        """
        logger.debug("Extracting JSON from LLM response")

        # Try to find JSON within markdown code fences
        json_pattern = r"```(?:json)?\s*(\{.*?\})\s*```"
        match = re.search(json_pattern, response_text, re.DOTALL)

        if match:
            json_text = match.group(1)
            logger.debug("Found JSON within code fences")
        else:
            # Try to find raw JSON object
            json_pattern_raw = r"\{.*\}"
            match = re.search(json_pattern_raw, response_text, re.DOTALL)

            if match:
                json_text = match.group(0)
                logger.debug("Found raw JSON object")
            else:
                logger.error("No JSON found in response")
                logger.debug(f"Response text: {response_text[:500]}...")
                raise LLMResponseError("No JSON object found in LLM response")

        # Parse JSON
        try:
            parsed_json = json.loads(json_text)
            logger.debug("Successfully parsed JSON")
            return parsed_json
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {str(e)}")
            logger.debug(f"JSON text: {json_text[:500]}...")
            raise LLMResponseError(f"Invalid JSON in LLM response: {str(e)}")

    def _validate_response_structure(self, data: Dict[str, Any]) -> None:
        """
        Validate that response has required structure.

        Args:
            data: Parsed JSON data

        Raises:
            LLMResponseError: If structure is invalid
        """
        if "timetable" not in data:
            raise LLMResponseError("Response missing 'timetable' field")

        if not isinstance(data["timetable"], list):
            raise LLMResponseError("'timetable' must be a list")

        if "unscheduled" not in data:
            logger.warning("Response missing 'unscheduled' field, adding empty list")
            data["unscheduled"] = []

        # Validate timetable entries
        required_fields = ["day", "start", "end", "subject"]
        for i, entry in enumerate(data["timetable"]):
            for field in required_fields:
                if field not in entry:
                    raise LLMResponseError(
                        f"Timetable entry {i} missing required field: {field}"
                    )

        logger.debug(f"Response structure valid: {len(data['timetable'])} timetable entries")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((LLMResponseError, Exception)),
        reraise=True,
    )
    def _call_llm_with_retry(
        self, system_prompt: str, user_prompt: str
    ) -> Dict[str, Any]:
        """
        Call LLM with retry logic for transient errors.

        Args:
            system_prompt: System instruction prompt
            user_prompt: User request prompt

        Returns:
            Parsed and validated JSON response

        Raises:
            LLMResponseError: If response cannot be parsed after all retries
        """
        logger.info("Calling LLM API")

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ]

            response = self.llm.invoke(messages)
            response_text = response.content

            logger.debug(f"Received response ({len(response_text)} chars)")

            # Extract and parse JSON
            parsed_data = self._extract_json_from_response(response_text)

            # Validate structure
            self._validate_response_structure(parsed_data)

            return parsed_data

        except LLMResponseError:
            logger.warning("LLM response error, will retry if attempts remaining")
            raise
        except Exception as e:
            logger.error(f"Unexpected error calling LLM: {str(e)}", exc_info=True)
            raise LLMResponseError(f"LLM API error: {str(e)}")

    def generate_timetable_json(self, parsed_input: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate timetable JSON from parsed input data.

        Args:
            parsed_input: Dictionary with subjects, constraints, etc.

        Returns:
            Dictionary with 'timetable' and 'unscheduled' arrays

        Raises:
            LLMResponseError: If generation fails after all retries
        """
        logger.info("Starting timetable generation with LLM")

        try:
            # Build prompts
            system_prompt, user_prompt = build_prompt(parsed_input)

            logger.debug(f"System prompt length: {len(system_prompt)} chars")
            logger.debug(f"User prompt length: {len(user_prompt)} chars")

            # Call LLM with retry logic
            result = self._call_llm_with_retry(system_prompt, user_prompt)

            logger.info(
                f"Timetable generated: {len(result['timetable'])} slots, "
                f"{len(result['unscheduled'])} unscheduled items"
            )

            return result

        except Exception as e:
            logger.error(f"Failed to generate timetable: {str(e)}", exc_info=True)
            raise LLMResponseError(f"Timetable generation failed: {str(e)}")


# Global client instance (lazy-loaded)
_client: LLMClient = None


def get_llm_client() -> LLMClient:
    """
    Get or create the global LLM client instance.

    Returns:
        LLMClient instance
    """
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
