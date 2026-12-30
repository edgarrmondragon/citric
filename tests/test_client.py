# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Unit tests for the Python Client."""

from __future__ import annotations

import base64
import datetime as dt
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import pytest

from citric.client import Client, ServerVersion
from citric.exceptions import LimeSurveyApiError, LimeSurveyStatusError
from citric.session import Session

if sys.version_info >= (3, 12):
    from typing import override
else:
    from typing_extensions import override

if TYPE_CHECKING:
    from collections.abc import Generator, Iterable


DUMMY_FILE_CONTENTS = b"FILE CONTENTS"
SESSION_KEY = "my-session-key"


@dataclass
class _Response:
    status_code: int
    data: Any

    @property
    def content(self) -> bytes:  # pragma: no cover
        return json.dumps(self.data).encode()

    def json(self) -> Any:  # ruff: ignore[any-type]
        return self.data


class _Transport:
    def request(
        self,
        *args: Any,
        data: str | bytes | Iterable[bytes] | None = None,
        **kwargs: Any,
    ) -> _Response:
        payload = json.loads(data)  # type: ignore[arg-type] # ty: ignore[invalid-argument-type]
        if payload["method"] == "export_timeline":
            result: dict[str, Any] = {"2022-01-01": 4, "2022-01-02": 2}
        else:
            result = {"method": payload["method"], "params": payload["params"]}

        return _Response(200, {"id": payload["id"], "result": result, "error": None})

    def close(self) -> None: ...


@pytest.fixture(scope="session")
def client() -> Generator[Client, None, None]:
    """RemoteControl2 API client."""
    with pytest.warns(
        DeprecationWarning,
        match="Parameter 'requests_session' is deprecated; use 'transport' instead",
    ):
        client = Client("mock://lime.com", "u", "p", requests_session=_Transport())

    try:
        yield client
    finally:
        client.close()


def test_export_timeline(client: Client):
    """Test export_timeline client method."""
    assert client.export_timeline(
        1,
        "hour",
        dt.datetime(2020, 1, 1, tzinfo=dt.UTC),
    ) == {
        "2022-01-01": 4,
        "2022-01-02": 2,
    }


def test_list_response_exports():
    """The method takes no parameters other than the session key."""
    transport = _RecordingTransport()
    with Client("mock://lime.com", "u", "p", transport=transport) as client:
        client.list_response_exports()

    params = transport.params[transport.methods.index("list_response_exports")]
    assert params == [SESSION_KEY]


def test_invite_participants_unknown_status(client: Client):
    """Test invite_participants client method."""
    with pytest.raises(RuntimeError, match="Could not determine invitation status"):
        client.invite_participants(1)


class _MailTransport(_Transport):
    def __init__(self, result: dict[str, Any]) -> None:
        self.result = result

    @override
    def request(
        self,
        *args: Any,
        data: str | bytes | Iterable[bytes] | None = None,
        **kwargs: Any,
    ) -> _Response:
        payload = json.loads(data)  # type: ignore[arg-type] # ty: ignore[invalid-argument-type]
        is_mail = payload["method"].endswith("_participants")
        result = self.result if is_mail else SESSION_KEY
        return _Response(200, {"id": payload["id"], "result": result, "error": None})


@pytest.mark.parametrize(
    "method",
    ["mail_registered_participants", "remind_participants"],
)
@pytest.mark.parametrize(
    ("status", "error_code"),
    [
        ("Error: No candidate tokens", "ERR_NO_DATA"),
        ("Invalid session key", "ERR_INVALID_SESSION"),
        ("No permission", "ERR_NO_PERMISSION"),
    ],
)
def test_mail_participants_error_status(method: str, status: str, error_code: str):
    """All error statuses are raised, even without an ``Error:`` prefix."""
    transport = _MailTransport({"status": status, "error_code": error_code})
    with (
        Client("mock://lime.com", "u", "p", transport=transport) as client,
        pytest.raises(LimeSurveyStatusError, match=status) as exc_info,
    ):
        getattr(client, method)(1)

    assert exc_info.value.error_code == error_code


