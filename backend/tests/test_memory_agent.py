"""Offline unit tests for PlaylistMemoryAgent."""

import json
from unittest.mock import patch

from backend.app.agents.memory_agent import PlaylistMemoryAgent
from backend.app.config import config
from backend.app.schemas import (
    AgentStep,
    Concept,
    RenderedNote,
    TaggedText,
    VideoConcepts,
    VideoItem,
)


def test_render_glossary_markdown_sorts_alphabetically(tmp_path):
    glossary = {
        "Zookeeper": {
            "name": "Zookeeper",
            "one_line": "Distributed coordination service.",
            "first_video_title": "Day 2 Lecture",
            "day_number": 2,
            "referenced_in": [2, 4],
        },
        "bloom filter": {
            "name": "Bloom Filter",
            "one_line": "Probabilistic set membership structure.",
            "first_video_title": "Day 1 Lecture",
            "day_number": 1,
            "referenced_in": [1],
        },
    }

    with patch.object(config, "vault_dir", tmp_path):
        PlaylistMemoryAgent.render_glossary_markdown(glossary)

    content = (tmp_path / "GLOSSARY.md").read_text(encoding="utf-8")
    assert content.index("### Bloom Filter") < content.index("### Zookeeper")
    assert "Day 2, Day 4" in content
    assert "Probabilistic set membership structure." in content


def test_render_index_markdown_status_badges(tmp_path):
    notes = [
        RenderedNote(
            video_id="v3",
            title="Music Video",
            day_number=3,
            file_name="03_music.md",
            relative_path="notes_vault/03_music.md",
            markdown_content="# Music",
            is_non_educational=True,
        ),
        RenderedNote(
            video_id="v1",
            title="Core Topic",
            day_number=1,
            file_name="01_core.md",
            relative_path="notes_vault/01_core.md",
            markdown_content="# Core",
        ),
        RenderedNote(
            video_id="v2",
            title="Fallback Topic",
            day_number=2,
            file_name="02_fallback.md",
            relative_path="notes_vault/02_fallback.md",
            markdown_content="# Fallback",
            is_fallback=True,
        ),
    ]

    with patch.object(config, "vault_dir", tmp_path):
        PlaylistMemoryAgent.render_index_markdown(notes, "Systems Track")

    content = (tmp_path / "INDEX.md").read_text(encoding="utf-8")
    assert "# 🎯 Systems Track" in content
    assert content.index("[[01_core]]") < content.index("[[02_fallback]]") < content.index("[[03_music]]")
    assert "✅ Interview Ready" in content
    assert "⚠️ Transcript Missing" in content
    assert "ℹ️ Non-Educational" in content


def test_update_memory_persists_and_deduplicates_references(tmp_path):
    video1 = VideoItem(
        video_id="v1",
        title="Consistent Hashing",
        url="https://www.youtube.com/watch?v=v1",
        sequence_index=1,
    )
    video2 = VideoItem(
        video_id="v2",
        title="Dynamo Architecture",
        url="https://www.youtube.com/watch?v=v2",
        sequence_index=2,
    )
    concepts = VideoConcepts(
        video_id="v1",
        video_title="Consistent Hashing",
        day_number=1,
        concepts=[
            Concept(
                name="Virtual Nodes",
                one_line="Multiple ring positions per physical server.",
                why_it_matters="Reduces skew when nodes join or leave.",
                how_it_works=[TaggedText(text="Hash each server with multiple suffixes.")],
                evidence_snippet="virtual nodes smooth key distribution",
            )
        ],
    )
    notes = [
        RenderedNote(
            video_id="v1",
            title="Consistent Hashing",
            day_number=1,
            file_name="01_consistent-hashing.md",
            relative_path="notes_vault/01_consistent-hashing.md",
            markdown_content="# Day 1",
        )
    ]

    with patch.object(config, "vault_dir", tmp_path), patch.object(config, "data_dir", tmp_path):
        names1, events1 = PlaylistMemoryAgent.update_memory(
            job_id="job_1",
            video=video1,
            concepts=concepts,
            all_notes=notes,
            playlist_title="Scaling Track",
        )
        names2, _ = PlaylistMemoryAgent.update_memory(
            job_id="job_2",
            video=video2,
            concepts=concepts,
            all_notes=notes,
            playlist_title="Scaling Track",
        )

    assert names1 == ["Virtual Nodes"]
    assert names2 == ["Virtual Nodes"]
    assert len(events1) == 2
    assert events1[0].step == AgentStep.MEMORY
    assert events1[1].status == "completed"

    saved = json.loads((tmp_path / "glossary.json").read_text(encoding="utf-8"))
    assert saved["Virtual Nodes"]["referenced_in"] == [1, 2]
    assert (tmp_path / "GLOSSARY.md").exists()
    assert (tmp_path / "INDEX.md").exists()
