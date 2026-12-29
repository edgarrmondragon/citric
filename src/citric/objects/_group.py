# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Question group object for generating LimeSurvey LSG import files."""

from __future__ import annotations

import io
import xml.etree.ElementTree as ET  # ruff: ignore[suspicious-xml-etree-import]
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from citric.objects._question import (
    _ANSWER_FIELDS,
    _ANSWER_L10N_FIELDS,
    _ATTR_FIELDS,
    _L10N_FIELDS,
    _QUESTION_FIELDS,
    DEFAULT_DB_VERSION,
    Question,
    _add_base_question_fields,
    _add_fields,
    _add_l10n_row,
    _add_val,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

_GROUP_FIELDS = [
    "gid",
    "sid",
    "group_order",
    "randomization_group",
    "grelevance",
]

_GROUP_L10N_FIELDS = [
    "id",
    "gid",
    "group_name",
    "description",
    "language",
]


@dataclass(slots=True)
class GroupL10n:
    """Localization data for a question group in one language.

    .. versionadded:: NEXT_VERSION
    """

    title: str = ""
    description: str = ""


@dataclass(slots=True)
class QuestionGroup:
    """A LimeSurvey question group that can export itself as an LSG file.

    .. versionadded:: NEXT_VERSION
    """

    title: str
    """The title, used in the languages that don't have their own."""

    description: str = ""
    """The description, used in the languages that don't have their own."""

    l10ns: dict[str, GroupL10n] = field(default_factory=dict)
    """The title and description in each language."""

    questions: list[Question] = field(default_factory=list)

    relevance: str = "1"
    """The condition when the group is displayed or not"""

    randomization_group: str = ""
    """Groups with the same value are displayed in random order."""

    def to_lsg(self, *, db_version: int = DEFAULT_DB_VERSION) -> io.BytesIO:
        """Generate an LSG XML stream for use with client.import_group().

        The languages used by the group and its questions must include the base
        language of the survey it's imported into.

        Args:
            db_version: The database version to set in the generated LSG.

        Returns:
            A BytesIO object containing the LSG-format XML.

        Raises:
            ValueError: If neither the group nor its questions have a language.

        .. versionadded:: NEXT_VERSION
        """
        languages = self._languages()
        if not languages:
            msg = "The group needs at least one language in its l10ns or questions"
            raise ValueError(msg)

        doc = ET.Element("document")
        ET.SubElement(doc, "LimeSurveyDocType").text = "Group"
        ET.SubElement(doc, "DBVersion").text = str(db_version)

        langs_elem = ET.SubElement(doc, "languages")
        for lang in languages:
            ET.SubElement(langs_elem, "language").text = lang

        _build_group_sections(doc, [self], languages)

        ET.indent(doc)
        buffer = io.BytesIO()
        ET.ElementTree(doc).write(buffer, encoding="UTF-8", xml_declaration=True)
        buffer.seek(0)
        return buffer

    def _languages(self) -> list[str]:
        """Return all languages used by the group and its questions."""
        languages = dict.fromkeys(self.l10ns)
        for question in self.questions:
            languages.update(dict.fromkeys(question.l10ns))
            for subquestion in question.subquestions:
                languages.update(dict.fromkeys(subquestion.l10ns))
            for option in question.answer_options:
                languages.update(dict.fromkeys(option.l10ns))
        return list(languages)


def _build_group_sections(
    doc: ET.Element,
    groups: Sequence[QuestionGroup],
    languages: Sequence[str],
) -> None:
    """Add the groups, and everything in them, to an LSG or LSS document."""
    _build_groups(doc, groups, languages)
    _build_questions(doc, groups)
    _build_subquestions(doc, groups)
    _build_question_l10ns(doc, groups)
    _build_question_attributes(doc, groups)
    _build_answers(doc, groups)


def _numbered_questions(
    groups: Sequence[QuestionGroup],
) -> Iterator[tuple[int, Question]]:
    """Return all questions with their IDs, followed by all subquestions."""
    questions = [q for group in groups for q in group.questions]
    subquestions = [sq for q in questions for sq in q.subquestions]
    return enumerate([*questions, *subquestions], start=1)


def _build_groups(
    doc: ET.Element,
    groups: Sequence[QuestionGroup],
    languages: Sequence[str],
) -> None:
    elem = ET.SubElement(doc, "groups")
    _add_fields(elem, _GROUP_FIELDS)
    rows_elem = ET.SubElement(elem, "rows")

    l10ns_elem = ET.SubElement(doc, "group_l10ns")
    _add_fields(l10ns_elem, _GROUP_L10N_FIELDS)
    l10n_rows = ET.SubElement(l10ns_elem, "rows")

    for gid, group in enumerate(groups, start=1):
        row = ET.SubElement(rows_elem, "row")
        _add_val(row, "gid", str(gid))
        _add_val(row, "sid", "1")
        _add_val(row, "group_order", str(gid))
        _add_val(row, "randomization_group", group.randomization_group)
        _add_val(row, "grelevance", group.relevance)

        for lang in languages:
            l10n = group.l10ns.get(lang, GroupL10n())
            row = ET.SubElement(l10n_rows, "row")
            _add_val(row, "id", str(len(l10n_rows)))
            _add_val(row, "gid", str(gid))
            _add_val(row, "group_name", l10n.title or group.title)
            _add_val(row, "description", l10n.description or group.description)
            _add_val(row, "language", lang)


def _build_questions(doc: ET.Element, groups: Sequence[QuestionGroup]) -> None:
    questions_elem = ET.SubElement(doc, "questions")
    _add_fields(questions_elem, _QUESTION_FIELDS)
    rows_elem = ET.SubElement(questions_elem, "rows")

    qid = 1
    for gid, group in enumerate(groups, start=1):
        for order, question in enumerate(group.questions, start=1):
            row = ET.SubElement(rows_elem, "row")
            _add_base_question_fields(
                row,
                qid,
                0,
                str(gid),
                question,
                order,
                sid="1",
            )
            qid += 1


def _build_subquestions(doc: ET.Element, groups: Sequence[QuestionGroup]) -> None:
    subquestions_elem = ET.SubElement(doc, "subquestions")
    _add_fields(subquestions_elem, _QUESTION_FIELDS)
    rows_elem = ET.SubElement(subquestions_elem, "rows")

    total_questions = sum(len(g.questions) for g in groups)
    qid = 1
    sqid = total_questions + 1
    for gid, group in enumerate(groups, start=1):
        for question in group.questions:
            for i, sq in enumerate(question.subquestions):
                row = ET.SubElement(rows_elem, "row")
                _add_base_question_fields(row, sqid, qid, str(gid), sq, i, sid="1")
                sqid += 1
            qid += 1


def _build_question_l10ns(doc: ET.Element, groups: Sequence[QuestionGroup]) -> None:
    l10ns_elem = ET.SubElement(doc, "question_l10ns")
    _add_fields(l10ns_elem, _L10N_FIELDS)
    rows_elem = ET.SubElement(l10ns_elem, "rows")

    # LimeSurvey only reads the texts of subquestions from this section
    l10ns = (
        (qid, lang, l10n)
        for qid, question in _numbered_questions(groups)
        for lang, l10n in question.l10ns.items()
    )
    for row_id, (qid, lang, l10n) in enumerate(l10ns, start=1):
        _add_l10n_row(rows_elem, row_id=row_id, qid=qid, lang=lang, l10n=l10n)


def _build_question_attributes(
    doc: ET.Element, groups: Sequence[QuestionGroup]
) -> None:
    attrs_elem = ET.SubElement(doc, "question_attributes")
    _add_fields(attrs_elem, _ATTR_FIELDS)
    rows_elem = ET.SubElement(attrs_elem, "rows")
    for qid, question in _numbered_questions(groups):
        for attr_name, attr_value in question.attributes.items():
            row = ET.SubElement(rows_elem, "row")
            _add_val(row, "qid", str(qid))
            _add_val(row, "attribute", attr_name)
            _add_val(row, "value", attr_value or None)
            _add_val(row, "language", None)


def _build_answers(doc: ET.Element, groups: Sequence[QuestionGroup]) -> None:
    answers_elem = ET.SubElement(doc, "answers")
    _add_fields(answers_elem, _ANSWER_FIELDS)
    answers_rows = ET.SubElement(answers_elem, "rows")

    answer_l10ns_elem = ET.SubElement(doc, "answer_l10ns")
    _add_fields(answer_l10ns_elem, _ANSWER_L10N_FIELDS)
    answer_l10ns_rows = ET.SubElement(answer_l10ns_elem, "rows")

    questions = (q for g in groups for q in g.questions)
    options = (
        (qid, option)
        for qid, question in enumerate(questions, start=1)
        for option in question.answer_options
    )
    l10n_id = 1
    for aid, (qid, option) in enumerate(options, start=1):
        row = ET.SubElement(answers_rows, "row")
        _add_val(row, "aid", str(aid))
        _add_val(row, "qid", str(qid))
        _add_val(row, "code", option.code)
        _add_val(row, "sortorder", str(option.sort_order))
        _add_val(row, "assessment_value", str(option.assessment_value))
        _add_val(row, "scale_id", str(option.scale_id))
        for lang, text in option.l10ns.items():
            _add_answer_l10n_row(answer_l10ns_rows, l10n_id, aid, lang, text)
            l10n_id += 1


def _add_answer_l10n_row(
    rows_elem: ET.Element,
    row_id: int,
    aid: int,
    lang: str,
    text: str,
) -> None:
    row = ET.SubElement(rows_elem, "row")
    _add_val(row, "id", str(row_id))
    _add_val(row, "aid", str(aid))
    _add_val(row, "answer", text or None)
    _add_val(row, "language", lang)
