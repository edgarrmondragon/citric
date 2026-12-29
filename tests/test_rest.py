# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Unit tests for REST API client."""

from __future__ import annotations

import io
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any, assert_type

import pytest
import requests
import tinydb
import tinydb.storages
import tinydb.table
from tinydb.table import Document
from werkzeug.wrappers import Response

from citric.exceptions import LimeSurveyApiError
from citric.rest import (
    RESTClient,
    _encode_params,  # ruff: ignore[import-private-name]
    _MultipartBody,  # ruff: ignore[import-private-name]
)
from citric.types.rest import (
    RESTResponseFilter,
    RESTSurveyFilesPage,
    RESTSurveyResponsesPage,
)

if sys.version_info >= (3, 12):
    from typing import override
else:
    from typing_extensions import override

if TYPE_CHECKING:
    from collections.abc import Callable, Generator
    from typing import TypeAlias

    from pytest_httpserver import HTTPServer
    from werkzeug.wrappers import Request

    APIHandler: TypeAlias = Callable[[Request], Response]


@pytest.fixture(scope="module")
def username() -> str:
    """LimeSurvey user name."""
    return "user"


@pytest.fixture(scope="module")
def password() -> str:
    """LimeSurvey password."""
    return "password"


@pytest.fixture(scope="module")
def backend() -> tinydb.table.Table:
    """TinyDB backend."""
    db = tinydb.TinyDB(storage=tinydb.storages.MemoryStorage)
    surveys = db.table("surveys")
    surveys.insert_multiple(
        [
            Document(
                {
                    "sid": 12345,
                    "active": True,
                    "anonymized": False,
                    "tokenLength": 5,
                },
                doc_id=12345,
            ),
            Document(
                {
                    "sid": 67890,
                    "active": True,
                    "anonymized": False,
                    "tokenLength": 5,
                },
                doc_id=67890,
            ),
        ],
    )
    return db


@pytest.fixture
def api_handler(backend: tinydb.TinyDB) -> APIHandler:
    """API handler."""
    content_type = "application/json"

    def handler(request: Request) -> Response:
        surveys = backend.table("surveys")

        if request.method == "GET":
            # A bodiless request must not claim a JSON body: LimeSurvey's REST
            # API 500s if it does, since it tries to decode the (empty) body.
            assert "Content-Type" not in request.headers

        if request.path.endswith("/rest/v1/survey") and request.method == "GET":
            return Response(
                json.dumps({"surveys": surveys.all()}),
                content_type=content_type,
            )

        if "/rest/v1/survey-detail" in request.path and request.method == "GET":
            survey_id = int(request.path.split("/")[-1])
            return Response(
                json.dumps({"survey": surveys.get(doc_id=survey_id)}),
                content_type=content_type,
            )

        if "/rest/v1/survey-detail" in request.path and request.method == "PATCH":
            assert request.headers.get("Content-Type") == "application/json"
            surveys.update_multiple(
                [
                    (patch["props"], tinydb.where("sid") == patch["id"])
                    for patch in request.json["patch"]
                ],
            )
            return Response(
                json.dumps(
                    {
                        "operationsApplied": len(request.json["patch"]),
                        "erronousOperations": [],
                    },
                ),
                content_type=content_type,
            )

        return Response(status=400)

    return handler


@pytest.fixture
def rest_client(
    username: str,
    password: str,
    httpserver: HTTPServer,
) -> Generator[RESTClient, None, None]:
    """LimeSurvey REST API client."""
    httpserver.expect_request(
        "/rest/v1/auth",
        method="POST",
        json={"username": username, "password": password},
    ).respond_with_json({"token": "my-session-id"})
    httpserver.expect_request("/rest/v1/auth", method="DELETE").respond_with_data("")

    with RESTClient(httpserver.url_for("").rstrip("/"), username, password) as client:
        yield client


def test_encode_params():
    """Test encoding of query parameters."""
    url = "https://example.com"
    assert _encode_params(url, {}) == url
    assert _encode_params(url, {"foo": "bar"}) == f"{url}?foo=bar"
    assert _encode_params(f"{url}?foo=bar", {}) == f"{url}?foo=bar"
    assert _encode_params(f"{url}?foo=bar", {"baz": "qux"}) == f"{url}?foo=bar&baz=qux"


