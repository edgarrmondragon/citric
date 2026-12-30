# Copyright (c) 2026 Edgar Ramírez-Mondragón
# pyright: reportTypedDictNotRequiredAccess=none

"""Integration tests for Python client."""

from __future__ import annotations

import asyncio
import csv
import functools
import io
import json
import operator
import random
import string
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any
from unittest.mock import patch
from urllib.parse import quote

import bs4
import pytest
from dirty_equals import IsPartialDict, IsPositiveInt
from faker import Faker
from typeguard import check_type

import citric
import citric.objects
from citric import enums
from citric.exceptions import LimeSurveyApiError, LimeSurveyStatusError
from citric.objects import Participant
from citric.transport.urllib3 import Urllib3Transport
from citric.types import (
    CPDBParticipantImportResult,
    GroupProperties,
    LanguageProperties,
    PartialLanguageProperties,
    QuestionProperties,
    QuotaListElement,
    QuotaProperties,
    ResponseData,
    ResponseExportFormat,
    SurveyListElement,
    SurveyProperties,
    SurveySummary,
    UserDetails,
)
from tests.fixtures import fieldname_from_question

if sys.version_info >= (3, 12):
    from typing import override
else:
    from typing_extensions import override

if TYPE_CHECKING:
    from collections.abc import Generator, Iterable, Mapping

    import semver

    from citric.transport.protocol import HTTPResponse
    from citric.types import (
        FileUploadResult,
        ParticipantData,
        QuestionsListElement,
        ReadableFile,
    )
    from tests.fixtures import MailpitClient

NEW_SURVEY_NAME = "New Survey"
LS7_FIELDNAME_CHANGE_VERSION = "7.0.0-beta1"


@contextmanager
def assert_status_error(
    status: str,
    server_version: semver.Version,
    *,
    error_code: str | None = None,
) -> Generator[None, None, None]:
    """Validate an RPC status error."""
    is_ls7 = server_version >= LS7_FIELDNAME_CHANGE_VERSION
    message = (
        rf"{status} \(error code: {error_code}\)"
        if is_ls7 and error_code is not None
        else status
    )
    with pytest.raises(LimeSurveyStatusError, match=message) as exc_info:
        yield

    effective_error_code = error_code if is_ls7 else None
    assert exc_info.value.error_code == effective_error_code


@pytest.fixture
def participants(faker: Faker) -> list[ParticipantData]:
    """Create participants for a survey."""
    return [
        {  # type: ignore[typeddict-item]
            "email": faker.email(domain="example.com"),
            "firstname": faker.first_name(),
            "lastname": faker.last_name(),
            "token": "1",
            "attribute_1": "Dog person",
            "attribute_2": "Night owl",
        },
        {  # type: ignore[typeddict-item]
            "email": faker.email(domain="example.com"),
            "firstname": faker.first_name(),
            "lastname": faker.last_name(),
            "token": "2",
            "attribute_1": "Cat person",
            "attribute_2": "Early bird",
        },
        {  # type: ignore[typeddict-item]
            "email": faker.email(domain="example.com"),
            "firstname": faker.first_name(),
            "lastname": faker.last_name(),
            "token": "2",
            "attribute_1": "Cat person",
            "attribute_2": "Night owl",
        },
    ]


@pytest.fixture
def question_with_free_text(faker: Faker) -> citric.objects.Question:
    """Create a question of free-text (T) type."""
    return citric.objects.Question(
        title=faker.lexify("Q??????", letters="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"),
        type=enums.QuestionType.LONG_FREE_TEXT,
        l10ns={
            "en": citric.objects.QuestionL10n(question=faker.sentence()),
            "es": citric.objects.QuestionL10n(question=Faker("es").sentence()),
        },
    )


@pytest.mark.integration_test
def test_fieldmap(client: citric.Client, survey_id: int, subtests: pytest.Subtests):
    """Test fieldmap."""
    fieldmap = client.get_fieldmap(survey_id)
    for key, value in fieldmap.items():
        with subtests.test(msg="test field", field=key):
            assert key == value["fieldname"]
            assert (
                key == fieldname_from_question(client, value)
                or not value["qid"]
                or "_" in key
            )


@pytest.mark.integration_test
def test_language(client: citric.Client, survey_id: int, subtests: pytest.Subtests):
    """Test language methods."""
    # Add a new language
    assert client.add_language(survey_id, "es")["status"] == "OK"
    assert client.add_language(survey_id, "ru")["status"] == "OK"

    survey_props = client.get_survey_properties(survey_id)
    with subtests.test(msg="additional languages are correct"):
        assert survey_props["additional_languages"] == "es ru"

    # Get language properties
    language_props = check_type(
        client.get_language_properties(survey_id, language="es"),
        LanguageProperties,
    )
    assert language_props["surveyls_email_register_subj"] is not None
    assert language_props["surveyls_email_invite"] is not None

    # Update language properties
    new_confirmation = "Thank you for participating!"
    response = client.set_language_properties(
        survey_id,
        language="es",
        surveyls_email_confirm=new_confirmation,
    )
    with subtests.test(msg="updated language properties"):
        assert response == {"status": "OK", "surveyls_email_confirm": True}

    new_props = check_type(
        client.get_language_properties(
            survey_id,
            language="es",
            settings=["surveyls_email_confirm"],
        ),
        PartialLanguageProperties,
    )
    with subtests.test(msg="read updated language properties"):
        assert new_props == {
            "surveyls_email_confirm": new_confirmation,
        }

    # Delete language
    delete_response = client.delete_language(survey_id, "ru")
    assert delete_response["status"] == "OK"

    props_after_delete_language = client.get_survey_properties(survey_id)
    with subtests.test(msg="language is deleted"):
        assert props_after_delete_language["additional_languages"] == "es"


@pytest.mark.integration_test
def test_survey(
    client: citric.Client,
    server_version: semver.VersionInfo,
    subtests: pytest.Subtests,
):
    """Test survey methods."""
    # Try to get a survey that doesn't exist
    if server_version >= "7.0.0-alpha0":
        expected_status = "Error: Invalid survey ID"
    else:
        expected_status = "Error: Invalid survey"

    with assert_status_error(
        expected_status,
        server_version,
        error_code="ERR_INVALID_SURVEY",
    ):
        client.get_survey_properties(99999)

    # Try to delete a survey that doesn't exist
    with assert_status_error(
        "No permission",
        server_version,
        error_code="ERR_NO_PERMISSION",
    ):
        client.delete_survey(99999)

    # Add a new survey
    survey_id = client.add_survey(
        None,
        NEW_SURVEY_NAME,
        "es",
        enums.NewSurveyType.GROUP_BY_GROUP,
    )

    # Copy a survey
    copied = client.copy_survey(survey_id, NEW_SURVEY_NAME)
    assert copied["status"] == "OK"

    # Get default properties
    survey_props = check_type(client.get_survey_properties(survey_id), SurveyProperties)
    assert survey_props["language"] == "es"
    assert survey_props["format"] == enums.NewSurveyType.GROUP_BY_GROUP

    # Update survey properties
    response = client.set_survey_properties(
        survey_id,
        format=enums.NewSurveyType.ALL_ON_ONE_PAGE,
        savetimings="N",
        datestamp="Y",
    )
    assert response == {
        "format": True,
        "savetimings": True,
        "datestamp": True,
    }

    # Get updated survey properties
    survey_props = client.get_survey_properties(
        survey_id,
        properties=[
            "format",
            "savetimings",
            "datestamp",
        ],
    )
    assert survey_props["format"] == enums.NewSurveyType.ALL_ON_ONE_PAGE
    assert survey_props["savetimings"] == "N"
    assert survey_props["datestamp"] == "Y"

    surveys = check_type(client.list_surveys(), list[SurveyListElement])
    matched = next(s for s in surveys if s["sid"] == survey_id)
    assert matched["surveyls_title"] == NEW_SURVEY_NAME

    with subtests.test(msg="survey group ID"):
        gsid = matched["gsid"]
        surveys_in_group = client.list_surveys(survey_group_id=gsid)
        assert all(s["gsid"] == gsid for s in surveys_in_group)


