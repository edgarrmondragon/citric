# Copyright (c) 2026 Edgar Ramírez-Mondragón
# pyright: reportTypedDictNotRequiredAccess=none

"""Integration tests for the REST client."""

from __future__ import annotations

import base64
import contextlib
import io
import json
import operator
import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
import requests
import semver
from typeguard import check_type

from citric.exceptions import LimeSurveyApiError, LimeSurveyStatusError
from citric.rest import RESTClient
from citric.types.rest import (
    RESTExpressionValidation,
    RESTLanguage,
    RESTQuestionField,
    RESTResponseFilter,
    RESTSiteSettings,
    RESTStatisticsDateValues,
    RESTStatisticsGlance,
    RESTStatisticsOverviewResponse,
    RESTStatisticsPage,
    RESTSurveyArchive,
    RESTSurveyDetail,
    RESTSurveyGroupList,
    RESTSurveyImageUploadResult,
    RESTSurveyImportResult,
    RESTSurveyLogic,
    RESTSurveyResponsesPage,
    RESTSurveyResponsesPatchResult,
    RESTSurveyTemplate,
    RESTTranslations,
    RESTUser,
    RESTUserDetail,
    RESTUserPermissions,
    RESTVersionInfo,
)
from tests.fixtures import fieldname_from_question

if TYPE_CHECKING:
    from collections.abc import Generator

    from faker import Faker

    from citric import Client
    from citric.types import QuestionsListElement


# A 1x1 image
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAA"
    "AABJRU5ErkJggg=="
)


@pytest.fixture(scope="module")
def rest_client(
    client: Client,
    integration_url: str,
    integration_username: str,
    integration_password: str,
) -> Generator[RESTClient, None, None]:
    """LimeSurvey REST API client."""
    with RESTClient(
        integration_url,
        integration_username,
        integration_password,
    ) as api_client:
        yield api_client

    with contextlib.suppress(LimeSurveyStatusError):
        for survey in client.list_surveys(integration_username):
            client.delete_survey(survey["sid"])


@pytest.mark.integration_test
def test_refresh_token(rest_client: RESTClient) -> None:
    """Test refreshing the token."""
    session_id = rest_client.session_id
    rest_client.refresh_token()
    assert session_id != rest_client.session_id


@pytest.mark.integration_test
def test_get_surveys(rest_client: RESTClient, survey_id: int) -> None:
    """Test getting surveys."""
    surveys = rest_client.get_surveys()
    assert len(surveys) > 0

    survey = next(filter(lambda s: s["sid"] == survey_id, surveys), None)
    assert survey is not None


@pytest.mark.integration_test
def test_get_survey_details(rest_client: RESTClient, survey_id: int) -> None:
    """Test getting surveys."""
    survey = check_type(
        rest_client.get_survey_details(survey_id=survey_id),
        RESTSurveyDetail,
    )
    assert survey["sid"] == survey_id


@pytest.mark.integration_test
def test_import_survey(
    request: pytest.FixtureRequest,
    rest_client: RESTClient,
    server_version: semver.Version,
):
    """Test importing a survey."""
    if server_version < semver.Version(7, 8, 0):
        pytest.skip("REST survey import requires LimeSurvey 7.8.0")

    filepath = request.config.rootpath / "examples" / "survey.lss"
    with filepath.open("rb") as f:
        result = check_type(rest_client.import_survey(f), RESTSurveyImportResult)

    assert int(result["newsid"])
    assert result["questions"] > 0


@pytest.mark.integration_test
def test_upload_image(
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
):
    """Test uploading an image to a survey."""
    if server_version < semver.Version(6, 10, 4):  # pragma: no cover
        pytest.skip("Uploading survey images requires LimeSurvey 6.10.4")

    result = check_type(
        rest_client.surveys.upload_image(survey_id, "logo.png", io.BytesIO(PNG)),
        RESTSurveyImageUploadResult,
    )
    assert result["uploaded"]["filePath"].endswith(f"/{survey_id}/images/logo.png")

    # The image is served from the returned path
    response = requests.get(
        f"{rest_client.url}{result['uploaded']['filePath']}",
        timeout=10,
    )
    response.raise_for_status()
    assert response.content == PNG

    with pytest.raises(LimeSurveyApiError, match="not a supported image format"):
        rest_client.surveys.upload_image(survey_id, "logo.png", io.BytesIO(b"text"))