def test_refresh_token(rest_client: RESTClient, httpserver: HTTPServer):
    """Test refreshing the token, a bodiless request."""

    def handler(request: Request) -> Response:
        assert "Content-Type" not in request.headers
        return Response(
            json.dumps({"token": "my-refreshed-session-id"}),
            content_type="application/json",
        )

    httpserver.expect_request(
        "/rest/v1/auth",
        method="PUT",
    ).respond_with_handler(handler)

    old_session_id = rest_client.session_id
    rest_client.refresh_token()
    assert rest_client.session_id == "my-refreshed-session-id"
    assert rest_client.session_id != old_session_id


def test_close(rest_client: RESTClient, httpserver: HTTPServer):
    """Test deleting the token behaves idempotently."""
    httpserver.expect_request(
        "/rest/v1/auth",
        method="DELETE",
    ).respond_with_response(Response(status=204))

    assert rest_client.session_id is not None

    rest_client.close()
    rest_client.close()
    assert rest_client.session_id is None


def test_bad_request(
    backend: tinydb.TinyDB,
    rest_client: RESTClient,
    httpserver: HTTPServer,
    api_handler: APIHandler,
):
    """Test a bad request."""
    httpserver.expect_request(
        "/rest/v1/not-an-endpoint",
        method="GET",
    ).respond_with_handler(api_handler)

    with pytest.raises(
        LimeSurveyApiError,
        match="Request to LimeSurvey server failed with status 400",
    ):
        _ = rest_client.make_request("GET", "/rest/v1/not-an-endpoint")


def test_get_surveys(
    backend: tinydb.TinyDB,
    rest_client: RESTClient,
    httpserver: HTTPServer,
    api_handler: APIHandler,
):
    """Test getting surveys."""
    httpserver.expect_request(
        "/rest/v1/survey",
        method="GET",
    ).respond_with_handler(api_handler)

    assert rest_client.get_surveys() == backend.table("surveys").all()


def test_get_survey_details(
    backend: tinydb.TinyDB,
    rest_client: RESTClient,
    httpserver: HTTPServer,
    api_handler: APIHandler,
):
    """Test getting survey details."""
    httpserver.expect_request(
        "/rest/v1/survey-detail/12345",
        method="GET",
    ).respond_with_handler(api_handler)

    surveys = backend.table("surveys")
    assert rest_client.get_survey_details(survey_id=12345) == surveys.get(doc_id=12345)


def test_update_survey_details(
    backend: tinydb.TinyDB,
    rest_client: RESTClient,
    httpserver: HTTPServer,
    api_handler: APIHandler,
):
    """Test updating survey details."""
    httpserver.expect_request(
        "/rest/v1/survey-detail/12345",
        method="PATCH",
    ).respond_with_handler(api_handler)

    result = rest_client.update_survey_details(
        survey_id=12345,
        anonymized=True,
        tokenLength=10,
    )
    assert isinstance(result, dict)
    assert result["operationsApplied"] == 1
    assert result["erronousOperations"] == []

    surveys = backend.table("surveys")
    survey = surveys.get(doc_id=12345)
    assert isinstance(survey, Document)
    assert survey["anonymized"] is True
    assert survey["tokenLength"] == 10


def test_lazy_connect(username: str, password: str, httpserver: HTTPServer):
    """No request is made until the session is needed."""
    httpserver.expect_request(
        "/rest/v1/auth",
        method="POST",
        json={"username": username, "password": password},
    ).respond_with_json({"token": "my-session-id"})
    httpserver.expect_request("/rest/v1/auth", method="DELETE").respond_with_data("")

    client = RESTClient(
        httpserver.url_for("").rstrip("/"),
        username,
        password,
    )
    assert httpserver.log == []

    assert client.session_id == "my-session-id"
    assert [r.method for r, _ in httpserver.log] == ["POST"]

    client.close()
    assert [r.method for r, _ in httpserver.log] == ["POST", "DELETE"]