@pytest.mark.integration_test
def test_import_survey(client: citric.Client, subtests: pytest.Subtests):
    """Test importing a survey with a custom ID and name."""
    survey_id = random.randint(10000, 20000)  # ruff: ignore[suspicious-non-cryptographic-random-usage]
    with Path("./examples/survey.lss").open("rb") as f:
        imported_id = client.import_survey(
            f,
            survey_id=survey_id,
            survey_name="Custom Name",
        )

    with subtests.test(msg="imported survey has custom ID"):
        assert imported_id == survey_id

    survey_props = client.get_language_properties(imported_id)
    with subtests.test(msg="imported survey has custom name"):
        assert survey_props["surveyls_title"] == "Custom Name"

    with subtests.test(msg="imported survey inherits its CAPTCHA settings"):
        props = check_type(client.get_survey_properties(imported_id), SurveyProperties)
        assert props["usecaptcha"] == "E"


@pytest.mark.integration_test
def test_import_survey_from_object(client: citric.Client, subtests: pytest.Subtests):
    """Test importing a survey composed with `citric.objects.Survey`."""
    survey = citric.objects.Survey(
        language="en",
        title="Composed Survey",
        groups=[
            citric.objects.QuestionGroup(
                title="First group",
                questions=[
                    citric.objects.Question(
                        title="Q1",
                        type=enums.QuestionType.LONG_FREE_TEXT,
                        l10ns={"en": citric.objects.QuestionL10n(question="Tell us")},
                    ),
                    citric.objects.Question(
                        title="Q2",
                        type=enums.QuestionType.RADIO_BUTTONS_LIST,
                        l10ns={"en": citric.objects.QuestionL10n(question="Pick one")},
                        attributes={"answer_order": "random"},
                        answer_options=[
                            citric.objects.AnswerOption(code="A1", l10ns={"en": "One"}),
                            citric.objects.AnswerOption(code="A2", l10ns={"en": "Two"}),
                        ],
                    ),
                ],
            ),
            citric.objects.QuestionGroup(
                title="Second group",
                questions=[
                    citric.objects.Question(
                        title="Q3",
                        type=enums.QuestionType.CHECKBOXES_MULTIPLE_CHOICE,
                        l10ns={
                            "en": citric.objects.QuestionL10n(question="Pick many"),
                            "es": citric.objects.QuestionL10n(question="Elige varias"),
                        },
                        subquestions=[
                            citric.objects.Question(
                                title="SQ1",
                                type=enums.QuestionType.LONG_FREE_TEXT,
                                l10ns={
                                    "en": citric.objects.QuestionL10n(question="Red"),
                                    "es": citric.objects.QuestionL10n(question="Rojo"),
                                },
                                attributes={"cssclass": "red"},
                            ),
                            citric.objects.Question(
                                title="SQ2",
                                type=enums.QuestionType.LONG_FREE_TEXT,
                                l10ns={
                                    "en": citric.objects.QuestionL10n(question="Blue"),
                                    "es": citric.objects.QuestionL10n(question="Azul"),
                                },
                            ),
                        ],
                    ),
                ],
            ),
        ],
    )

    survey_id = client.import_survey(survey.to_lss())
    try:
        with subtests.test(msg="survey title"):
            props = client.get_language_properties(survey_id)
            assert props["surveyls_title"] == "Composed Survey"

        with subtests.test(msg="no administrator email by default"):
            assert not client.get_survey_properties(survey_id)["adminemail"]

        with subtests.test(msg="groups"):
            groups = client.list_groups(survey_id)
            assert {g["group_name"] for g in groups} == {"First group", "Second group"}

        questions = client.list_questions(survey_id)
        with subtests.test(msg="questions"):
            titles = sorted(q["title"] for q in questions)
            assert titles == ["Q1", "Q2", "Q3", "SQ1", "SQ2"]

        with subtests.test(msg="translated questions and subquestions"):
            texts = {
                q["title"]: q["question"]
                for q in client.list_questions(survey_id, language="es")
            }
            assert texts["Q3"] == "Elige varias"
            assert texts["SQ1"] == "Rojo"
            assert texts["SQ2"] == "Azul"

        with subtests.test(msg="answer options"):
            q2 = next(q for q in questions if q["title"] == "Q2")
            question_props = client.get_question_properties(
                q2["qid"],
                settings=["answeroptions"],
            )
            assert set(question_props["answeroptions"]) == {"A1", "A2"}

        with subtests.test(msg="question attributes"):
            question_props = client.get_question_properties(
                q2["qid"],  # pyright: ignore[reportPossiblyUnboundVariable]
                settings=["attributes"],
            )
            attributes = question_props["attributes"]
            assert isinstance(attributes, dict)
            assert attributes["answer_order"] == "random"

        with subtests.test(msg="subquestion attributes"):
            sq1 = next(q for q in questions if q["title"] == "SQ1")
            attributes = client.get_question_properties(
                sq1["qid"],
                settings=["attributes"],
            )["attributes"]
            assert isinstance(attributes, dict)
            assert attributes["cssclass"] == "red"
    finally:
        client.delete_survey(survey_id)


@pytest.mark.integration_test
def test_copy_survey_destination_id(client: citric.Client, survey_id: int):
    """Test copying a survey with a destination survey ID."""
    # Copy a survey, specifying a new survey ID
    copied = client.copy_survey(
        survey_id,
        NEW_SURVEY_NAME,
        destination_survey_id=9797,
    )

    assert copied["status"] == "OK"
    assert copied["newsid"] == 9797


@pytest.mark.integration_test
def test_group(client: citric.Client, server_version: semver.Version):
    """Test group methods."""
    # Create a new survey
    survey_id = client.add_survey(None, "New Survey", "en")

    # Import a group
    with Path("./examples/group.lsg").open("rb") as f:
        imported_group = client.import_group(f, survey_id)

    # Create a new group
    created_group = client.add_group(
        survey_id,
        "Second Group",
        description="A new group",
    )

    # Get group properties
    group_props = check_type(
        client.get_group_properties(imported_group),
        GroupProperties,
    )
    assert group_props["gid"] == imported_group
    assert group_props["sid"] == survey_id
    assert group_props["group_name"] == "First Group"
    assert group_props["description"] == "<p>A new group</p>"
    assert group_props["group_order"] == 1

    group_props = check_type(
        client.get_group_properties(created_group),
        GroupProperties,
    )
    assert group_props["gid"] == created_group
    assert group_props["sid"] == survey_id
    assert group_props["group_name"] == "Second Group"
    assert group_props["description"] == "A new group"
    assert group_props["group_order"] == 2

    questions = sorted(
        client.list_questions(survey_id, imported_group),
        key=operator.itemgetter("qid"),
    )

    assert any(q["question"] == "<p><strong>First question</p>" for q in questions)
    assert any(q["question"] == "<p><strong>Second question</p>" for q in questions)

    # Update group properties
    response = client.set_group_properties(created_group, group_order=1)
    assert response == {"group_order": True}

    new_props = check_type(
        client.get_group_properties(created_group, settings=["group_order"]),
        GroupProperties,
    )
    assert new_props["group_order"] == 1

    with assert_status_error(
        "Error: Invalid group ID",
        server_version,
        error_code="ERR_INVALID_GROUP",
    ):
        client.set_group_properties(99999, group_order=1)

    # Delete group
    client.delete_group(survey_id, imported_group)
    with assert_status_error(
        "Error: Invalid group ID",
        server_version,
        error_code="ERR_INVALID_GROUP",
    ):
        client.get_group_properties(survey_id)