@pytest.mark.integration_test
def test_get_template(
    client: Client,
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
    git_reference: str | None,
):
    """Test getting the rendered page of a survey."""
    # Older versions request the page from the URL used by the client, and its port
    # isn't available inside the container. The fix is in 7.10.0 and in the v6.x branch,
    # which still reports the version of the last release without it, 6.17.19.
    has_fix = (
        server_version >= semver.Version(7, 10, 0)
        or semver.Version(6, 17, 19) < server_version < semver.Version(7, 0, 0)
        or git_reference == "refs/heads/v6.x"
    )
    if not has_fix:
        with pytest.raises(LimeSurveyApiError, match="could not be retrieved"):
            rest_client.surveys.get_template(survey_id)
        return

    client.add_language(survey_id, "es")

    result = check_type(
        rest_client.surveys.get_template(survey_id),
        RESTSurveyTemplate,
    )
    assert result["title"] == "Test Survey"
    assert '<html lang="en"' in result["template"]

    result = check_type(
        rest_client.surveys.get_template(survey_id, language="es"),
        RESTSurveyTemplate,
    )
    assert '<html lang="es"' in result["template"]


@pytest.mark.integration_test
def test_get_fieldnames(
    client: Client,
    rest_client: RESTClient,
    server_version: semver.Version,
):
    """Test getting the response columns of each question."""
    if server_version < semver.Version(7, 0, 0):
        pytest.skip("Question field names require LimeSurvey 7.0.0")

    with Path("./examples/answers.lss").open("rb") as file:
        survey_id = client.import_survey(file)

    try:
        fieldnames = check_type(
            rest_client.surveys.get_fieldnames(survey_id),
            dict[str, list[RESTQuestionField]],
        )
        fields = [field for fields in fieldnames.values() for field in fields]
        assert any(field["sqid"] for field in fields)
        assert {f["fieldname"] for f in fields} <= client.get_fieldmap(survey_id).keys()
    finally:
        client.delete_survey(survey_id)


@pytest.mark.integration_test
def test_get_fieldnames_empty(
    client: Client,
    rest_client: RESTClient,
    server_version: semver.Version,
):
    """Test getting the response columns of a survey without questions."""
    if server_version < semver.Version(7, 0, 0):
        pytest.skip("Question field names require LimeSurvey 7.0.0")

    survey_id = client.add_survey(777123, "Empty", "en")
    try:
        assert rest_client.surveys.get_fieldnames(survey_id) == {}
    finally:
        client.delete_survey(survey_id)


@pytest.mark.integration_test
def test_get_archives(
    client: Client,
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
):
    """Test getting the archived data of a survey."""
    if server_version < semver.Version(6, 15, 0):  # pragma: no cover
        pytest.skip("Survey archives require LimeSurvey 6.15.0")

    assert rest_client.surveys.get_archives(survey_id) == []

    client.activate_survey(survey_id)
    client.add_response(survey_id, {"submitdate": "2026-01-01 00:00:00"})
    rest_client.surveys.patch(
        survey_id,
        [
            {
                "entity": "surveyStatus",
                "op": "update",
                "id": survey_id,
                "props": {"deactivate": True},
            },
        ],
    )

    (archive,) = check_type(
        rest_client.surveys.get_archives(survey_id),
        list[RESTSurveyArchive],
    )
    assert archive["count"] == 1
    assert "questions" in archive["types"]

    client.activate_survey(survey_id)
    archives = check_type(
        rest_client.surveys.get_archives(survey_id),
        list[RESTSurveyArchive],
    )
    assert archives[0]["timestamp"] == archive["timestamp"]
    if server_version >= semver.Version(6, 16, 0):  # pragma: no branch
        assert archives[-1]["timestamp"] == 0


@pytest.mark.integration_test
def test_get_logic(
    client: Client,
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
):
    """Test checking the logic of a survey."""
    if server_version < semver.Version(7, 0, 1):
        pytest.skip("Survey logic requires LimeSurvey 7.0.1")

    result = check_type(rest_client.surveys.get_logic(survey_id), RESTSurveyLogic)
    assert result["errors"] == 0
    assert result["html"]

    question = client.list_questions(survey_id)[0]
    client.set_question_properties(question["qid"], relevance="missing_variable == 1")

    result = rest_client.surveys.get_logic(
        survey_id,
        question_id=question["qid"],
        language="en",
        assessments=False,
    )
    assert result["errors"] > 0