def test_lazy_connect_on_first_request(
    username: str,
    password: str,
    httpserver: HTTPServer,
):
    """The first authenticated request triggers the deferred connection."""
    httpserver.expect_request("/rest/v1/auth", method="POST").respond_with_json({
        "token": "my-session-id"
    })
    httpserver.expect_request("/rest/v1/survey", method="GET").respond_with_json({})
    httpserver.expect_request("/rest/v1/auth", method="DELETE").respond_with_data("")

    client = RESTClient(
        httpserver.url_for("").rstrip("/"),
        username,
        password,
    )
    _ = client.make_request("GET", "/rest/v1/survey")
    assert [r.method for r, _ in httpserver.log] == ["POST", "GET"]
    assert httpserver.log[1][0].headers["Authorization"] == "Bearer my-session-id"
    client.close()


def test_close_without_connecting(
    username: str,
    password: str,
    httpserver: HTTPServer,
):
    """Closing a never-connected client doesn't hit the server."""
    RESTClient(
        httpserver.url_for("").rstrip("/"),
        username,
        password,
    ).close()
    assert httpserver.log == []


def test_explicit_authenticate_discards_credentials(
    username: str,
    password: str,
    httpserver: HTTPServer,
):
    """Authenticating explicitly doesn't trigger a second, deferred connection."""
    httpserver.expect_request("/rest/v1/auth", method="POST").respond_with_json({
        "token": "my-session-id"
    })
    httpserver.expect_request("/rest/v1/auth", method="DELETE").respond_with_data("")

    client = RESTClient(
        httpserver.url_for("").rstrip("/"),
        username,
        password,
    )
    client.authenticate(username, password)
    assert client.session_id == "my-session-id"
    assert [r.method for r, _ in httpserver.log] == ["POST"]
    client.close()


def test_lazy_connect_is_thread_safe(
    username: str,
    password: str,
    httpserver: HTTPServer,
):
    """Concurrent users of a deferred client authenticate only once."""
    httpserver.expect_request("/rest/v1/auth", method="POST").respond_with_json({
        "token": "my-session-id"
    })
    httpserver.expect_request("/rest/v1/auth", method="DELETE").respond_with_data("")

    client = RESTClient(
        httpserver.url_for("").rstrip("/"),
        username,
        password,
    )
    with ThreadPoolExecutor(max_workers=8) as executor:
        ids = list(executor.map(lambda _: client.session_id, range(32)))

    assert ids == ["my-session-id"] * 32
    assert [r.method for r, _ in httpserver.log] == ["POST"]
    client.close()


def test_assigned_session_id_discards_credentials(
    username: str,
    password: str,
    httpserver: HTTPServer,
):
    """Assigning a session ID replaces the pending deferred authentication."""
    httpserver.expect_request("/rest/v1/auth", method="DELETE").respond_with_data("")

    client = RESTClient(httpserver.url_for("").rstrip("/"), username, password)
    client.session_id = "my-own-session-id"

    assert client.session_id == "my-own-session-id"
    assert [r.method for r, _ in httpserver.log] == []
    client.close()
    assert [r.method for r, _ in httpserver.log] == ["DELETE"]


def test_close_is_idempotent(username: str, password: str, httpserver: HTTPServer):
    """Closing a client again doesn't hit the server or the transport."""
    httpserver.expect_request("/rest/v1/auth", method="POST").respond_with_json({
        "token": "my-session-id"
    })
    httpserver.expect_request("/rest/v1/auth", method="DELETE").respond_with_data("")

    class Transport(requests.Session):
        closed = 0

        @override
        def close(self) -> None:
            self.closed += 1
            super().close()

    transport = Transport()
    client = RESTClient(
        httpserver.url_for("").rstrip("/"),
        username,
        password,
        transport=transport,
    )
    assert client.session_id == "my-session-id"

    client.close()
    client.close()

    assert [r.method for r, _ in httpserver.log] == ["POST", "DELETE"]
    assert transport.closed == 1


def test_import_survey(rest_client: RESTClient, httpserver: HTTPServer):
    """Test importing a survey, a multipart request."""

    def handler(request: Request) -> Response:
        assert request.content_type is not None
        assert request.content_type.startswith("multipart/form-data; boundary=")
        assert request.form["surveysgroup"] == "from_survey"
        assert request.form["translinksfields"] == "0"
        upload = request.files["file"]
        assert upload.filename == "survey.lsa"
        assert upload.read() == b"PK\x03\x04\x00binary\r\n--"
        return Response(
            json.dumps({"newsid": 12345}),
            content_type="application/json",
        )

    httpserver.expect_request(
        "/rest/v1/survey-import",
        method="POST",
    ).respond_with_handler(handler)

    result = rest_client.import_survey(
        io.BytesIO(b"PK\x03\x04\x00binary\r\n--"),
        file_type="lsa",
        group_strategy="from_survey",
        translate_links=False,
    )
    assert result == {"newsid": 12345}