@pytest.mark.integration_test
def test_import_group_from_object(
    client: citric.Client,
    survey_id: int,
    subtests: pytest.Subtests,
):
    """Test importing a group composed with `citric.objects.QuestionGroup`."""
    client.add_language(survey_id, "es")
    group = citric.objects.QuestionGroup(
        title="Composed group",
        description="About",
        l10ns={"es": citric.objects.GroupL10n(title="Grupo", description="Acerca")},
        relevance="1 == 1",
        randomization_group="random",
        questions=[
            citric.objects.Question(
                title="NEW1",
                type=enums.QuestionType.ARRAY,
                l10ns={
                    "en": citric.objects.QuestionL10n(question="Rate"),
                    "es": citric.objects.QuestionL10n(question="Evalúa"),
                },
                subquestions=[
                    citric.objects.Question(
                        title="SQ1",
                        type=enums.QuestionType.LONG_FREE_TEXT,
                        l10ns={
                            "en": citric.objects.QuestionL10n(question="Price"),
                            "es": citric.objects.QuestionL10n(question="Precio"),
                        },
                    ),
                ],
                answer_options=[
                    citric.objects.AnswerOption(
                        code="A1",
                        l10ns={"en": "Good", "es": "Bien"},
                    ),
                ],
            ),
        ],
    )

    group_id = client.import_group(group.to_lsg(), survey_id)

    with subtests.test(msg="group settings"):
        props = client.get_group_properties(group_id)
        assert props["group_name"] == "Composed group"
        assert props["description"] == "About"
        assert props["grelevance"] == "1 == 1"
        assert props["randomization_group"] == "random"

    with subtests.test(msg="group translations"):
        props = client.get_group_properties(group_id, language="es")
        assert props["group_name"] == "Grupo"
        assert props["description"] == "Acerca"

    with subtests.test(msg="questions and subquestions"):
        texts = {
            q["title"]: q["question"]
            for q in client.list_questions(survey_id, group_id, language="es")
        }
        assert texts == {"NEW1": "Evalúa", "SQ1": "Precio"}

    with subtests.test(msg="answer options"):
        question = next(
            q
            for q in client.list_questions(survey_id, group_id)
            if q["title"] == "NEW1"
        )
        question_props = client.get_question_properties(
            question["qid"],
            settings=["answeroptions"],
        )
        assert set(question_props["answeroptions"]) == {"A1"}


@pytest.mark.integration_test
def test_import_group_with_name(client: citric.Client, survey_id: int):
    """Test importing a group with a custom name."""
    with Path("./examples/group.lsg").open("rb") as f:
        group_id = client.import_group(f, survey_id, name="Custom Name")

    group_props = client.get_group_properties(group_id)
    assert group_props["group_name"] == "Custom Name"


@pytest.mark.integration_test
def test_import_group_with_description(client: citric.Client, survey_id: int):
    """Test importing a group with a custom description."""
    with Path("./examples/group.lsg").open("rb") as f:
        group_id = client.import_group(f, survey_id, description="Custom description")

    group_props = client.get_group_properties(group_id)
    assert group_props["description"] == "Custom description"


@pytest.mark.integration_test
def test_question(
    client: citric.Client,
    server_version: semver.VersionInfo,
    survey_id: int,
    question_with_free_text: citric.objects.Question,
):
    """Test question methods."""
    group_id = client.add_group(survey_id, "Test Group")

    # Question has "es"-specific properties, so the survey needs to support it
    # https://github.com/LimeSurvey/LimeSurvey/commit/13af3bb69
    assert client.add_language(survey_id, "es") == {"status": "OK"}

    # Import a question from a Question object
    question_id = client.import_question(
        question_with_free_text.to_lsq(),
        survey_id,
        group_id,
    )

    # Get question properties
    l10n_en = "en"
    props = check_type(
        client.get_question_properties(question_id, language=l10n_en),
        QuestionProperties,
    )

    # test language-specific question properties
    assert question_with_free_text.l10ns[l10n_en].question == props["question"]
    assert not props["help"]
    assert not props["script"]
    assert isinstance(props["questionl10ns"], dict)
    assert props["questionl10ns"] == {
        "id": IsPositiveInt(),
        "qid": question_id,
        "question": question_with_free_text.l10ns[l10n_en].question,
        "help": "",
        "script": "",
        "language": l10n_en,
    }

    assert props["gid"] == group_id
    assert props["qid"] == question_id
    assert props["sid"] == survey_id
    assert props["type"] == enums.QuestionType.LONG_FREE_TEXT
    assert props["title"] == question_with_free_text.title
    assert props["mandatory"] == "N"

    # test with another language
    l10n_es = "es"
    props = client.get_question_properties(question_id, language=l10n_es)
    assert props["question"] == question_with_free_text.l10ns[l10n_es].question
    assert not props["help"]
    assert not props["script"]
    assert isinstance(props["questionl10ns"], dict)
    assert props["questionl10ns"] == {
        "id": IsPositiveInt(),
        "qid": question_id,
        "question": question_with_free_text.l10ns[l10n_es].question,
        "help": "",
        "script": "",
        "language": l10n_es,
    }

    # Update question properties
    response = client.set_question_properties(question_id, mandatory="Y")
    assert response == {"mandatory": True}

    new_props = client.get_question_properties(question_id, settings=["mandatory"])
    assert new_props["mandatory"] == "Y"

    # Delete question
    client.delete_question(question_id)

    with assert_status_error(
        "No questions found",
        server_version,
        error_code="ERR_NO_DATA",
    ):
        client.list_questions(survey_id, group_id)

    # Import a question from a lsq file and apply some overrides
    new_title = f"NEW{uuid.uuid4().hex[:6].upper()}"
    new_text = f"New Text: {uuid.uuid4()}"
    new_help = f"New Help: {uuid.uuid4()}"
    question_id = client.import_question(
        question_with_free_text.to_lsq(),
        survey_id,
        group_id,
        mandatory=True,
        new_question_title=new_title,
        new_question_text=new_text,
        new_question_help=new_help,
    )

    props = client.get_question_properties(question_id)
    assert props["question"] == new_text
    assert props["help"] == new_help
    assert props["title"] == new_title
    assert props["mandatory"] == "Y"


@pytest.mark.integration_test
def test_import_question_with_subquestions(
    client: citric.Client,
    survey_id: int,
    faker: Faker,
):
    """Test importing a multiple-choice question with subquestions."""
    group_id = client.add_group(survey_id, "Subquestion Test Group")

    sq_titles = ["SQ001", "SQ002", "SQ003"]
    sq_texts = [faker.sentence() for _ in sq_titles]
    q = citric.objects.Question(
        title=faker.lexify("M??????", letters="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"),
        type=enums.QuestionType.CHECKBOXES_MULTIPLE_CHOICE,
        l10ns={"en": citric.objects.QuestionL10n(question=faker.sentence())},
        subquestions=[
            citric.objects.Question(
                title=title,
                type=enums.QuestionType.LONG_FREE_TEXT,
                l10ns={"en": citric.objects.QuestionL10n(question=text)},
            )
            for title, text in zip(sq_titles, sq_texts, strict=True)
        ],
    )

    question_id = client.import_question(q.to_lsq(), survey_id, group_id)

    props = client.get_question_properties(question_id, settings=["subquestions"])
    subquestions = sorted(
        props["subquestions"].values(),
        key=operator.itemgetter("title"),
    )

    expected = dict(zip(sq_titles, sq_texts, strict=True))
    assert len(subquestions) == len(sq_titles)
    for sq in subquestions:
        assert sq["title"] in expected
        assert sq["question"] == expected[sq["title"]]


@pytest.mark.integration_test
def test_import_question_answer_options(
    client: citric.Client,
    survey_id: int,
    faker: Faker,
    subtests: pytest.Subtests,
):
    """Test importing a list question with answer options."""
    group_id = client.add_group(survey_id, "Answer Options Test Group")

    answer_options = [
        citric.objects.AnswerOption(
            code=f"A{i + 1}",
            l10ns={"en": color_en, "es": color_es},
            sort_order=i + 1,
        )
        for i, (color_en, color_es) in enumerate([
            ("red", "rojo"),
            ("green", "verde"),
            ("blue", "azul"),
        ])
    ]

    q = citric.objects.Question(
        title=faker.lexify("L??????", letters="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"),
        type=enums.QuestionType.RADIO_BUTTONS_LIST,
        l10ns={
            "en": citric.objects.QuestionL10n(question="What's your favourite colour?"),
            "es": citric.objects.QuestionL10n(question="¿Cuál es tu color favorito?"),
        },
        answer_options=answer_options,
    )

    # Question has "es"-specific properties, so the survey needs to support it
    # https://github.com/LimeSurvey/LimeSurvey/commit/13af3bb69
    assert client.add_language(survey_id, "es") == {"status": "OK"}

    question_id = client.import_question(q.to_lsq(), survey_id, group_id)
    get_props = functools.partial(
        client.get_question_properties,
        question_id,
        settings=["answeroptions"],
    )

    for language in ["en", "es"]:
        with subtests.test(msg=f"{language=}"):
            props = check_type(get_props(language=language), QuestionProperties)
            answer_options_by_code = props["answeroptions"]
            assert isinstance(answer_options_by_code, dict)
            options = sorted(
                answer_options_by_code.values(),
                key=operator.itemgetter("order"),
            )

            expected_texts = [option.l10ns[language] for option in answer_options]
            assert all(
                opt["answer"] == expected
                for opt, expected in zip(options, expected_texts, strict=True)
            )