@pytest.mark.integration_test
def test_validate_expression(
    client: Client,
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
    subtests: pytest.Subtests,
):
    """Test checking expressions."""
    if server_version < semver.Version(7, 4, 0):
        pytest.skip("Expression validation requires LimeSurvey 7.4.0")

    question_id = client.list_questions(survey_id)[0]["qid"]

    def _validate(expression: str, *, date_limit: bool = False) -> bool:
        result = check_type(
            rest_client.surveys.validate_expression(
                survey_id,
                question_id,
                expression,
                date_limit=date_limit,
            ),
            RESTExpressionValidation,
        )
        errors = [d for d in result["diagnostics"] if d["severity"] == "error"]
        assert result["valid"] is not bool(errors)
        return result["valid"]

    with subtests.test(msg="valid"):
        assert _validate("1 == 1")
        assert _validate("{1 == 1}")

    with subtests.test(msg="invalid"):
        assert not _validate("missing_variable == 1")

    with subtests.test(msg="error position"):
        expression = "1 == missing_variable"
        result = rest_client.surveys.validate_expression(
            survey_id,
            question_id,
            expression,
        )
        diagnostic = result["diagnostics"][0]
        text = expression[diagnostic["from"] : diagnostic["to"]]
        assert text == "missing_variable"

    if server_version >= semver.Version(7, 14, 0):  # pragma: no branch
        with subtests.test(msg="date limit"):
            assert _validate("2026-12-31", date_limit=True)
            assert not _validate("{1 == 1}", date_limit=True)


@pytest.mark.integration_test
def test_get_survey_responses(
    client: Client,
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
):
    """Test getting survey responses."""
    if server_version < semver.Version(7, 8, 0):
        pytest.skip("REST survey responses require LimeSurvey 7.8.0")

    client.activate_survey(survey_id)
    client.add_response(survey_id, {"submitdate": "2026-01-01 00:00:00"})

    result = check_type(
        rest_client.get_survey_responses(survey_id, page_size=10),
        RESTSurveyResponsesPage,
    )
    assert len(result["responses"]) == 1
    assert result["_meta"]["pagination"]["totalItems"] == 1

    # Field names in the `fields` parameter don't match the names in the response
    with pytest.raises(LimeSurveyApiError, match="No valid fields requested"):
        _ = check_type(
            rest_client.get_survey_responses(
                survey_id,
                page_size=10,
                fields=["submitDate"],
            ),
            RESTSurveyResponsesPage,
        )

    result = check_type(
        rest_client.get_survey_responses(
            survey_id,
            page_size=10,
            fields=["submitdate"],
        ),
        RESTSurveyResponsesPage,
    )
    assert len(result["responses"]) == 1
    assert set(result["responses"][0]) - {"submitdate"}, (
        "The `fields` parameter is respected, update this test and the "
        "`RESTSurveyResponsesPage` type"
    )

    # Files can only be listed for a file upload column
    with pytest.raises(LimeSurveyApiError):
        rest_client.get_survey_responses(survey_id, fields=["id"], unnest_files=True)