@pytest.mark.parametrize(
    "method",
    ["mail_registered_participants", "remind_participants"],
)
@pytest.mark.parametrize("status", ["0 left to send", "-1 left to send"])
def test_mail_participants_outcome(method: str, status: str):
    """The number of emails left to send is not an error."""
    outcome = {"status": status, "1": {"status": "OK"}}
    transport = _MailTransport(outcome)
    with Client("mock://lime.com", "u", "p", transport=transport) as client:
        assert getattr(client, method)(1) == outcome


@pytest.mark.parametrize(
    ("raw", "parsed"),
    [
        ("6.1.0", ServerVersion(6, 1)),
        ("6.5.0-dev", ServerVersion(6, 5, prerelease="dev")),
        ("7.0.0-beta1", ServerVersion(7, prerelease="beta1")),
        ("7.0.0-RC1", ServerVersion(7, prerelease="rc1")),
        ("NOMATCH", ServerVersion._default()),
    ],
)
def test_parse_server_version(raw: str, parsed: tuple):
    """Test server version parsing."""
    assert ServerVersion.parse(raw) == parsed


class _RecordingTransport(_Transport):
    def __init__(self) -> None:
        self.methods: list[str] = []
        self.params: list[list[Any]] = []

    @override
    def request(
        self,
        *args: Any,
        data: str | bytes | Iterable[bytes] | None = None,
        **kwargs: Any,
    ) -> _Response:
        payload = json.loads(data)  # type: ignore[arg-type] # ty: ignore[invalid-argument-type]
        self.methods.append(payload["method"])
        self.params.append(payload["params"])
        if payload["method"] == "get_session_key":
            return _Response(
                200,
                {"id": payload["id"], "result": SESSION_KEY, "error": None},
            )
        return super().request(*args, data=data, **kwargs)


def test_lazy_connect():
    """No request is made until the key is needed."""
    transport = _RecordingTransport()
    client = Client("mock://lime.com", "u", "p", transport=transport)
    assert transport.methods == []

    assert client.session.key == SESSION_KEY
    assert transport.methods == ["get_session_key"]

    client.close()
    assert transport.methods == ["get_session_key", "release_session_key"]
    assert client.session.closed


class _ExportTransport(_RecordingTransport):
    @override
    def request(
        self,
        *args: Any,
        data: str | bytes | Iterable[bytes] | None = None,
        **kwargs: Any,
    ) -> _Response:
        response = super().request(*args, data=data, **kwargs)
        if self.methods[-1] == "export_responses_by_token":
            response.data["result"] = base64.b64encode(DUMMY_FILE_CONTENTS).decode()
        return response


def test_export_responses_by_token_fields():
    """The fields are sent where export_responses_by_token expects them."""
    transport = _ExportTransport()
    with Client("mock://lime.com", "u", "p", transport=transport) as client:
        content = client.export_responses(1, token="T00000", fields=["token"])

    assert content == DUMMY_FILE_CONTENTS
    params = transport.params[transport.methods.index("export_responses_by_token")]
    assert params == [
        SESSION_KEY,
        1,
        "json",
        "T00000",
        None,
        "all",
        "code",
        "short",
        ["token"],
    ]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"from_response_id": 1},
        {"to_response_id": 2},
        {"additional_options": {"convertY": True}},
    ],
)
def test_export_responses_by_token_unsupported_params(
    client: Client,
    kwargs: dict[str, Any],
):
    """Parameters that export_responses_by_token doesn't take are rejected."""
    with pytest.raises(ValueError, match="not supported when exporting responses"):
        client.export_responses(1, token="T00000", **kwargs)


def test_close_without_connecting():
    """Closing a never-connected session doesn't hit the server."""
    transport = _RecordingTransport()
    Client("mock://lime.com", "u", "p", transport=transport).close()
    assert transport.methods == []


def test_lazy_connect_on_first_rpc_call():
    """The first authenticated RPC call triggers the deferred connection."""
    transport = _RecordingTransport()
    client = Client("mock://lime.com", "u", "p", transport=transport)

    client.session.call("list_surveys", None)
    assert transport.methods == ["get_session_key", "list_surveys"]
    assert transport.params[0] == ["u", "p", "Authdb"]
    assert transport.params[1] == [SESSION_KEY, None]
    client.close()