def test_upload_image(rest_client: RESTClient, httpserver: HTTPServer):
    """Test uploading an image, sending the content type of its extension."""
    uploads: list[tuple[str | None, str | None, bytes]] = []
    result = {
        "success": True,
        "uploadResultMessage": "File logo.png uploaded",
        "uploaded": {
            "filePath": "/logo.png",
            "previewUrl": "http://localhost/logo.png",
        },
    }

    def handler(request: Request) -> Response:
        upload = request.files["file"]
        uploads.append((upload.filename, upload.content_type, upload.read()))
        return Response(json.dumps(result), content_type="application/json")

    httpserver.expect_request(
        "/rest/v1/file-upload-survey-image/12345",
        method="POST",
    ).respond_with_handler(handler)

    for filename in ("logo.png", "logo"):
        file = io.BytesIO(b"content")
        assert rest_client.surveys.upload_image(12345, filename, file) == result

    assert uploads == [
        ("logo.png", "image/png", b"content"),
        ("logo", "application/octet-stream", b"content"),
    ]


def test_upload_image_rejected(rest_client: RESTClient, httpserver: HTTPServer):
    """Test a rejected image raises an error, even if the request succeeds."""
    httpserver.expect_request(
        "/rest/v1/file-upload-survey-image/12345",
        method="POST",
    ).respond_with_json({"success": False, "uploadResultMessage": "Not an image"})

    with pytest.raises(LimeSurveyApiError, match="Not an image"):
        rest_client.surveys.upload_image(12345, "logo.png", io.BytesIO(b"content"))