@pytest.mark.integration_test
def test_survey_responses_filter_set(
    client: Client,
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
    subtests: pytest.Subtests,
):
    """Test filtering survey responses by question, survey data and participant."""
    if server_version < semver.Version(7, 9, 0):
        pytest.skip("Filter sets require LimeSurvey 7.9.0")

    questions = {q["title"]: q for q in client.list_questions(survey_id)}
    text, choice = questions["G01Q01"], questions["G01Q02"]
    client.activate_survey(survey_id)
    client.activate_tokens(survey_id)
    client.add_participants(
        survey_id,
        participant_data=[
            {
                "email": f"{name}@example.com",
                "firstname": name,
                "lastname": "Test",
                "token": name,
            }
            for name in ("ana", "bob")
        ],
        create_tokens=False,
    )

    def add(answer: str, code: str, date: str, token: str) -> int:
        return client.add_response(
            survey_id,
            {
                fieldname_from_question(client, text): answer,
                fieldname_from_question(client, choice): code,
                "submitdate": f"{date} 12:00:00",
                "token": token,
            },
        )

    first = add("black coffee", "1", "2026-01-01", "ana")
    second = add("green tea", "2", "2026-02-01", "bob")
    third = add("iced coffee", "3", "2026-03-01", "bob")

    coffee: RESTResponseFilter = {
        "source": "question",
        "qid": text["qid"],
        "text": "coffee",
    }
    codes: RESTResponseFilter = {
        "source": "question",
        "qid": choice["qid"],
        "answerCodes": ["2", "3"],
    }
    dates: RESTResponseFilter = {
        "source": "surveyData",
        "field": "submitdate",
        "dateFrom": "2026-02-01",
        "dateTo": "2026-02-01",
    }
    only_first: RESTResponseFilter = {
        "source": "surveyData",
        "join": "or",
        "field": "id",
        "numberMin": first,
        "numberMax": first,
    }
    incomplete: RESTResponseFilter = {
        "source": "surveyData",
        "field": "completed",
        "included": "incomplete",
    }
    participant: RESTResponseFilter = {
        "source": "participant",
        "attribute": "email",
        "value": "ana@",
    }
    cases: dict[str, tuple[list[RESTResponseFilter], set[int]]] = {
        "text": ([coffee], {first, third}),
        "answer codes": ([codes], {second, third}),
        "dates": ([dates], {second}),
        "and": ([coffee, codes], {third}),
        "or": ([coffee, codes, only_first], {first, third}),
        "incomplete": ([incomplete], set()),
        "participant": ([participant], {first}),
        # Ignored by LimeSurvey, because it doesn't have a value to match
        "no value": (
            [{"source": "question", "qid": text["qid"]}],
            {first, second, third},
        ),
    }
    for name, (filter_set, expected) in cases.items():
        with subtests.test(msg=name):
            page = rest_client.responses.list_(survey_id, filter_set=filter_set)
            assert {response["id"] for response in page["responses"]} == expected

    content = rest_client.responses.export(survey_id, filter_set=[coffee])
    assert b"iced coffee" in content
    assert b"green tea" not in content

    # Questions from other surveys are rejected
    with pytest.raises(LimeSurveyApiError, match="999999"):
        rest_client.responses.list_(
            survey_id,
            filter_set=[{"source": "question", "qid": 999999, "text": "coffee"}],
        )


@pytest.mark.integration_test
def test_patch_survey_responses(
    client: Client,
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
):
    """Test updating and deleting survey responses."""
    if server_version < semver.Version(6, 16, 0):  # pragma: no cover
        pytest.skip("Patching REST survey responses requires LimeSurvey 6.16.0")

    client.activate_survey(survey_id)
    kept = client.add_response(survey_id, {"submitdate": "2026-01-01 00:00:00"})
    deleted = client.add_response(survey_id, {"submitdate": "2026-01-01 00:00:00"})

    result = check_type(
        rest_client.responses.patch(
            survey_id,
            [
                {
                    "entity": "response",
                    "op": "update",
                    "id": kept,
                    "props": {"submitdate": "2026-02-03 04:05:06"},
                },
                {"entity": "response", "op": "delete", "id": deleted},
            ],
        ),
        RESTSurveyResponsesPatchResult,
    )
    assert result == {"operationsApplied": 2}

    responses = client.export_responses_dict(survey_id)
    assert [response["id"] for response in responses] == [kept]
    assert responses[0]["submitdate"] == "2026-02-03 04:05:06"

    # Failed operations don't fail the request
    result = check_type(
        rest_client.responses.patch(
            survey_id,
            [
                {"entity": "response", "op": "delete", "id": deleted},
                {"entity": "response", "op": "delete", "id": ""},
            ],
        ),
        RESTSurveyResponsesPatchResult,
    )
    assert result["exceptionErrors"][0]["error"] == "Response not found"
    assert result["exceptionErrors"][0]["id"] == str(deleted)
    assert result["validationErrors"][0]["systemErrors"] == ["No entity id provided"]