@pytest.mark.integration_test
def test_import_question_with_attributes(
    client: citric.Client,
    survey_id: int,
    faker: Faker,
):
    """Test that question attributes are imported correctly."""
    group_id = client.add_group(survey_id, "Attributes Test Group")

    css_class = faker.lexify("cls_??????", letters=string.ascii_lowercase)
    q = citric.objects.Question(
        title=faker.lexify("Q??????", letters="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"),
        type=enums.QuestionType.LONG_FREE_TEXT,
        l10ns={"en": citric.objects.QuestionL10n(question=faker.sentence())},
        attributes={"cssclass": css_class},
    )

    question_id = client.import_question(q.to_lsq(), survey_id, group_id)

    props = check_type(
        client.get_question_properties(question_id, settings=["attributes"]),
        QuestionProperties,
    )
    assert isinstance(props["attributes"], dict)
    assert props["attributes"]["cssclass"] == css_class


@pytest.mark.integration_test
def test_quota(
    client: citric.Client,
    server_version: semver.VersionInfo,
    survey_id: int,
    subtests: pytest.Subtests,
):
    """Test quota methods."""
    with assert_status_error(
        "No quotas found",
        server_version,
        error_code="ERR_NO_DATA",
    ):
        client.list_quotas(survey_id)

    quota_id = client.add_quota(
        survey_id,
        "Test Quota",
        100,
        message="No more responses allowed",
        url="https://example.com",
        url_description="Learn more",
    )

    # List quotas
    quotas = check_type(client.list_quotas(survey_id), list[QuotaListElement])
    assert len(quotas) == 1
    assert quotas[0]["id"] == quota_id

    # Get quota properties
    client.activate_survey(survey_id)
    props = check_type(client.get_quota_properties(quota_id), QuotaProperties)
    assert props["id"] == quota_id
    assert props["name"] == "Test Quota"
    assert props["qlimit"] == 100
    assert props["active"] == 1
    assert props["action"] == enums.QuotaAction.TERMINATE.integer_value

    # Language-specific quota properties
    with subtests.test(msg="language-specific quota properties"):
        assert props["quotals_message"] == "No more responses allowed"
        assert props["quotals_url"] == "https://example.com"
        assert props["quotals_urldescrip"] == "Learn more"

    with subtests.test(msg="completeCount"):
        props = check_type(client.get_quota_properties(quota_id), QuotaProperties)
        assert props["completeCount"] == 0

    # Set quota properties
    response = client.set_quota_properties(quota_id, qlimit=150)
    assert response["success"] is True
    assert response["message"]["qlimit"] == 150

    # Delete quota
    delete_response = client.delete_quota(quota_id)
    assert delete_response["status"] == "OK"

    with assert_status_error(
        "Error: Invalid quota ID",
        server_version,
        error_code="ERR_INVALID_QUOTA",
    ):
        client.get_quota_properties(quota_id)


@pytest.mark.parametrize(
    "action",
    [
        enums.QuotaAction.TERMINATE,
        enums.QuotaAction.CONFIRM_TERMINATE,
        enums.QuotaAction.TERMINATE_PAGES,
        enums.QuotaAction.TERMINATE_VISIBLE_HIDDEN,
    ],
)
@pytest.mark.integration_test
def test_add_quota(client: citric.Client, survey_id: int, action: enums.QuotaAction):
    """Test adding a quota."""
    quota_id = client.add_quota(survey_id, "Test Quota", 100, action=action)
    props = check_type(client.get_quota_properties(quota_id), QuotaProperties)
    assert props["action"] == action.integer_value


@pytest.mark.integration_test
def test_activate_survey(client: citric.Client, survey_id: int):
    """Test whether the survey gets activated."""
    properties_before = client.get_survey_properties(survey_id, ["active"])
    assert properties_before["active"] == "N"

    result = client.activate_survey(survey_id)
    assert result["status"] == "OK"

    properties_after = client.get_survey_properties(survey_id, ["active"])
    assert properties_after["active"] == "Y"


@pytest.mark.integration_test
def test_activate_survey_with_settings(
    server_version: semver.VersionInfo,
    client: citric.Client,
    survey_id: int,
):
    """Test whether the survey gets activated with the requested settings."""
    properties_before = client.get_survey_properties(
        survey_id,
        ["active", "anonymized", "ipaddr", "savequotaexit"],
    )
    assert properties_before["active"] == "N"
    assert properties_before["anonymized"] == "N"
    assert properties_before["ipaddr"] == "I"
    if server_version >= (7, 2, 0):
        assert properties_before["savequotaexit"] == "N"  # Available in 7.2.0+

    result = client.activate_survey(
        survey_id,
        user_activation_settings={
            "anonymized": True,
            "ipaddr": False,
            "savequotaexit": True,
        },
    )
    assert result["status"] == "OK"

    properties_after = client.get_survey_properties(
        survey_id,
        ["active", "anonymized", "ipaddr", "savequotaexit"],
    )
    assert properties_after["active"] == "Y"
    assert properties_after["anonymized"] == "Y"
    assert properties_after["ipaddr"] == "N"
    if server_version >= (7, 2, 0):
        assert properties_after["savequotaexit"] == "Y"  # Available in 7.2.0+


@pytest.mark.integration_test
def test_activate_tokens(
    client: citric.Client,
    survey_id: int,
    server_version: semver.VersionInfo,
):
    """Test whether the participants table gets activated."""
    client.activate_survey(survey_id)
    expected_status = "Error: No survey participant list"
    with assert_status_error(
        expected_status,
        server_version,
        error_code="ERR_NO_PARTICIPANT_TABLE",
    ):
        client.list_participants(survey_id)

    client.activate_tokens(survey_id, [1, 2, 3, 4, 5])

    with assert_status_error(
        "No survey participants found.",
        server_version,
        error_code="ERR_NO_DATA",
    ):
        client.list_participants(survey_id)


@pytest.mark.integration_test
def test_participants(
    faker: Faker,
    client: citric.Client,
    survey_id: int,
    participants: list[ParticipantData],
    subtests: pytest.Subtests,
):
    """Test participants methods."""
    client.activate_survey(survey_id)
    client.activate_tokens(survey_id, [1, 2])

    # Add participants
    added = client.add_participants(
        survey_id,
        participant_data=participants,
        create_tokens=False,
    )
    for p, d in zip(added, participants, strict=False):
        with subtests.test(msg="test new participants properties", token=d["token"]):
            assert p["email"] == d["email"]
            assert p["firstname"] == d["firstname"]
            assert p["lastname"] == d["lastname"]
            assert p["attribute_2"] == d["attribute_2"]  # type: ignore[typeddict-item]
            assert p["attribute_1"] == d["attribute_1"]  # type: ignore[typeddict-item]

    participants_list = client.list_participants(
        survey_id,
        attributes=["attribute_1", "attribute_2"],
    )

    # Confirm that the participants are deduplicated based on token
    assert len(participants_list) == 2

    # Check added participant properties
    for ple, d in zip(participants_list, participants[:2], strict=False):
        with subtests.test(msg="test new participants properties", token=ple["tid"]):
            assert ple["participant_info"]["email"] == d["email"]
            assert ple["participant_info"]["firstname"] == d["firstname"]
            assert ple["participant_info"]["lastname"] == d["lastname"]
            assert ple["attribute_1"] == d["attribute_1"]  # type: ignore[typeddict-item]  # ty:ignore[invalid-typed-dict-key]
            assert ple["attribute_2"] == d["attribute_2"]  # type: ignore[typeddict-item]  # ty:ignore[invalid-typed-dict-key]

    # Get participant properties
    for p, d in zip(added, participants[:2], strict=False):
        with subtests.test(msg="test updated participants properties", token=p["tid"]):
            properties = client.get_participant_properties(survey_id, p["tid"])
            assert properties["email"] == d["email"]
            assert properties["firstname"] == d["firstname"]
            assert properties["lastname"] == d["lastname"]
            assert properties["attribute_1"] == d["attribute_1"]  # type: ignore[typeddict-item]
            assert properties["attribute_2"] == d["attribute_2"]  # type: ignore[typeddict-item]

    # Update participant properties
    new_firstname = faker.first_name()
    new_attribute_1 = "Hamster person"

    response = client.set_participant_properties(
        survey_id,
        added[0]["tid"],
        firstname=new_firstname,
        attribute_1=new_attribute_1,
    )
    assert response["firstname"] == new_firstname
    assert response["lastname"] == added[0]["lastname"]
    assert response["attribute_1"] == new_attribute_1

    # Delete participants
    deleted = client.delete_participants(survey_id, [added[0]["tid"]])
    assert deleted == {added[0]["tid"]: "Deleted"}
    assert len(client.list_participants(survey_id)) == 1