def test_lazy_connect_retries_after_failure():
    """A failed deferred connection is retried on the next use."""

    class FlakyTransport(_RecordingTransport):
        @override
        def request(
            self,
            *args: Any,
            data: str | bytes | Iterable[bytes] | None = None,
            **kwargs: Any,
        ) -> _Response:
            if not self.methods:
                self.methods.append("get_session_key")
                return _Response(500, None)
            return super().request(*args, data=data, **kwargs)

    transport = FlakyTransport()
    client = Client("mock://lime.com", "u", "p", transport=transport)

    with pytest.raises(LimeSurveyApiError):
        _ = client.session.key

    assert client.session.key is not None
    assert transport.methods == ["get_session_key", "get_session_key"]
    client.close()


def test_lazy_connect_is_thread_safe():
    """Concurrent users of a deferred session authenticate only once."""
    transport = _RecordingTransport()
    client = Client("mock://lime.com", "u", "p", transport=transport)

    with ThreadPoolExecutor(max_workers=8) as executor:
        keys = list(executor.map(lambda _: client.session.key, range(32)))

    assert keys == [SESSION_KEY] * 32
    assert transport.methods == ["get_session_key"]
    client.close()


def test_transport_is_closed_if_release_fails():
    """The transport is closed even if releasing the session key fails."""

    class FailingReleaseTransport(_Transport):
        closed = 0

        @override
        def request(
            self,
            *args: Any,
            data: str | bytes | Iterable[bytes] | None = None,
            **kwargs: Any,
        ) -> _Response:
            if json.loads(data)["method"] == "release_session_key":  # type: ignore[arg-type] # ty: ignore[invalid-argument-type]
                return _Response(500, None)
            return super().request(*args, data=data, **kwargs)

        @override
        def close(self) -> None:
            self.closed += 1

    transport = FailingReleaseTransport()
    session = Session("mock://lime.com", "u", "p", transport=transport)
    assert session.key is not None

    with pytest.raises(LimeSurveyApiError):
        session.close()

    assert transport.closed == 1
    assert session.closed


def test_close_is_idempotent():
    """Closing a session again doesn't hit the server or the transport."""

    class RecordingTransport(_Transport):
        def __init__(self) -> None:
            self.methods: list[str] = []
            self.closed = 0

        @override
        def request(
            self,
            *args: Any,
            data: str | bytes | Iterable[bytes] | None = None,
            **kwargs: Any,
        ) -> _Response:
            self.methods.append(json.loads(data)["method"])  # type: ignore[arg-type] # ty: ignore[invalid-argument-type]
            return super().request(*args, data=data, **kwargs)

        @override
        def close(self) -> None:
            self.closed += 1

    transport = RecordingTransport()
    session = Session("mock://lime.com", "u", "p", transport=transport)
    assert session.key is not None

    session.close()
    session.close()

    assert transport.methods == ["get_session_key", "release_session_key"]
    assert transport.closed == 1


def test_session_is_closed_if_transport_close_fails():
    """The session state is updated even if the transport fails to close."""

    class FailingCloseTransport(_Transport):
        @override
        def close(self) -> None:
            msg = "boom"
            raise RuntimeError(msg)

    session = Session("mock://lime.com", "u", "p", transport=FailingCloseTransport())

    with pytest.raises(RuntimeError, match="boom"):
        session.close()

    assert session.closed
    assert session.key is None