@pytest.mark.integration_test
def test_patch_survey_responses_delete_files(
    client: Client,
    rest_client: RESTClient,
    file_upload_question: QuestionsListElement,
    server_version: semver.Version,
    faker: Faker,
):
    """Test deleting the files uploaded in a survey response."""
    if server_version < semver.Version(6, 16, 0):  # pragma: no cover
        pytest.skip("Patching REST survey responses requires LimeSurvey 6.16.0")

    survey_id = file_upload_question["sid"]
    fieldname = fieldname_from_question(client, file_upload_question)

    contents = {"file1.zip": faker.zip(), "file2.zip": faker.zip()}
    uploads = [
        client.upload_file_object(survey_id, fieldname, name, io.BytesIO(content))
        for name, content in contents.items()
    ]
    response_id = client.add_response(
        survey_id,
        {fieldname: json.dumps(uploads)},
        map_question_codes=False,
    )
    files = client.get_uploaded_file_objects(survey_id, response_id=response_id)
    assert {f["meta"]["name"]: f["content"].read() for f in files} == contents

    operations = [{"entity": "response-file", "op": "delete", "id": response_id}]
    result = check_type(
        rest_client.responses.patch(survey_id, operations),
        RESTSurveyResponsesPatchResult,
    )
    assert result == {"operationsApplied": 1}

    # The files are gone, but the response still lists them
    with pytest.raises(LimeSurveyStatusError, match="Could not find uploaded files"):
        client.get_uploaded_files(survey_id, response_id=response_id)

    [response] = json.loads(client.export_responses(survey_id))["responses"]
    assert [f["name"] for f in json.loads(response["G02Q03"])] == [
        "file1.zip (deleted)",
        "file2.zip (deleted)",
    ]

    # There are no files left to delete
    result = check_type(
        rest_client.responses.patch(survey_id, operations),
        RESTSurveyResponsesPatchResult,
    )
    assert result["operationsApplied"] == 0
    assert result["exceptionErrors"][0]["error"] == "Could not delete response file"


@pytest.mark.integration_test
def test_export_survey_responses(
    client: Client,
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
):
    """Test exporting survey responses."""
    if server_version < semver.Version(7, 0, 0):
        pytest.skip("REST survey responses export requires LimeSurvey 7.0.0")

    client.activate_survey(survey_id)
    client.add_response(survey_id, {"submitdate": "2026-01-01 00:00:00"})

    content = rest_client.export_survey_responses(survey_id)
    assert content
    assert b"Response ID" in content

    # Older versions don't reject unknown languages
    # https://github.com/LimeSurvey/LimeSurvey/commit/325d98e7fd98d00b07be1f40f972eb88a39c0c05
    effect = (
        contextlib.nullcontext()
        if server_version < semver.Version(7, 6, 0)
        else pytest.raises(LimeSurveyApiError, match="Invalid language specified")
    )
    with effect:
        _ = rest_client.export_survey_responses(survey_id, language="zz")


@pytest.mark.integration_test
def test_get_statistics(
    client: Client,
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
):
    """Test getting the statistics of a survey."""
    if server_version < semver.Version(7, 0, 0):
        pytest.skip("REST statistics require LimeSurvey 7.0.0")

    client.activate_survey(survey_id)
    client.add_response(survey_id, {"submitdate": "2026-01-01 00:00:00"})

    glance = check_type(
        rest_client.get_statistics_glance(survey_id),
        RESTStatisticsGlance,
    )
    assert glance["statistics"]["totalResponses"] == 1

    check_type(
        rest_client.get_statistics_overview(survey_id),
        RESTStatisticsOverviewResponse,
    )
    check_type(
        rest_client.get_statistics(survey_id, completed=True, page_size=5),
        RESTStatisticsPage,
    )


@pytest.mark.integration_test
def test_statistics_filter_set(
    client: Client,
    rest_client: RESTClient,
    survey_id: int,
    server_version: semver.Version,
):
    """Test filtering the statistics of a survey."""
    if server_version < semver.Version(7, 9, 0):
        pytest.skip("Filter sets require LimeSurvey 7.9.0")

    question = client.list_questions(survey_id)[1]
    column = fieldname_from_question(client, question)
    client.activate_survey(survey_id)
    ids = [client.add_response(survey_id, {column: code}) for code in ("1", "2", "3")]

    result = check_type(
        rest_client.statistics.get(
            survey_id,
            filter_set=[
                {
                    "source": "question",
                    "qid": question["qid"],
                    "answerCodes": ["2", "3"],
                },
                {"source": "surveyData", "field": "id", "numberMax": ids[1]},
            ],
        ),
        RESTStatisticsPage,
    )
    expected = rest_client.statistics.get(survey_id, min_id=ids[1], max_id=ids[1])
    assert result["statistics"] == expected["statistics"]
    assert result["statistics"] != rest_client.statistics.get(survey_id)["statistics"]