@pytest.mark.integration_test
def test_list_participants_with_conditions(
    server_version: semver.Version,
    faker: Faker,
    client: citric.Client,
    survey_id: int,
):
    """Test list_participants with conditions."""
    tokens = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    participants: list[ParticipantData] = [
        {  # type: ignore[typeddict-item]
            "email": faker.email(domain="example.com"),
            "firstname": faker.first_name(),
            "lastname": faker.last_name(),
            "token": str(token),
            "attribute_1": faker.ssn(),
            "attribute_2": f"{['Dog', 'Cat', 'Bird'][i % 3]} person",
        }
        for i, token in enumerate(tokens)
    ]

    client.activate_survey(survey_id)
    client.activate_tokens(survey_id, attributes=tokens)
    client.add_participants(
        survey_id,
        participant_data=participants,
        create_tokens=False,
    )

    filtered = client.list_participants(survey_id, conditions={"tid": "2"})
    assert [p["tid"] for p in filtered] == [2]

    filtered = client.list_participants(survey_id, conditions={"tid": [">", "2"]})
    assert [p["tid"] for p in filtered] == [3, 4, 5, 6, 7, 8, 9, 10]

    filtered = client.list_participants(
        survey_id,
        conditions={
            "tid": [">", "5"],
            "attribute_2": ["=", "Dog person"],
        },
    )
    assert [p["tid"] for p in filtered] == [7, 10]

    filtered = client.list_participants(
        survey_id,
        conditions={"attribute_2": ["IN", "Dog person", "Cat person"]},
    )
    assert [p["tid"] for p in filtered] == [1, 2, 4, 5, 7, 8, 10]

    if server_version >= (7, 1, 0):
        filtered = client.list_participants(
            survey_id,
            conditions={"attribute_2": ["NOT IN", "Dog person", "Bird person"]},
        )
        assert [p["tid"] for p in filtered] == [2, 5, 8]


@pytest.mark.integration_test
def test_invite_participants(
    client: citric.Client,
    server_version: semver.VersionInfo,
    survey_id: int,
    participants: list[ParticipantData],
):
    """Test inviting participants to a survey."""
    client.activate_survey(survey_id)
    client.activate_tokens(survey_id, [1, 2])

    # Add participants
    client.add_participants(
        survey_id,
        participant_data=participants,
        create_tokens=False,
    )

    pending = enums.EmailSendStrategy.PENDING
    resend = enums.EmailSendStrategy.RESEND

    with assert_status_error(
        "Error: No candidate tokens",
        server_version,
        error_code="ERR_NO_DATA",
    ):
        client.invite_participants(survey_id, strategy=resend)

    participant_data = client.list_participants(survey_id, attributes=["sent"])
    assert participant_data[0]["sent"] == "N"
    assert participant_data[1]["sent"] == "N"

    assert client.invite_participants(survey_id, strategy=pending) == 0

    participant_data = client.list_participants(survey_id, attributes=["sent"])
    date_format = "%Y-%m-%d %H:%M"
    datetime.strptime(participant_data[0]["sent"], date_format)  # ruff: ignore[call-datetime-strptime-without-zone]
    datetime.strptime(participant_data[1]["sent"], date_format)  # ruff: ignore[call-datetime-strptime-without-zone]

    with assert_status_error(
        "Error: No candidate tokens",
        server_version,
        error_code="ERR_NO_DATA",
    ):
        client.invite_participants(survey_id, strategy=pending)

    assert client.invite_participants(survey_id, strategy=resend) == -2


@pytest.fixture
def responses() -> list[dict]:
    """Create responses for a survey."""
    return [
        {
            "G01Q01": "Long text 1",
            "G01Q02": "1",
            "G02Q04": "Y",
            "token": "T00000",
        },
        {
            "G01Q01": "Long text 2",
            "G01Q02": "5",
            "G02Q04": "N",
            "token": "T00001",
        },
        {
            "G01Q01": "Long text 3",
            "G01Q02": None,
            "G02Q04": "Y",
            "token": "T00002",
        },
    ]


@pytest.mark.integration_test
def test_responses_column_names(client: citric.Client, survey_id: int):
    """Test adding and updating responses using column names."""
    client.activate_survey(survey_id)
    client.set_survey_properties(survey_id, alloweditaftercompletion="Y")
    column = next(
        name
        for name, field in client.get_fieldmap(survey_id).items()
        if field.get("title") == "G01Q01"
    )

    with patch.object(client, "get_fieldmap") as mock_get_fieldmap:
        first = client.add_response(
            survey_id, {column: "One"}, map_question_codes=False
        )
        second, third = client.add_responses(
            survey_id,
            [{column: "Two"}, {column: "Three"}],
            map_question_codes=False,
        )
        assert client.update_response(
            survey_id,
            {"id": first, column: "New one"},
            map_question_codes=False,
        )
        assert client.update_responses(
            survey_id,
            [{"id": second, column: "New two"}],
            map_question_codes=False,
        ) == [True]
        mock_get_fieldmap.assert_not_called()

    exported = json.loads(client.export_responses(survey_id))["responses"]
    assert {int(r["id"]): r["G01Q01"] for r in exported} == {
        first: "New one",
        second: "New two",
        third: "Three",
    }


@pytest.mark.integration_test
def test_responses_subquestion_codes(
    client: citric.Client,
    survey_with_question_answers: int,
):
    """Test adding and updating responses using subquestion codes."""
    survey_id = survey_with_question_answers

    # Request the fieldmap before adding a question, to check it's not outdated later
    assert "SQ001" not in client._get_column_mapping(survey_id)

    # A question can have the same code as the subquestions of other questions
    group_id = client.list_groups(survey_id)[0]["gid"]
    question = citric.objects.Question(
        title="SQ001",
        type=enums.QuestionType.LONG_FREE_TEXT,
        l10ns={"en": citric.objects.QuestionL10n(question="Same code")},
    )
    client.import_question(question.to_lsq(), survey_id, group_id)

    client.activate_survey(survey_id)
    client.set_survey_properties(survey_id, alloweditaftercompletion="Y")

    # Both `Q01` and `Q02` have a subquestion `SQ001`
    answers = {
        "SQ001": "Some text",
        "Q01[SQ001]": "Y",
        "Q01[SQ003]": "Y",
        "Q02[SQ001]": "AO01",
        "Q02[SQ002]": "AO02",
    }
    response_id = client.add_response(survey_id, answers)
    (exported,) = json.loads(client.export_responses(survey_id))["responses"]
    assert exported == IsPartialDict(answers)

    changes = {"SQ001": "Other text", "Q02[SQ001]": "AO03"}
    assert client.update_response(survey_id, {"id": response_id, **changes})
    (exported,) = json.loads(client.export_responses(survey_id))["responses"]
    assert exported == IsPartialDict({**answers, **changes})