FIELDMAP = {
    "id": {"fieldname": "id", "qid": "", "aid": "", "title": ""},
    # The code of this question looks like the column of another one
    "Q34": {"qid": 34, "aid": "", "title": "Q12"},
    # The code of this question is also the code of a subquestion
    "Q35": {"qid": 35, "aid": "", "title": "SQ001"},
    "Q36_S37": {"qid": 36, "aid": "SQ001", "title": "MULTI"},
    "Q36_Cother": {"qid": 36, "aid": "other", "title": "MULTI"},
    "Q38_S39": {"qid": 38, "aid": "SQ001", "title": "ARRAY"},
    "Q40_S41_S42": {"qid": 40, "aid": "SQ001_SQ002", "title": "GRID"},
    "Q43_S44#0": {
        "qid": 43,
        "aid": "SQ001",
        "title": "DUAL",
        "scale": "Scale 1",
        "scale_id": 0,
    },
    "Q43_S44#1": {
        "qid": 43,
        "aid": "SQ001",
        "title": "DUAL",
        "scale": "Scale 2",
        "scale_id": 1,
    },
    # Ranking questions don't have an `aid` in the field of the question itself
    "Q45": {"qid": 45, "title": "RANK"},
    "Q45_S46": {"qid": 45, "aid": 1, "title": "RANK"},
}


class _ResponsesTransport(_RecordingTransport):
    @override
    def request(
        self,
        *args: Any,
        data: str | bytes | Iterable[bytes] | None = None,
        **kwargs: Any,
    ) -> _Response:
        response = super().request(*args, data=data, **kwargs)
        match self.methods[-1]:
            case "get_fieldmap":
                response.data["result"] = FIELDMAP
            case "add_response":
                response.data["result"] = "1"
            case "update_response":
                response.data["result"] = True
        return response


@pytest.mark.parametrize(
    ("method", "rpc_method", "many"),
    [
        pytest.param("add_response", "add_response", False, id="add_response"),
        pytest.param("add_responses", "add_response", True, id="add_responses"),
        pytest.param("update_response", "update_response", False, id="update_response"),
        pytest.param(
            "update_responses", "update_response", True, id="update_responses"
        ),
    ],
)
@pytest.mark.parametrize(
    ("kwargs", "requests_fieldmap", "column"),
    [
        pytest.param({}, True, "Q34", id="default"),
        pytest.param({"map_question_codes": True}, True, "Q34", id="codes"),
        pytest.param({"map_question_codes": False}, False, "Q12", id="columns"),
    ],
)
def test_map_question_codes(
    *,
    method: str,
    rpc_method: str,
    many: bool,
    kwargs: dict[str, bool],
    requests_fieldmap: bool,
    column: str,
):
    """Column names are sent as they are, without requesting the fieldmap."""
    transport = _ResponsesTransport()
    response = {"id": 1, "Q12": "A"}
    with Client("mock://lime.com", "u", "p", transport=transport) as client:
        getattr(client, method)(1, [response, response] if many else response, **kwargs)

    calls = [
        params
        for name, params in zip(transport.methods, transport.params, strict=True)
        if name == rpc_method
    ]
    assert calls == [[SESSION_KEY, 1, {"id": 1, column: "A"}]] * (2 if many else 1)
    assert transport.methods.count("get_fieldmap") == int(requests_fieldmap)


@pytest.mark.parametrize(
    ("key", "column"),
    [
        pytest.param("SQ001", "Q35", id="question"),
        pytest.param("MULTI[SQ001]", "Q36_S37", id="subquestion"),
        pytest.param("MULTI[other]", "Q36_Cother", id="other"),
        pytest.param("ARRAY[SQ001]", "Q38_S39", id="repeated_subquestion"),
        pytest.param("GRID[SQ001_SQ002]", "Q40_S41_S42", id="two_dimensions"),
        pytest.param("DUAL[SQ001][1]", "Q43_S44#0", id="first_scale"),
        pytest.param("DUAL[SQ001][2]", "Q43_S44#1", id="second_scale"),
        pytest.param("RANK[1]", "Q45_S46", id="rank"),
        pytest.param("token", "token", id="not_a_question"),
        pytest.param("Q36_S37", "Q36_S37", id="column"),
    ],
)
def test_map_subquestion_codes(key: str, column: str):
    """Question and subquestion codes are converted to column names."""
    transport = _ResponsesTransport()
    with Client("mock://lime.com", "u", "p", transport=transport) as client:
        client.add_response(1, {key: "A"})

    params = transport.params[transport.methods.index("add_response")]
    assert params == [SESSION_KEY, 1, {column: "A"}]