@pytest.mark.integration_test
def test_statistics_date_values(
    client: Client,
    rest_client: RESTClient,
    request: pytest.FixtureRequest,
    server_version: semver.Version,
):
    """Test getting the answers to a date question."""
    if server_version < semver.Version(7, 12, 0):
        pytest.skip("REST date values require LimeSurvey 7.12.0")

    # Turn the text question into a date question
    content = (request.config.rootpath / "examples" / "survey.lss").read_bytes()
    for old, new in ((b"[T]", b"[D]"), (b"[longfreetext]", b"[date]")):
        assert old in content
        content = content.replace(old, new)
    survey_id = client.import_survey(io.BytesIO(content))

    question, other = client.list_questions(survey_id)[:2]
    column = fieldname_from_question(client, question)
    client.activate_survey(survey_id)
    days = ("2026-01-01", "2026-01-01", "2026-02-01")
    ids = [client.add_response(survey_id, {column: f"{day} 00:00:00"}) for day in days]

    def get_days(**kwargs: Any) -> dict[str, int]:
        result = check_type(
            rest_client.statistics.get_date_values(
                survey_id,
                question["qid"],
                **kwargs,
            ),
            RESTStatisticsDateValues,
        )
        assert result["total"] == sum(sum(d.values()) for d in result["days"].values())
        return {day: sum(times.values()) for day, times in result["days"].items()}

    assert get_days() == {"2026-01-01": 2, "2026-02-01": 1}
    assert get_days(date_from="2026-01-02") == {"2026-02-01": 1}
    assert get_days(date_to="2025-01-01") == {}
    assert get_days(
        filter_set=[{"source": "surveyData", "field": "id", "numberMin": ids[1]}],
    ) == {"2026-01-01": 1, "2026-02-01": 1}

    with pytest.raises(LimeSurveyApiError, match="is no date question"):
        rest_client.statistics.get_date_values(survey_id, other["qid"])


@pytest.mark.integration_test
def test_get_version_info(rest_client: RESTClient):
    """Test getting the version information."""
    check_type(rest_client.get_version_info(), RESTVersionInfo)


@pytest.mark.integration_test
def test_get_survey_groups(rest_client: RESTClient):
    """Test getting the survey groups."""
    groups = check_type(rest_client.get_survey_groups(), RESTSurveyGroupList)
    assert groups["surveyGroups"]


@pytest.mark.integration_test
def test_get_site_settings(rest_client: RESTClient, server_version: semver.Version):
    """Test getting the site settings."""
    settings = check_type(rest_client.get_site_settings(), RESTSiteSettings)
    assert settings["siteName"]

    if server_version >= semver.Version(6, 9, 0):  # pragma: no branch
        assert settings["languages"]["es"]["rtl"] is False
        assert settings["dateFormats"]["6"]["phpdate"] == "Y-m-d"


@pytest.mark.integration_test
def test_users(rest_client: RESTClient, server_version: semver.Version):
    """Test getting all users and the details of one."""
    user = check_type(rest_client.users.list_(), list[RESTUser])[0]

    if server_version < semver.Version(6, 10, 4):  # pragma: no cover
        pytest.skip("REST user details require LimeSurvey 6.10.4")

    detail = check_type(rest_client.users.get(user["uid"]), RESTUserDetail)
    assert detail["name"] == user["name"]

    with pytest.raises(LimeSurveyApiError, match="USER_NOT_FOUND"):
        rest_client.users.get(999999)