@pytest.mark.integration_test
def test_responses(  # ruff:ignore[too-many-statements]
    client: citric.Client,
    server_version: semver.VersionInfo,
    survey_id: int,
    responses: list[dict],
    tmp_path: Path,
    subtests: pytest.Subtests,
):
    """Test adding and exporting responses."""
    client.activate_survey(survey_id)
    client.activate_tokens(survey_id)

    # Add a single response to a survey
    assert client.add_response(survey_id, responses[0]) == 1

    # Add multiple responses to a survey
    assert client.add_responses(survey_id, responses[1:]) == [2, 3]

    # Update a response
    client.set_survey_properties(survey_id, alloweditaftercompletion="Y")
    responses[2]["G01Q01"] = "New long text 3"
    assert client.update_response(survey_id, responses[2]) is True

    responses[1]["G01Q02"] = "6"
    responses[2]["G01Q01"] = "New new long text 3"
    responses[2]["G02Q04"] = "N"
    assert client.update_responses(survey_id, responses[1:3]) == [True, True]

    with io.BytesIO() as file, io.TextIOWrapper(file, encoding="utf-8-sig") as textfile:
        file.write(client.export_responses(survey_id, file_format="csv"))
        file.seek(0)
        reader = csv.DictReader(textfile, delimiter=";")
        for i, row in enumerate(reader):
            assert row["G01Q01"] == (responses[i]["G01Q01"] or "")
            assert row["G01Q02"] == (responses[i]["G01Q02"] or "")
            assert row["G02Q04"] == responses[i]["G02Q04"]
            assert row["token"] == (responses[i]["token"] or "")
        file.seek(0)

        file.write(
            client.export_responses(survey_id, token="T00002", file_format="csv"),
        )
        file.seek(0)
        reader = csv.DictReader(textfile, delimiter=";")
        row = next(reader)
        assert row["G01Q01"] == "New new long text 3"
        assert not row["G01Q02"]
        assert row["token"] == "T00002"

    # Export existing response works
    client.export_responses(survey_id, token="T00000")

    with subtests.test(msg="Export selected fields by token"):
        json_data = json.loads(
            client.export_responses(survey_id, token="T00002", fields=["token"]),
        )
        assert json_data["responses"] == [{"token": "T00002"}]

    with subtests.test(msg="Convert Y to 'true' and N to 'false'"):
        json_responses = client.export_responses(
            survey_id,
            file_format="json",
            additional_options={
                "convertY": True,
                "yValue": "true",
                "convertN": True,
                "nValue": "false",
            },
        )
        json_data = json.loads(json_responses)
        for i, response in enumerate(json_data["responses"]):
            bool_string_value = "true" if responses[i]["G02Q04"] == "Y" else "false"
            assert response["G02Q04"] == bool_string_value

    with subtests.test(msg="Convert Y to 1 and N to 0"):
        json_responses = client.export_responses(
            survey_id,
            file_format="json",
            additional_options={
                "convertY": True,
                "yValue": 1,
                "convertN": True,
                "nValue": 0,
            },
        )
        json_data = json.loads(json_responses)
        for i, response in enumerate(json_data["responses"]):
            int_value = 1 if responses[i]["G02Q04"] == "Y" else 0
            assert response["G02Q04"] == int_value

    # Export responses as dictionaries
    with subtests.test(msg="Export responses as dictionaries"):
        dict_responses = check_type(
            client.export_responses_dict(survey_id, fields=["submitdate"]),
            list[ResponseData],
        )

        assert len(dict_responses) == 3
        assert all(set(resp) == {"submitdate"} for resp in dict_responses)

        with (
            patch.object(client, "export_responses", return_value='{"test": []}'),
            pytest.raises(
                ValueError, match=r"The received JSON has not the expected structure\."
            ),
        ):
            client.export_responses_dict(survey_id)

    # Save responses to a file
    filepath = tmp_path / "responses.json"
    client.save_responses(
        filepath,
        survey_id,
    )
    with filepath.open("r") as f:
        file_responses = json.load(f)

    assert len(file_responses["responses"]) == 3

    # Get response IDs for a token
    response_ids = client.get_response_ids(survey_id, token="T00000")
    assert response_ids == [1]

    # Delete a response and then fail to export it or update it
    client.delete_response(survey_id, 1)

    with assert_status_error(
        "No Response found for Token",
        server_version,
        error_code="ERR_NOT_FOUND",
    ):
        client.export_responses(survey_id, token="T00000")

    with assert_status_error(
        "No matching Response",
        server_version,
        error_code="ERR_NOT_FOUND",
    ):
        client.update_response(survey_id, responses[0])

    result = client.update_responses(survey_id, responses[0:2])

    assert len(result) == 2
    assert isinstance(result[0], LimeSurveyStatusError)
    assert result[0].args[0].startswith("No matching Response")
    assert result[1] is True


@pytest.mark.integration_test
def test_summary(
    client: citric.Client,
    server_version: semver.VersionInfo,
    survey_id: int,
    participants: list[ParticipantData],
    responses: list[dict],
    subtests: pytest.Subtests,
):
    """Test get_summary client method."""
    with (
        subtests.test(msg="Use get_summary"),
        pytest.raises(ValueError, match="Use get_summary"),
    ):
        client.get_summary_stat(survey_id, "all")  # type: ignore[arg-type]  # ty:ignore[invalid-argument-type]

    with (
        subtests.test(msg="Invalid stat name"),
        assert_status_error(
            "Invalid summary key",
            server_version,
            error_code="ERR_INVALID_PARAMETERS",
        ),
    ):
        client.get_summary_stat(survey_id, "not_valid")  # type: ignore[arg-type]  # ty:ignore[invalid-argument-type]

    with subtests.test(msg="Without a participants table"):
        assert client.get_summary(survey_id) is None

        with assert_status_error(
            "No available data",
            server_version,
            error_code="ERR_NO_DATA",
        ):
            client.get_summary_stat(survey_id, "token_count")

    with subtests.test(msg="Without responses"):
        client.activate_tokens(survey_id, [1, 2])
        client.add_participants(
            survey_id,
            participant_data=participants,
            create_tokens=False,
        )
        summary = check_type(client.get_summary(survey_id), SurveySummary)
        assert summary["token_count"] == 2
        assert "completed_responses" not in summary
        assert client.get_summary_stat(survey_id, "token_count") == 2

        with assert_status_error(
            "No available data",
            server_version,
            error_code="ERR_NO_DATA",
        ):
            client.get_summary_stat(survey_id, "completed_responses")

    with subtests.test(msg="With responses"):
        client.activate_survey(survey_id)
        client.add_responses(survey_id, responses)
        summary = check_type(client.get_summary(survey_id), SurveySummary)
        assert summary["completed_responses"] == 3
        assert summary["incomplete_responses"] == 0
        assert client.get_summary_stat(survey_id, "completed_responses") == 3


def assert_uploaded_files(  # ruff: ignore[undocumented-public-function]
    files: Iterable[tuple[ReadableFile, FileUploadResult, bytes]],
    subtests: pytest.Subtests,
) -> None:
    for down, up, content in files:
        with subtests.test(up["name"]):
            assert down["meta"]["filename"] == up["filename"]
            assert down["meta"]["size"] == up["size"]
            assert down["meta"]["ext"] == up["ext"]
            assert down["meta"]["name"] == up["name"]
            assert down["content"].read() == content


def assert_downloaded_files(  # ruff: ignore[undocumented-public-function]
    files: Iterable[tuple[Path, FileUploadResult, bytes]],
    subtests: pytest.Subtests,
) -> None:
    for path, up, content in files:
        with subtests.test(up["name"]):
            assert path.read_bytes() == content