def test_get_survey_responses(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting survey responses, only sending the given options."""
    bodies: list[dict] = []

    def handler(request: Request) -> Response:
        bodies.append(request.get_json())
        return Response(
            json.dumps({"responses": [], "_meta": {}}),
            content_type="application/json",
        )

    httpserver.expect_request(
        "/rest/v1/survey-responses/12345",
        method="POST",
    ).respond_with_handler(handler)

    assert rest_client.get_survey_responses(12345) == {"responses": [], "_meta": {}}
    rest_client.get_survey_responses(
        12345,
        filters=[{"key": ["id"], "filterMethod": "equal", "value": 1}],
        page_size=5,
        current_page=2,
        fields=["id"],
        language="es",
        unnest_files=True,
    )

    assert bodies == [
        {},
        {
            "filters": [{"key": ["id"], "filterMethod": "equal", "value": 1}],
            "page": {"pageSize": 5, "currentPage": 2},
            "fields": ["id"],
            "language": "es",
            "unnestFiles": True,
        },
    ]


def test_surveys_get_fieldnames(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting the response columns of each question."""
    fields = {"1": [{"fieldname": "Q1", "qid": 1}]}
    path = "/rest/v1/survey-questions-fieldname"
    httpserver.expect_request(f"{path}/1", method="GET").respond_with_json(fields)
    httpserver.expect_request(f"{path}/2", method="GET").respond_with_json([])

    assert rest_client.surveys.get_fieldnames(1) == fields
    assert rest_client.surveys.get_fieldnames(2) == {}


def test_surveys_get_archives(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting the archived data of a survey."""
    archive = {"timestamp": "20261229212150", "types": ["questions"]}
    httpserver.expect_request(
        "/rest/v1/survey-archives/12345",
        method="GET",
    ).respond_with_json([{**archive, "count": 1}, {**archive, "count": "2"}])

    assert rest_client.surveys.get_archives(12345) == [
        {**archive, "count": 1},
        {**archive, "count": 2},
    ]


@pytest.mark.parametrize(
    ("kwargs", "query"),
    [
        ({}, {}),
        ({"assessments": False}, {"assessments": "N"}),
        (
            {"group_id": 1, "question_id": 2, "language": "es", "assessments": True},
            {"gid": "1", "qid": "2", "lang": "es", "assessments": "Y"},
        ),
    ],
)
def test_surveys_get_logic(
    rest_client: RESTClient,
    httpserver: HTTPServer,
    kwargs: dict[str, Any],
    query: dict[str, str],
):
    """Test checking the logic of a survey."""
    httpserver.expect_request(
        "/rest/v1/survey-logic/12345",
        method="GET",
        query_string=query,
    ).respond_with_json({"surveyLogic": {"html": "<p>", "errors": 0}})

    result = rest_client.surveys.get_logic(12345, **kwargs)
    assert result == {"html": "<p>", "errors": 0}


@pytest.mark.parametrize(
    ("kwargs", "extra"),
    [({}, {}), ({"date_limit": True}, {"dateLimit": True})],
)
def test_surveys_validate_expression(
    rest_client: RESTClient,
    httpserver: HTTPServer,
    kwargs: dict[str, Any],
    extra: dict[str, Any],
):
    """Test invalid expressions are returned instead of raised."""
    result = {
        "valid": False,
        "diagnostics": [
            {"from": 0, "to": 2, "severity": "error", "message": "Undefined variable"},
        ],
    }
    httpserver.expect_request(
        "/rest/v1/expression-script-validation/12345",
        method="POST",
        json={"questionId": 1, "expression": "Q9", **extra},
    ).respond_with_json(result)

    assert rest_client.surveys.validate_expression(12345, 1, "Q9", **kwargs) == result


def test_surveys_get_template(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting the template of a survey, in its base language or another one."""
    path = "/rest/v1/survey-template/12345"
    httpserver.expect_request(path, method="GET").respond_with_json(
        {"title": "Test", "subtitle": "", "template": "<html>"},
    )
    httpserver.expect_request(
        path,
        method="POST",
        json={"language": "es"},
    ).respond_with_json({"template": "<html lang='es'>"})

    assert rest_client.surveys.get_template(12345) == {
        "title": "Test",
        "subtitle": "",
        "template": "<html>",
    }
    assert rest_client.surveys.get_template(12345, language="es") == {
        "template": "<html lang='es'>",
    }


@pytest.mark.parametrize("template", [{}, False, None, ""])
def test_surveys_get_template_error(
    rest_client: RESTClient,
    httpserver: HTTPServer,
    template: object,
):
    """Test failures to render the template are raised, even if the request succeeds."""
    httpserver.expect_request(
        "/rest/v1/survey-template/12345",
        method="GET",
    ).respond_with_json({"title": "Test", "template": template})

    with pytest.raises(LimeSurveyApiError, match="could not be retrieved"):
        rest_client.surveys.get_template(12345)


def test_responses_filter_set(rest_client: RESTClient, httpserver: HTTPServer):
    """Test listing and exporting responses with a filter set."""
    filter_set: list[RESTResponseFilter] = [
        {"source": "question", "qid": 1, "text": "foo"},
        {"source": "surveyData", "join": "or", "field": "id", "numberMin": 2},
        {"source": "participant", "attribute": "email", "value": "@example.com"},
    ]
    httpserver.expect_request(
        "/rest/v1/survey-responses/12345",
        method="POST",
        json={"filterSet": filter_set},
    ).respond_with_json({"responses": []})
    httpserver.expect_request(
        "/rest/v1/survey-responses-export/12345",
        method="POST",
        json={"type": "csv", "filterSet": filter_set},
    ).respond_with_data(b"id")

    result = rest_client.responses.list_(12345, filter_set=filter_set)
    assert result == {"responses": []}
    assert rest_client.responses.export(12345, filter_set=filter_set) == b"id"


def test_get_survey_responses_overloads(
    rest_client: RESTClient,
    httpserver: HTTPServer,
):
    """Test the return type of `get_survey_responses` for each `unnest_files` type."""
    httpserver.expect_request(
        "/rest/v1/survey-responses/12345",
        method="POST",
    ).respond_with_json({})

    assert_type(
        rest_client.get_survey_responses(12345),
        RESTSurveyResponsesPage,
    )
    assert_type(
        rest_client.get_survey_responses(12345, unnest_files=False),
        RESTSurveyResponsesPage,
    )
    assert_type(
        rest_client.get_survey_responses(12345, unnest_files=True),
        RESTSurveyFilesPage,
    )

    def get_page(
        unnest_files: bool,  # ruff: ignore[boolean-annotated-positional-parameter]
    ) -> RESTSurveyResponsesPage | RESTSurveyFilesPage:
        return rest_client.get_survey_responses(12345, unnest_files=unnest_files)

    assert_type(
        get_page(unnest_files=False),
        RESTSurveyResponsesPage | RESTSurveyFilesPage,
    )


def test_responses_list_overloads(rest_client: RESTClient, httpserver: HTTPServer):
    """Test the return type of `responses.list_` for each `unnest_files` type."""
    httpserver.expect_request(
        "/rest/v1/survey-responses/12345",
        method="POST",
    ).respond_with_json({})

    assert_type(rest_client.responses.list_(12345), RESTSurveyResponsesPage)
    assert_type(
        rest_client.responses.list_(12345, unnest_files=True),
        RESTSurveyFilesPage,
    )


def test_patch_survey_responses(rest_client: RESTClient, httpserver: HTTPServer):
    """Test patching survey responses, passing through the operation errors."""
    operations = [
        {
            "entity": "response",
            "op": "update",
            "id": 1,
            "props": {"submitdate": "2026-01-01 00:00:00"},
        },
        {"entity": "response", "op": "delete", "id": 2},
    ]
    result = {
        "operationsApplied": 1,
        "exceptionErrors": [
            {
                "error": "Response not found",
                "code": 0,
                "entity": "response",
                "id": "2",
                "op": "delete",
                "context": {"id": "12345"},
            },
        ],
    }
    httpserver.expect_request(
        "/rest/v1/survey-responses/12345",
        method="PATCH",
        json={"patch": operations},
    ).respond_with_json(result)

    assert rest_client.responses.patch(12345, operations) == result


def test_export_survey_responses(rest_client: RESTClient, httpserver: HTTPServer):
    """Test exporting survey responses, only sending the given options."""
    bodies: list[dict] = []

    def handler(request: Request) -> Response:
        bodies.append(request.get_json())
        return Response(b"id,token\n1,abc\n", content_type="text/csv")

    httpserver.expect_request(
        "/rest/v1/survey-responses-export/12345",
        method="POST",
    ).respond_with_handler(handler)

    assert rest_client.export_survey_responses(12345) == b"id,token\n1,abc\n"
    rest_client.export_survey_responses(
        12345,
        export_format="json",
        language="es",
        answer_format="short",
        csv_separator=";",
        filters=[{"key": ["id"], "filterMethod": "equal", "value": 1}],
    )

    assert bodies == [
        {"type": "csv"},
        {
            "type": "json",
            "language": "es",
            "answerFormat": "short",
            "csvSeparator": ";",
            "filters": [{"key": ["id"], "filterMethod": "equal", "value": 1}],
        },
    ]


def test_get_statistics_overview_and_glance(
    rest_client: RESTClient,
    httpserver: HTTPServer,
):
    """Test getting the statistics overview and glance."""
    httpserver.expect_request(
        "/rest/v1/statistics-overview/12345",
        method="GET",
        query_string="language=es",
    ).respond_with_json({"overview": {}})
    httpserver.expect_request(
        "/rest/v1/statistics-glance/12345",
        method="GET",
        query_string="",
    ).respond_with_json({"statistics": {}})

    assert rest_client.get_statistics_overview(12345, language="es") == {
        "overview": {},
    }
    assert rest_client.get_statistics_glance(12345) == {"statistics": {}}


def test_get_statistics(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting statistics, encoding the filters like LimeSurvey expects."""
    httpserver.expect_request(
        "/rest/v1/statistics/12345",
        method="GET",
        query_string="",
    ).respond_with_json({"statistics": [], "pagination": None})
    httpserver.expect_request(
        "/rest/v1/statistics/12345",
        method="GET",
        query_string=(
            "minId=1&maxId=10&completed=false&search%5B%5D=a&search%5B%5D=b"
            "&language=es&pageSize=5&page=0"
        ),
    ).respond_with_json({"statistics": [], "pagination": {}})

    assert rest_client.get_statistics(12345) == {"statistics": [], "pagination": None}
    assert rest_client.get_statistics(
        12345,
        min_id=1,
        max_id=10,
        completed=False,
        search=["a", "b"],
        language="es",
        page_size=5,
        current_page=0,
    ) == {"statistics": [], "pagination": {}}


def test_statistics_filter_set(rest_client: RESTClient, httpserver: HTTPServer):
    """Test the filter set is encoded in the query like PHP expects."""
    queries = []

    def handler(request: Request) -> Response:
        queries.append(request.args.to_dict(flat=False))
        return Response("{}", content_type="application/json")

    for path in ("statistics", "statistics-date-values"):
        httpserver.expect_request(
            f"/rest/v1/{path}/12345",
            method="GET",
        ).respond_with_handler(handler)

    filter_set: list[RESTResponseFilter] = [
        {"source": "question", "qid": 1, "answerCodes": ["A1", "A&2"]},
        {"source": "surveyData", "join": "or", "field": "id", "numberMin": 2},
    ]
    encoded = {
        "filterSet[0][source]": ["question"],
        "filterSet[0][qid]": ["1"],
        "filterSet[0][answerCodes][0]": ["A1"],
        "filterSet[0][answerCodes][1]": ["A&2"],
        "filterSet[1][source]": ["surveyData"],
        "filterSet[1][join]": ["or"],
        "filterSet[1][field]": ["id"],
        "filterSet[1][numberMin]": ["2"],
    }

    rest_client.statistics.get(12345, filter_set=filter_set)
    rest_client.statistics.get_date_values(12345, 6)
    rest_client.statistics.get_date_values(
        12345,
        6,
        date_from="2026-01-01",
        date_to="2026-01-31",
        decrypt=True,
        completed=True,
        search=["a", "b"],
        filter_set=filter_set,
    )

    assert queries == [
        encoded,
        {"qid": ["6"]},
        {
            "qid": ["6"],
            "from": ["2026-01-01"],
            "to": ["2026-01-31"],
            "decrypt": ["true"],
            "completed": ["true"],
            "search[]": ["a", "b"],
            **encoded,
        },
    ]


def test_get_version_info(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting the version information."""
    info = {"dbVersion": 718, "assetsVersionNumber": "1", "needsDbUpdate": False}
    httpserver.expect_request(
        "/rest/v1/version-info",
        method="GET",
    ).respond_with_json(info)

    assert rest_client.get_version_info() == info


def test_get_survey_groups(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting the survey groups."""
    httpserver.expect_request(
        "/rest/v1/survey-groups",
        method="GET",
    ).respond_with_json({"surveyGroups": []})

    assert rest_client.get_survey_groups() == {"surveyGroups": []}


def test_get_site_settings(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting the site settings."""
    settings = {"siteName": "Test", "timezone": "UTC"}
    httpserver.expect_request(
        "/rest/v1/site-settings",
        method="GET",
    ).respond_with_json(settings)

    assert rest_client.get_site_settings() == settings


def test_users_list_and_get(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting all users and a single one."""
    user = {"uid": 1, "name": "admin"}
    httpserver.expect_request(
        "/rest/v1/user",
        method="GET",
    ).respond_with_json({"users": [user]})
    # Some versions of LimeSurvey wrap the details
    for user_id, result in {1: user, 2: {"user": user}}.items():
        httpserver.expect_request(
            f"/rest/v1/user-detail/{user_id}",
            method="GET",
        ).respond_with_json(result)

    assert rest_client.users.list_() == [user]
    assert rest_client.users.get(1) == user
    assert rest_client.users.get(2) == user


@pytest.mark.parametrize(
    ("survey_id", "query"),
    [(None, {}), (123, {"surveyId": "123"})],
)
def test_users_get_permissions(
    rest_client: RESTClient,
    httpserver: HTTPServer,
    survey_id: int | None,
    query: dict[str, str],
):
    """Test getting permissions, turning empty lists into dictionaries."""
    permission = {"superadmin": {"read": True}}

    def handler(request: Request) -> Response:
        assert request.args.to_dict() == query
        result = {"permissions": {"global": permission, "survey": []}}
        return Response(json.dumps(result), content_type="application/json")

    httpserver.expect_request(
        "/rest/v1/user-permissions",
        method="GET",
    ).respond_with_handler(handler)

    assert rest_client.users.get_permissions(survey_id) == {
        "permissions": {"global": permission, "survey": {}},
    }


def test_users_settings(rest_client: RESTClient, httpserver: HTTPServer):
    """Test setting and getting user settings, quoting their names."""

    def set_setting(request: Request) -> Response:
        assert request.form.to_dict() == {"settingName": "a/b", "settingValue": "x"}
        return Response("true", content_type="application/json")

    def get_setting(request: Request) -> Response:
        assert request.environ["REQUEST_URI"].endswith("/a%2Fb")
        return Response('"x"', content_type="application/json")

    httpserver.expect_request(
        "/rest/v1/user-setting",
        method="POST",
    ).respond_with_handler(set_setting)
    httpserver.expect_request(
        "/rest/v1/user-setting/a/b",
        method="GET",
    ).respond_with_handler(get_setting)

    rest_client.users.set_setting("a/b", "x")
    assert rest_client.users.get_setting("a/b") == "x"


def test_i18n_get(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting translations, which are returned in a list."""
    result = {"translations": {"Yes": "Sí", "error": "error"}, "languages": {}}
    httpserver.expect_request(
        "/rest/v1/i18n/es",
        method="GET",
    ).respond_with_json([result])

    assert rest_client.i18n.get("es") == result


def test_i18n_get_error(rest_client: RESTClient, httpserver: HTTPServer):
    """Test errors loading translations are raised, even if the request succeeds."""
    error = {"error": "Translation file not found.", "path": "/zz.mo"}
    httpserver.expect_request(
        "/rest/v1/i18n/zz",
        method="GET",
    ).respond_with_json([{"translations": error, "languages": {}}])

    with pytest.raises(LimeSurveyApiError, match="Translation file not found"):
        rest_client.i18n.get("zz")


def test_i18n_get_languages(rest_client: RESTClient, httpserver: HTTPServer):
    """Test getting the supported languages, quoting the language code."""
    result = {"es": {"description": "Spanish"}}

    def handler(request: Request) -> Response:
        assert request.environ["REQUEST_URI"].endswith("/a%2Fb")
        return Response(json.dumps(result), content_type="application/json")

    httpserver.expect_request(
        "/rest/v1/i18n-refresh-languages/a/b",
        method="GET",
    ).respond_with_handler(handler)

    assert rest_client.i18n.get_languages("a/b") == result


def test_i18n_add_missing(rest_client: RESTClient, httpserver: HTTPServer):
    """Test reporting missing translations, raising an error if they aren't saved."""
    messages = {
        "foo": "Translation keys saved: foo. ",
        "bar": "Error: Failed to update translations.",
    }
    for key, message in messages.items():
        httpserver.expect_request(
            "/rest/v1/i18n-missing",
            method="POST",
            json={"keys": [key]},
        ).respond_with_json({"message": message})

    assert rest_client.i18n.add_missing(["foo"]) == messages["foo"]
    with pytest.raises(LimeSurveyApiError, match="Failed to update"):
        rest_client.i18n.add_missing(["bar"])


def test_make_request_json_and_multipart(rest_client: RESTClient):
    """Test a request can't have both a JSON and a multipart body."""
    with pytest.raises(ValueError, match="can't be combined"):
        rest_client.make_request(
            "POST",
            "/rest/v1/survey-import",
            json={},
            form={"foo": "bar"},
        )


def test_multipart_body_bytes_content():
    """Bytes content is included as is."""
    body = _MultipartBody({"a": "b"}, {"file": ("f.lss", b"abc")})
    data = b"".join(body)
    assert len(data) == len(body)
    assert b"\r\n\r\nabc\r\n" in data


def test_multipart_body_rejects_line_breaks_in_field_name():
    """Line breaks in field names are rejected."""
    with pytest.raises(ValueError, match="Invalid multipart"):
        _MultipartBody({"a\nb": "x"}, {})


def test_multipart_body_rejects_line_breaks_in_content_type():
    """Line breaks in content types are rejected."""
    with pytest.raises(ValueError, match="Invalid multipart"):
        _MultipartBody({}, {"file": ("a.png", b"", "image/png\r\nX-Foo: bar")})


def test_multipart_body_file_shrinks_while_streaming():
    """A file shorter than expected ends the stream early."""
    file = io.BytesIO(b"x" * 10)
    body = _MultipartBody({}, {"file": ("f.lss", file)})
    _ = file.truncate(4)
    assert b"".join(body).count(b"x") == 4