@pytest.mark.integration_test
def test_user_permissions(
    rest_client: RESTClient,
    server_version: semver.Version,
    survey_id: int,
):
    """Test getting the permissions of the authenticated user."""
    if server_version < semver.Version(6, 17, 0):  # pragma: no cover
        pytest.skip("REST user permissions require LimeSurvey 6.17.0")

    result = check_type(rest_client.users.get_permissions(), RESTUserPermissions)
    assert result["permissions"]["global"]["superadmin"]["read"] is True
    assert "effective" not in result["permissions"]

    result = check_type(
        rest_client.users.get_permissions(survey_id),
        RESTUserPermissions,
    )
    if server_version >= semver.Version(7, 5, 0):
        assert result["permissions"]["effective"]["surveyRead"] is True
    if server_version >= semver.Version(7, 16, 0):
        assert result["permissionsHash"]


@pytest.mark.integration_test
def test_user_settings(rest_client: RESTClient, server_version: semver.Version):
    """Test setting and getting settings of the authenticated user."""
    if server_version < semver.Version(6, 16, 0):  # pragma: no cover
        pytest.skip("REST user settings require LimeSurvey 6.16.0")

    name = f"citric_{uuid.uuid4().hex}"
    with pytest.raises(LimeSurveyApiError, match="SETTING_NOT_FOUND"):
        rest_client.users.get_setting(name)

    for value in ("a b", ""):
        rest_client.users.set_setting(name, value)
        assert rest_client.users.get_setting(name) == value


@pytest.mark.integration_test
def test_i18n(rest_client: RESTClient, server_version: semver.Version):
    """Test getting translations and languages, and reporting missing translations."""
    if server_version < semver.Version(6, 15, 0):  # pragma: no cover
        pytest.skip("REST translations require LimeSurvey 6.15.0")

    result = check_type(rest_client.i18n.get("es"), RESTTranslations)
    assert result["translations"]["Spanish"] == "Español"

    with pytest.raises(LimeSurveyApiError, match="Translation file not found"):
        rest_client.i18n.get("zz")

    languages = check_type(
        rest_client.i18n.get_languages("es"),
        dict[str, RESTLanguage],
    )
    assert languages == result["languages"]
    assert languages["ar"]["rtl"] is True
    # Some versions of LimeSurvey ignore the requested language
    assert languages["es"]["description"] in {"Spanish", "Español"}

    text = f"Citric test {uuid.uuid4()}"
    message = rest_client.i18n.add_missing([text, "Spanish"])
    assert f"saved: {text}." in message
    assert "already exist: Spanish." in message


@pytest.mark.integration_test
def test_patch_survey_details(rest_client: RESTClient, survey_id: int) -> None:
    """Test getting surveys."""
    original = rest_client.get_survey_details(survey_id=survey_id)
    anonymized = original["anonymized"]
    token_length = original["tokenLength"]

    result = rest_client.update_survey_details(
        survey_id=survey_id,
        anonymized=not anonymized,
        tokenLength=token_length + 10,
    )
    expected = {
        "operationsApplied": 1,
    }
    assert result == expected

    updated = rest_client.get_survey_details(survey_id=survey_id)
    assert updated["anonymized"] is (not anonymized)
    assert updated["tokenLength"] == token_length + 10


@pytest.mark.integration_test
def test_update_question_answers(
    rest_client: RESTClient,
    survey_with_question_answers: int,
) -> None:
    """Test updating question answers."""

    def _question_answers(s: RESTSurveyDetail) -> tuple[int, list]:
        question = next(
            q for q in s["questionGroups"][0]["questions"] if q.get("answers")
        )
        return question["qid"], question["answers"]

    survey = rest_client.get_survey_details(survey_id=survey_with_question_answers)
    qid, answers = _question_answers(survey)
    sorted_answers = sorted(answers, key=operator.itemgetter("sortOrder"))
    assert len(sorted_answers) == 5
    assert sorted_answers[0]["l10ns"]["en"]["answer"] == "Too much"
    assert sorted_answers[2]["l10ns"]["en"]["answer"] == "Just Right"
    assert sorted_answers[4]["l10ns"]["en"]["answer"] == "Too little"

    # Update text of answers
    sorted_answers[0]["l10ns"]["en"]["answer"] = "TOO MUCH!"
    sorted_answers[2]["l10ns"]["en"]["answer"] = "JAR"
    sorted_answers[4]["l10ns"]["en"]["answer"] = "TOO LITTLE!"

    operations = rest_client.patch_survey(
        survey_id=survey_with_question_answers,
        patch_operations=[
            {
                "entity": "answer",
                "op": "update",
                "id": qid,
                "props": [
                    # This removes the other answers
                    sorted_answers[0],
                    sorted_answers[2],
                    sorted_answers[4],
                ],
            },
        ],
    )
    assert operations["operationsApplied"] == 1

    survey = rest_client.get_survey_details(survey_id=survey_with_question_answers)
    qid, question_answers = _question_answers(survey)
    sorted_answers = sorted(question_answers, key=operator.itemgetter("sortOrder"))
    assert len(sorted_answers) == 3
    assert sorted_answers[0]["l10ns"]["en"]["answer"] == "TOO MUCH!"
    assert sorted_answers[1]["l10ns"]["en"]["answer"] == "JAR"
    assert sorted_answers[2]["l10ns"]["en"]["answer"] == "TOO LITTLE!"


