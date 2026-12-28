from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "dummy-secret-key")
os.environ.setdefault("GEMINI_API_KEY", "dummy-gemini-key")

from backend.app.agents.teacher_note_agent import TeacherNoteAgent
from backend.app.schemas import StudyNote, VideoItem


def test_teacher_note_agent_execute_normal() -> None:
    video = VideoItem(
        video_id="vid123",
        title="Intro to Python",
        channel="Tech Channel",
        sequence_index=1,
        url="https://youtube.com/watch?v=vid123",
    )
    mock_study_note = MagicMock(spec=StudyNote)
    mock_study_note.concepts = [1, 2]

    with patch("backend.app.agents.teacher_note_agent.GeminiService.generate_structured", return_value=mock_study_note) as mock_gen:
        study_note, events = TeacherNoteAgent.execute(
            job_id="job_1",
            video=video,
            cleaned_transcript="print('hello')",
            total_videos=1,
        )

    mock_gen.assert_called_once()
    assert study_note.video_id == "vid123"
    assert study_note.video_title == "Intro to Python"
    assert study_note.day_number == 1
    assert len(events) == 2
    assert events[0].status == "processing"
    assert events[1].status == "completed"

def test_teacher_note_agent_execute_empty_transcript() -> None:
    video = VideoItem(
        video_id="vid789",
        title="Advanced Architecture",
        channel=None,
        sequence_index=2,
        url="https://youtube.com/watch?v=vid789",
    )
    mock_study_note = MagicMock(spec=StudyNote)
    mock_study_note.concepts = []

    with patch("backend.app.agents.teacher_note_agent.GeminiService.generate_structured", return_value=mock_study_note) as mock_gen:
        study_note, events = TeacherNoteAgent.execute(
            job_id="job_2",
            video=video,
            cleaned_transcript="   ",
            total_videos=3,
        )

    mock_gen.assert_called_once()
    assert study_note.video_id == "vid789"
    assert study_note.video_title == "Advanced Architecture"
    assert study_note.day_number == 2
    assert len(events) == 2
    assert events[0].total_videos == 3