@pytest.mark.parametrize(
    "by_response_id",
    [False, True],
    ids=["by_token", "by_response_id"],
)
@pytest.mark.integration_test
def test_response_files(  # ruff: ignore[too-many-locals]
    request: pytest.FixtureRequest,
    client: citric.Client,
    survey_id: int,
    file_upload_question: QuestionsListElement,
    tmp_path: Path,
    faker: Faker,
    server_version: semver.VersionInfo,
    subtests: pytest.Subtests,
    by_response_id: bool,  # ruff: ignore[boolean-annotated-positional-parameter]
) -> None:
    """Test response files."""
    token = "T00000"
    fieldname = fieldname_from_question(client, file_upload_question)

    # Upload two files
    with io.BytesIO() as file:
        content1 = faker.zip()
        file.write(content1)
        file.seek(0)
        result1 = client.upload_file_object(survey_id, fieldname, "file1.zip", file)

    with io.BytesIO() as file:
        content2 = faker.zip()
        file.write(content2)
        file.seek(0)
        result2 = client.upload_file_object(survey_id, fieldname, "file2.zip", file)

    # Add a response
    response_files = [result1, result2]
    fieldname_filecount = (
        f"{fieldname}_filecount"
        if server_version < LS7_FIELDNAME_CHANGE_VERSION
        else f"{fieldname}_Cfilecount"
    )
    responses = [
        {
            "token": token,
            fieldname: json.dumps(response_files),
            fieldname_filecount: len(response_files),
        },
    ]
    response_id, *_ = client.add_responses(survey_id, responses)
    assert response_id == 1

    export = json.loads(client.export_responses(survey_id, token=token))
    assert len(export["responses"]) == 1
    assert int(export["responses"][0]["id"]) == response_id
    assert len(json.loads(export["responses"][0]["G02Q03"])) == 2
    assert int(export["responses"][0]["G02Q03[filecount]"]) == 2

    download_dir = tmp_path / "downloads"
    download_dir.mkdir(parents=True, exist_ok=True)

    if by_response_id:
        get_file_objects = client.get_uploaded_file_objects(
            survey_id,
            response_id=response_id,
        )
        download_files = client.download_files(
            download_dir,
            survey_id,
            response_id=response_id,
        )
    else:
        get_file_objects = client.get_uploaded_file_objects(
            survey_id,
            token=token,
        )
        download_files = client.download_files(
            download_dir,
            survey_id,
            token=token,
        )

    files = zip(get_file_objects, [result1, result2], [content1, content2], strict=True)
    assert_uploaded_files(files, subtests)

    paths = zip(download_files, [result1, result2], [content1, content2], strict=True)
    assert_downloaded_files(paths, subtests)


@pytest.mark.integration_test
def test_file_upload(
    client: citric.Client,
    file_upload_question: QuestionsListElement,
    tmp_path: Path,
    faker: Faker,
):
    """Test uploading and downloading files from a survey."""
    filepath = tmp_path / "file.zip"
    filepath.write_bytes(faker.zip())

    sid = file_upload_question["sid"]
    filename = "upload.zip"
    fieldname = fieldname_from_question(client, file_upload_question)
    result = client.upload_file(sid, fieldname, filepath, filename=filename)
    assert result["success"]
    assert result["size"] == pytest.approx(filepath.stat().st_size / 1000, rel=5e-2)
    assert result["name"] == filename
    assert result["ext"] == "zip"
    assert "filename" in result
    assert "msg" in result


@pytest.mark.integration_test
def test_file_upload_no_filename(
    client: citric.Client,
    file_upload_question: QuestionsListElement,
    tmp_path: Path,
    faker: Faker,
):
    """Test uploading and downloading files from a survey without a filename."""
    filepath = tmp_path / "file.zip"
    filepath.write_bytes(faker.zip())

    sid = file_upload_question["sid"]
    fieldname = fieldname_from_question(client, file_upload_question)
    result_no_filename = client.upload_file(sid, fieldname, filepath)
    assert result_no_filename["success"]
    assert result_no_filename["size"] == pytest.approx(
        filepath.stat().st_size / 1000,
        rel=5e-2,
    )
    assert result_no_filename["name"] == quote(filepath.name)
    assert result_no_filename["ext"] == "zip"
    assert "filename" in result_no_filename
    assert "msg" in result_no_filename


@pytest.mark.integration_test
def test_file_upload_invalid_extension(
    client: citric.Client,
    file_upload_question: QuestionsListElement,
    server_version: semver.VersionInfo,
    tmp_path: Path,
    faker: Faker,
):
    """Test uploading and downloading files from a survey with an invalid extension."""
    filepath = tmp_path / "file.abc"
    filepath.write_bytes(faker.zip())

    sid = file_upload_question["sid"]
    fieldname = fieldname_from_question(client, file_upload_question)

    with assert_status_error(
        "The extension abc is not valid\\. Valid extensions are: zip",
        server_version,
        error_code="ERR_INVALID_EXTENSION",
    ):
        client.upload_file(sid, fieldname, filepath)


@pytest.mark.integration_test
def test_get_available_site_settings(client: citric.Client):
    """Test getting available site settings."""
    assert client.get_available_site_settings()


@pytest.mark.integration_test
def test_site_settings(client: citric.Client):
    """Test getting site settings."""
    assert client.get_available_languages() is None
    assert client.get_default_language() == "en"
    assert client.get_default_theme() == "vanilla"
    assert client.get_site_name() == "Citric - Test"
    assert isinstance(client.get_db_version(), int)


@pytest.mark.integration_test
def test_get_display_timezone(
    request: pytest.FixtureRequest,
    client: citric.Client,
    server_version: semver.VersionInfo,
):
    """Test getting display timezone."""
    request.applymarker(
        pytest.mark.xfail(
            server_version < (7, 0, 0),
            reason=(
                "Setting `displayTimezone` is not available in LimeSurvey "
                f"{server_version} < 7.0.0"
            ),
            raises=LimeSurveyStatusError,
            strict=True,
        ),
    )
    assert client.session.get_site_settings("displayTimezone") == "UTC"


@pytest.mark.integration_test
def test_missing_setting(client: citric.Client, server_version: semver.VersionInfo):
    """Test getting site settings."""
    with assert_status_error(
        "Invalid setting",
        server_version,
        error_code="ERR_INVALID_SETTING",
    ):
        client._get_site_setting("not_a_valid_setting")


@pytest.mark.integration_test
def test_cpdb(
    faker: Faker,
    client: citric.Client,
    server_version: semver.VersionInfo,
) -> None:
    """Test the CPDB methods."""

    def check_response(
        participants: list[Participant],
        *,
        update: bool = False,
        remove: bool = False,
    ) -> CPDBParticipantImportResult:
        return check_type(
            client.import_cpdb_participants(participants, update=update, remove=remove),
            CPDBParticipantImportResult,
        )

    participants = [
        Participant(
            email=faker.email(),
            firstname=faker.first_name(),
            lastname=faker.last_name(),
            participant_id=uuid.uuid4(),
            attributes={
                "favorite_color": "red",
            },
        ),
        Participant(
            email=faker.email(),
            firstname=faker.first_name(),
            lastname=faker.last_name(),
            participant_id=uuid.uuid4(),
        ),
    ]
    imported = check_response(participants)
    assert imported == IsPartialDict(ImportCount=2, UpdateCount=0)

    more_participants = [
        Participant(
            email=participants[0].email,
            firstname=participants[0].firstname,
            lastname=participants[0].lastname,
            participant_id=participants[0].participant_id,
            attributes={
                "favorite_color": "blue",
            },
        ),
        Participant(
            email=faker.email(),
            firstname=faker.first_name(),
            lastname=faker.last_name(),
            participant_id=uuid.uuid4(),
        ),
    ]
    imported = check_response(more_participants, update=True)
    assert imported == IsPartialDict(ImportCount=1, UpdateCount=1)

    # TODO(edgarrmondragon): Update this version
    # https://github.com/LimeSurvey/LimeSurvey/commit/d8b1b5f11f286dd47f85b35bf968560030a7705b
    if server_version.major >= 8:
        imported = check_response(more_participants[:1], update=True, remove=True)
        assert imported == IsPartialDict(ImportCount=0, UpdateCount=1, RemoveCount=1)

    # Versions 3.0.0 to 7.8.0 don't return InvalidParticipantIds
    # https://github.com/LimeSurvey/LimeSurvey/commit/072449e7b87f94ca6c69771e98abcd56435e9697
    # https://github.com/LimeSurvey/LimeSurvey/commit/4cd281828422abf94468052016eba8897d5ec9aa
    if (
        # Any 6.x version after 6.17.19
        server_version.major == 6 and server_version > (6, 17, 19)
    ) or (
        # 7.9.0 and later
        server_version >= (7, 9, 0)
    ):
        invalid_participant_id = Participant(
            email=faker.email(),
            firstname=faker.first_name(),
            lastname=faker.last_name(),
            participant_id="not-a-valid-uuid",  # type: ignore[arg-type] # ty: ignore[invalid-argument-type]
        )
        imported = check_response([invalid_participant_id])
        assert imported == IsPartialDict(
            ImportCount=0,
            UpdateCount=0,
            InvalidParticipantIds=["not-a-valid-uuid"],
        )


