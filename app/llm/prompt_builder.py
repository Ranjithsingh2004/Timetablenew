from typing import Dict, Any, List


def build_system_prompt() -> str:
    """
    Build the system prompt that instructs the LLM on its role and output format.

    Returns:
        System prompt string
    """
    return """You are an expert academic timetable scheduler. Your task is to create optimal class schedules based on provided requirements.

IMPORTANT: You must respond with ONLY valid JSON, no other text or commentary.

Output Schema:
{
  "timetable": [
    {
      "day": "Monday|Tuesday|Wednesday|Thursday|Friday|Saturday",
      "start": "HH:MM",
      "end": "HH:MM",
      "subject": "Subject name",
      "class": "Class/Section name (e.g., CSE-A, Year-1, etc.)",
      "lecturer_id": "Unique lecturer identifier",
      "lecturer_name": "Lecturer full name",
      "room": "Room number or name",
      "topics": ["Topic 1", "Topic 2"],
      "duration_minutes": 60,
      "slot_id": "unique_slot_identifier"
    }
  ],
  "unscheduled": [
    {
      "reason": "Explanation why this could not be scheduled",
      "item": "Description of unscheduled item"
    }
  ]
}

Scheduling Constraints:
1. Respect available time slots and lecturer availability
2. Avoid scheduling conflicts (same lecturer/room at same time)
3. Balance workload across days
4. Try to use uniform slot durations (default 60 minutes)
5. Respect priority levels when resolving conflicts
6. Include breaks between consecutive sessions
7. Stay within maximum hours per day limits
8. Schedule higher-priority items first

Example Response:
{
  "timetable": [
    {
      "day": "Monday",
      "start": "09:00",
      "end": "10:00",
      "subject": "Mathematics",
      "class": "CSE-A",
      "lecturer_id": "L001",
      "lecturer_name": "Dr. Smith",
      "room": "Room 101",
      "topics": ["Calculus", "Derivatives"],
      "duration_minutes": 60,
      "slot_id": "MON_0900_MATH_CSEA_L001"
    }
  ],
  "unscheduled": []
}"""


def build_user_prompt(parsed_data: Dict[str, Any]) -> str:
    """
    Build the user prompt with actual scheduling requirements.

    Args:
        parsed_data: Dictionary containing parsed CSV data with subjects, lecturers, etc.

    Returns:
        User prompt string with scheduling requirements
    """
    subjects = parsed_data.get("subjects", [])
    constraints = parsed_data.get("constraints", {})

    # Build subjects section
    subjects_text = "\n".join([
        f"- {subj.get('subject', 'Unknown')} for {subj.get('class', 'General')}: "
        f"{subj.get('weekly_hours', 0)} hours/week, "
        f"Lecturer: {subj.get('lecturer', 'TBA')}, "
        f"Priority: {subj.get('priority', 'medium')}"
        for subj in subjects
    ])

    # Build constraints section
    max_hours_per_day = constraints.get("max_hours_per_day", 8)
    available_days = constraints.get("available_days", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"])
    start_time = constraints.get("start_time", "09:00")
    end_time = constraints.get("end_time", "17:00")
    slot_duration = constraints.get("slot_duration_minutes", 60)

    prompt = f"""Create a timetable for the following subjects:

{subjects_text}

Constraints:
- Available days: {', '.join(available_days)}
- Daily schedule: {start_time} to {end_time}
- Maximum hours per day: {max_hours_per_day}
- Default slot duration: {slot_duration} minutes
- Avoid back-to-back sessions for the same lecturer when possible
- Include 10-15 minute breaks between sessions

Generate an optimal schedule that satisfies all constraints. If any items cannot be scheduled, list them in the "unscheduled" array with clear reasons.

Respond with ONLY the JSON output, no additional text."""

    return prompt


def build_prompt(parsed_data: Dict[str, Any]) -> tuple[str, str]:
    """
    Build complete prompt with system and user messages.

    Args:
        parsed_data: Dictionary containing parsed CSV data

    Returns:
        Tuple of (system_prompt, user_prompt)
    """
    system_prompt = build_system_prompt()
    user_prompt = build_user_prompt(parsed_data)

    return system_prompt, user_prompt
