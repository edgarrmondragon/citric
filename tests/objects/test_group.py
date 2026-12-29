# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Unit tests for QuestionGroup LSG generation."""

from __future__ import annotations

import xml.etree.ElementTree as ET  # ruff: ignore[suspicious-xml-etree-import]

import pytest

from citric.enums import QuestionType
from citric.objects import (
    AnswerOption,
    GroupL10n,
    Question,
    QuestionGroup,
    QuestionL10n,
    Survey,
)


def _parse(group: QuestionGroup, **kwargs: int) -> ET.Element:
    return ET.parse(group.to_lsg(**kwargs)).getroot()  # ruff: ignore[suspicious-xml-element-tree-usage]


@pytest.fixture
def group() -> QuestionGroup:
    """A group with translations, settings and questions."""
    return QuestionGroup(
        title="Group",
        description="About",
        l10ns={
            "es": GroupL10n(title="Grupo", description="Acerca"),
            "fr": GroupL10n(title="Section"),
        },
        relevance="Q0 == 1",
        randomization_group="random",
        questions=[
            Question(
                title="Q1",
                type=QuestionType.ARRAY,
                l10ns={"en": QuestionL10n(question="Rate")},
                attributes={"hidden": "1"},
                subquestions=[
                    Question(
                        title="SQ1",
                        type=QuestionType.LONG_FREE_TEXT,
                        l10ns={"en": QuestionL10n(question="Row")},
                    ),
                ],
                answer_options=[AnswerOption(code="A1", l10ns={"de": "Gut"})],
            ),
        ],
    )


def test_group_metadata(group: QuestionGroup):
    """Test the document type, version and languages."""
    root = _parse(group)
    assert root.findtext("LimeSurveyDocType") == "Group"
    assert root.findtext("DBVersion") == "641"
    assert [e.text for e in root.findall("languages/language")] == [
        "es",
        "fr",
        "en",
        "de",
    ]
    assert _parse(group, db_version=700).findtext("DBVersion") == "700"


def test_group_settings(group: QuestionGroup):
    """Test the group settings."""
    row = _parse(group).find("groups/rows/row")
    assert row is not None
    assert row.findtext("grelevance") == "Q0 == 1"
    assert row.findtext("randomization_group") == "random"


def test_group_l10ns(group: QuestionGroup):
    """Test missing translations use the title and description of the group."""
    texts = {
        row.findtext("language"): (
            row.findtext("group_name"),
            row.findtext("description"),
        )
        for row in _parse(group).findall("group_l10ns/rows/row")
    }
    assert texts == {
        "es": ("Grupo", "Acerca"),
        "fr": ("Section", "About"),
        "en": ("Group", "About"),
        "de": ("Group", "About"),
    }


def test_group_questions(group: QuestionGroup):
    """Test everything in the questions is exported."""
    root = _parse(group)
    assert root.findtext("questions/rows/row/title") == "Q1"
    assert root.findtext("subquestions/rows/row/title") == "SQ1"
    assert len(root.findall("question_l10ns/rows/row")) == 2
    assert root.findtext("question_attributes/rows/row/attribute") == "hidden"
    assert root.findtext("answers/rows/row/code") == "A1"
    assert root.findtext("answer_l10ns/rows/row/answer") == "Gut"


def test_group_without_languages():
    """Test a group needs a language, because LimeSurvey can't import it otherwise."""
    with pytest.raises(ValueError, match="at least one language"):
        QuestionGroup(title="Group").to_lsg()


def test_group_in_survey(group: QuestionGroup):
    """Test translations and settings of groups are also exported in surveys."""
    survey = Survey(language="en", title="Survey", groups=[group])
    root = ET.parse(survey.to_lss()).getroot()  # ruff: ignore[suspicious-xml-element-tree-usage]
    assert root.findtext("surveys/rows/row/additional_languages") == "es fr de"
    assert root.findtext("groups/rows/row/grelevance") == "Q0 == 1"
    names = [r.findtext("group_name") for r in root.findall("group_l10ns/rows/row")]
    assert names == ["Group", "Grupo", "Section", "Group"]