@pytest.mark.integration_test
def test_users(
    client: citric.Client,
    integration_username: str,
    server_version: semver.VersionInfo,
):
    """Test user methods."""
    all_users = client.list_users()
    assert len(all_users) == 1

    user_username = check_type(
        client.list_users(username=integration_username),
        list[UserDetails],
    )
    assert len(user_username) == 1
    assert user_username[0]["uid"] == 1

    user_id = check_type(client.list_users(user_id=1), list[UserDetails])
    assert len(user_id) == 1
    assert user_id[0]["uid"] == 1

    with assert_status_error(
        "Invalid username",
        server_version,
        error_code="ERR_INVALID_USER",
    ):
        client.list_users(username="not_a_valid_username")

    with assert_status_error(
        r"Invalid user (ID|id)",
        server_version,
        error_code="ERR_INVALID_USER",
    ):
        client.list_users(user_id=999999999)


@pytest.mark.integration_test
def test_survey_groups(client: citric.Client):
    """Test survey group methods."""
    assert len(client.list_survey_groups()) == 1


@pytest.mark.integration_test
def test_list_response_exports(
    request: pytest.FixtureRequest,
    client: citric.Client,
    server_version: semver.VersionInfo,
):
    """Test listing the available response export formats."""
    request.applymarker(
        pytest.mark.xfail(
            server_version < (7, 12, 0),
            reason=(
                "The `list_response_exports` method is not available in LimeSurvey "
                f"{server_version} < 7.12.0"
            ),
            raises=LimeSurveyApiError,
            strict=True,
        ),
    )

    formats = check_type(client.list_response_exports(), list[ResponseExportFormat])
    types = {export_format["type"] for export_format in formats}
    assert types >= set(enums.ResponsesExportFormat)
    assert sum(export_format["isDefault"] for export_format in formats) == 1


@pytest.mark.integration_test
def test_mail_registered_participants(
    client: citric.Client,
    server_version: semver.VersionInfo,
    survey_id: int,
    participants: list[ParticipantData],
    mailpit: MailpitClient,
    subtests: pytest.Subtests,
):
    """Test mail_registered_participants."""
    client.activate_survey(survey_id)
    client.activate_tokens(survey_id, [1, 2])
    client.add_participants(
        survey_id,
        participant_data=participants,
        create_tokens=False,
    )

    with subtests.test(msg="No initial emails"):
        assert mailpit.get_all()["total"] == 0

    # `mail_registered_participants` returns a non-error status messages even when
    # emails are sent successfully and that violates assumptions made by this
    # library about the meaning of `status` messages
    outcome = client.mail_registered_participants(survey_id)
    assert outcome == {
        "status": "0 left to send",
        "1": {
            "name": f"{participants[0]['firstname']} {participants[0]['lastname']}",
            "email": participants[0]["email"],
            "status": "OK",
            "warning": None,
            "error": None,
        },
        "2": {
            "name": f"{participants[1]['firstname']} {participants[1]['lastname']}",
            "email": participants[1]["email"],
            "status": "OK",
            "warning": None,
            "error": None,
        },
    }

    with subtests.test(msg="2 emails sent"):
        assert mailpit.get_all()["total"] == 2

    mailpit.delete()

    with assert_status_error(
        "Error: No candidate tokens",
        server_version,
        error_code="ERR_NO_DATA",
    ):
        client.mail_registered_participants(survey_id)

    with subtests.test(msg="No more emails sent"):
        assert mailpit.get_all()["total"] == 0


@pytest.mark.integration_test
def test_remind_participants(
    client: citric.Client,
    server_version: semver.VersionInfo,
    survey_id: int,
    participants: list[ParticipantData],
    mailpit: MailpitClient,
    subtests: pytest.Subtests,
):
    """Test remind_participants."""
    client.activate_survey(survey_id)
    client.activate_tokens(survey_id, [1, 2])
    client.add_participants(
        survey_id,
        participant_data=participants,
        create_tokens=False,
    )

    with subtests.test(msg="No initial emails"):
        assert mailpit.get_all()["total"] == 0

    # Use `call` to avoid error handling
    client.session.call("mail_registered_participants", survey_id)

    with subtests.test(msg="2 emails sent"):
        assert mailpit.get_all()["total"] == 2

    mailpit.delete()

    # `remind_participants` returns a non-error status messages even when emails are
    # sent successfully and that violates assumptions made by this library about the
    # meaning of `status` messages
    outcome = client.remind_participants(survey_id)
    assert outcome == {
        "status": "0 left to send",
        "1": {
            "name": f"{participants[0]['firstname']} {participants[0]['lastname']}",
            "email": participants[0]["email"],
            "status": "OK",
            "warning": None,
            "error": None,
        },
        "2": {
            "name": f"{participants[1]['firstname']} {participants[1]['lastname']}",
            "email": participants[1]["email"],
            "status": "OK",
            "warning": None,
            "error": None,
        },
    }

    with subtests.test(msg="2 reminders sent"):
        assert mailpit.get_all()["total"] == 2

    mailpit.delete()

    # Without a `min_days_between` throttle, the same participants remain
    # eligible for another reminder indefinitely, so require at least a day
    # since the last reminder to get no candidates.
    with assert_status_error(
        "Error: No candidate tokens",
        server_version,
        error_code="ERR_NO_DATA",
    ):
        client.remind_participants(survey_id, min_days_between=1)

    with subtests.test(msg="No more emails sent"):
        assert mailpit.get_all()["total"] == 0


@pytest.mark.integration_test
def test_save_statistics(client: citric.Client, survey_id: int, tmp_path: Path):
    """Test save_statistics."""
    file_path = tmp_path / "statistics.csv"

    with pytest.raises(
        LimeSurveyApiError,
        match="cannot be found in the database",
    ):
        client.save_statistics(file_path, survey_id)

    client.activate_survey(survey_id)
    assert (
        client.save_statistics(
            file_path,
            survey_id,
            file_format=enums.StatisticsExportFormat.HTML,
        )
        > 0
    )
    # Check that the contents are valid HTML
    content = file_path.read_bytes()
    soup = bs4.BeautifulSoup(content, "html.parser")

    # Find the table elements
    tables = soup.find_all("table")
    assert len(tables) == 4  # One for each question


class _RecordingTransport(Urllib3Transport):
    """Transport that records the RPC method of every request it sends.

    Authentication requests are slowed down, so that concurrent callers overlap with
    it and would each start their own session if the session weren't locked.
    """

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.rpc_methods: list[str] = []
        self._lock = threading.Lock()

    @override
    def request(
        self,
        method: str,
        url: str,
        *,
        data: str | bytes | Iterable[bytes] | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | None = None,
    ) -> HTTPResponse:
        rpc_method = json.loads(data)["method"] if isinstance(data, str) else None
        assert rpc_method is not None, "RPC method should not be None"
        with self._lock:
            self.rpc_methods.append(rpc_method)
        if rpc_method == "get_session_key":
            time.sleep(0.5)
        return super().request(
            method,
            url,
            data=data,
            headers=headers,
            timeout=timeout,
        )


@pytest.mark.integration_test
def test_async_to_thread(
    integration_url: str,
    integration_username: str,
    integration_password: str,
    client: citric.Client,
    survey_id: int,
):
    """Concurrent first calls on a new client authenticate only once."""
    # Use a different, already authenticated client to look up the questions, so
    # the client under test makes its first request from the worker threads.
    question_ids = [q["qid"] for q in client.list_questions(survey_id)]
    assert len(question_ids) >= 3

    transport = _RecordingTransport(maxsize=len(question_ids))

    async def fetch_all(new_client: citric.Client) -> list[Any]:
        # A dedicated executor with a thread per call guarantees the calls overlap.
        with ThreadPoolExecutor(max_workers=len(question_ids)) as executor:
            loop = asyncio.get_running_loop()

            # `create_task` requires a coroutine, but `run_in_executor` returns a future
            async def get_properties(qid: int) -> QuestionProperties:
                return await loop.run_in_executor(
                    executor,
                    new_client.get_question_properties,
                    qid,
                )

            async with asyncio.TaskGroup() as tg:
                tasks = [tg.create_task(get_properties(qid)) for qid in question_ids]
            return [task.result() for task in tasks]

    with citric.Client(
        f"{integration_url}/index.php/admin/remotecontrol",
        integration_username,
        integration_password,
        transport=transport,
    ) as new_client:
        results = asyncio.run(fetch_all(new_client))

    assert all("question" in props for props in results)
    assert transport.rpc_methods.count("get_session_key") == 1
