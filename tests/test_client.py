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
from citric.exceptions import LimeSurveyApiError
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


def test_invite_participants_unknown_status(client: Client):
    """Test invite_participants client method."""
    with pytest.raises(RuntimeError, match="Could not determine invitation status"):
        client.invite_participants(1)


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
            case "get_site_settings":
                response.data["result"] = "7.15.0"
            case "list_questions":
                # The code of this question looks like the column of another one
                response.data["result"] = [
                    {"sid": 1, "gid": 2, "qid": 34, "title": "Q12"},
                ]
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
    ("kwargs", "requests_questions", "column"),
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
    requests_questions: bool,
    column: str,
):
    """Column names are sent as they are, without requesting the questions."""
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
    assert transport.methods.count("list_questions") == int(requests_questions)
    assert transport.methods.count("get_site_settings") == int(requests_questions)