@pytest.mark.integration_test
def test_patch_question(
    rest_client: RESTClient,
    survey_with_question_answers: int,
) -> None:
    """Test patching a question's properties."""
    survey = rest_client.get_survey_details(survey_id=survey_with_question_answers)
    question = survey["questionGroups"][0]["questions"][0]
    qid = question["qid"]

    result = rest_client.patch_survey(
        survey_id=survey_with_question_answers,
        patch_operations=[
            {
                "entity": "question",
                "op": "update",
                "id": qid,
                "props": {"mandatory": True},
            },
        ],
    )
    assert result["operationsApplied"] == 1

    updated_survey = rest_client.get_survey_details(
        survey_id=survey_with_question_answers
    )
    updated_question = next(
        q for q in updated_survey["questionGroups"][0]["questions"] if q["qid"] == qid
    )
    assert updated_question["mandatory"] is True


@pytest.mark.integration_test
def test_patch_question_l10n(
    rest_client: RESTClient,
    survey_with_question_answers: int,
) -> None:
    """Test patching question localizations."""
    survey = rest_client.get_survey_details(survey_id=survey_with_question_answers)
    question = survey["questionGroups"][0]["questions"][0]
    qid = question["qid"]
    new_text = "Updated question text"

    result = rest_client.patch_survey(
        survey_id=survey_with_question_answers,
        patch_operations=[
            {
                "entity": "questionL10n",
                "op": "update",
                "id": qid,
                "props": {"en": {"question": new_text}},
            },
        ],
    )
    assert result["operationsApplied"] == 1

    updated_survey = rest_client.get_survey_details(
        survey_id=survey_with_question_answers
    )
    updated_question = next(
        q for q in updated_survey["questionGroups"][0]["questions"] if q["qid"] == qid
    )
    assert updated_question["l10ns"]["en"]["question"] == new_text


@pytest.mark.integration_test
def test_patch_subquestions(
    rest_client: RESTClient,
    survey_with_question_answers: int,
) -> None:
    """Test patching subquestions."""

    def _subquestions(s: RESTSurveyDetail) -> tuple[int, list]:
        question = next(
            q for q in s["questionGroups"][0]["questions"] if q.get("subquestions")
        )
        return question["qid"], question["subquestions"]

    survey = rest_client.get_survey_details(survey_id=survey_with_question_answers)
    qid, subquestions = _subquestions(survey)
    assert subquestions

    new_text = "First option - updated"

    # Build updated props preserving all subquestions, modifying the first one
    updated_subquestions = [
        {**sq, "l10ns": {lang: {**l10n} for lang, l10n in sq["l10ns"].items()}}
        for sq in subquestions
    ]
    updated_subquestions[0]["l10ns"]["en"]["question"] = new_text

    result = rest_client.patch_survey(
        survey_id=survey_with_question_answers,
        patch_operations=[
            {
                "entity": "subquestion",
                "op": "update",
                "id": qid,
                "props": {str(i): sq for i, sq in enumerate(updated_subquestions)},
            },
        ],
    )
    assert result["operationsApplied"] == 1

    updated_survey = rest_client.get_survey_details(
        survey_id=survey_with_question_answers
    )
    _, result_subquestions = _subquestions(updated_survey)
    updated_first_sq = next(
        sq for sq in result_subquestions if sq["qid"] == subquestions[0]["qid"]
    )
    assert updated_first_sq["l10ns"]["en"]["question"] == new_text
