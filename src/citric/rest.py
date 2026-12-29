# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""REST API client implementation."""

from __future__ import annotations

__lazy_modules__ = {
    "citric.exceptions",
    "citric.transport._default",
    "http",
    "json",
    "mimetypes",
    "threading",
    "uuid",
    "urllib.parse",
}

import http
import json as _json
import sys
import threading
import uuid
from functools import cached_property
from importlib import metadata
from typing import TYPE_CHECKING, Any, Type, overload  # ruff: ignore[deprecated-import]
from urllib.parse import quote, urlencode, urlsplit, urlunsplit

from citric.exceptions import LimeSurveyApiError
from citric.transport._constants import DEFAULT_TIMEOUT
from citric.transport._default import _transport_or_default

if sys.version_info >= (3, 13):
    from mimetypes import guess_file_type
else:
    from mimetypes import guess_type as guess_file_type

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping, Sequence
    from types import TracebackType
    from typing import IO, Literal, Self

    from citric.transport.protocol import HTTPResponse, HTTPTransport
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
        RESTSurveyFilesPage,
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

__all__ = [
    "RESTClient",
    "RESTI18n",
    "RESTResponses",
    "RESTStatistics",
    "RESTSurveys",
    "RESTUsers",
]


def _encode_params(url: str, params: Mapping[str, Any]) -> str:
    if not params:
        return url

    split = urlsplit(url)
    query = urlencode(params, doseq=True)
    if split.query:
        query = f"{split.query}&{query}"

    return urlunsplit(split._replace(query=query))


def _nest_params(name: str, value: Any) -> Iterator[tuple[str, Any]]:  # ruff: ignore[any-type]
    """Encode nested lists and mappings as query parameters, like PHP expects.

    Yields:
        Pairs of parameter name, like ``name[0][key]``, and value.
    """
    items: Iterable[tuple[Any, Any]]
    if isinstance(value, dict):
        items = value.items()
    elif isinstance(value, (list, tuple)):
        items = enumerate(value)
    else:
        yield name, value
        return
    for key, item in items:
        yield from _nest_params(f"{name}[{key}]", item)


def _reject_line_breaks(value: str) -> None:
    """Check that a value can be used in a multipart header.

    Raises:
        ValueError: If the value contains CR or LF.
    """
    if "\r" in value or "\n" in value:
        msg = f"Invalid multipart header value: {value!r}"
        raise ValueError(msg)


def _quote_header_value(value: str) -> str:
    """Make a name or filename safe to use in a ``Content-Disposition`` header.

    Returns:
        The value with backslashes and double quotes escaped.
    """
    _reject_line_breaks(value)
    return value.replace("\\", "\\\\").replace('"', '\\"')


class _MultipartBody:
    """A ``multipart/form-data`` body that streams its file contents.

    Iterating yields the body in chunks, and the length is known up front so that
    transports send a ``Content-Length`` header instead of chunked encoding.
    """

    _CHUNK_SIZE = 64 * 1024

    def __init__(
        self,
        form: Mapping[str, str],
        files: Mapping[
            str,
            tuple[str, bytes | IO[bytes]] | tuple[str, bytes | IO[bytes], str],
        ],
    ) -> None:
        self.boundary = uuid.uuid4().hex
        self.content_type = f"multipart/form-data; boundary={self.boundary}"

        # Each item is either literal bytes or a (file, size) pair.
        self._items: list[bytes | tuple[IO[bytes], int]] = []
        for name, value in form.items():
            quoted = _quote_header_value(name)
            self._items.append(
                (
                    f"--{self.boundary}\r\n"
                    f'Content-Disposition: form-data; name="{quoted}"'
                    f"\r\n\r\n{value}\r\n"
                ).encode()
            )
        for name, (filename, content, *rest) in files.items():
            quoted = _quote_header_value(name)
            quoted_filename = _quote_header_value(filename)
            content_type = rest[0] if rest else "application/octet-stream"
            _reject_line_breaks(content_type)
            self._items.append(
                (
                    f"--{self.boundary}\r\n"
                    f'Content-Disposition: form-data; name="{quoted}"; '
                    f'filename="{quoted_filename}"\r\n'
                    f"Content-Type: {content_type}\r\n\r\n"
                ).encode()
            )
            if isinstance(content, bytes):
                self._items.append(content)
            else:
                self._items.append((content, self._remaining(content)))
            self._items.append(b"\r\n")
        self._items.append(f"--{self.boundary}--\r\n".encode())

    @staticmethod
    def _remaining(file: IO[bytes]) -> int:
        """Get the number of bytes left to read from a seekable file.

        Returns:
            The number of remaining bytes.
        """
        start = file.tell()
        end = file.seek(0, 2)
        _ = file.seek(start)
        return end - start

    def __len__(self) -> int:
        return sum(
            len(item) if isinstance(item, bytes) else item[1] for item in self._items
        )

    def __iter__(self) -> Iterator[bytes]:
        for item in self._items:
            if isinstance(item, bytes):
                yield item
                continue

            file, size = item
            start = file.tell()
            remaining = size
            while remaining > 0:
                chunk = file.read(min(self._CHUNK_SIZE, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk
            _ = file.seek(start)


class RESTResponses:
    """Operations on survey responses.

    Use it through :attr:`citric.RESTClient.responses` instead of creating it directly.

    Args:
        client: The REST client used to make the requests.

    .. versionadded:: NEXT_VERSION
    """

    def __init__(self, client: RESTClient) -> None:
        self._client = client

    @overload
    def list_(
        self,
        survey_id: int,
        *,
        filters: Sequence[Mapping[str, Any]] | None = None,
        filter_set: Sequence[RESTResponseFilter] | None = None,
        sort: Mapping[str, Any] | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
        fields: Sequence[str] | None = None,
        language: str | None = None,
        unnest_files: Literal[False] = False,
    ) -> RESTSurveyResponsesPage: ...

    @overload
    def list_(
        self,
        survey_id: int,
        *,
        filters: Sequence[Mapping[str, Any]] | None = None,
        filter_set: Sequence[RESTResponseFilter] | None = None,
        sort: Mapping[str, Any] | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
        fields: Sequence[str] | None = None,
        language: str | None = None,
        unnest_files: Literal[True],
    ) -> RESTSurveyFilesPage: ...

    @overload
    def list_(
        self,
        survey_id: int,
        *,
        filters: Sequence[Mapping[str, Any]] | None = None,
        filter_set: Sequence[RESTResponseFilter] | None = None,
        sort: Mapping[str, Any] | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
        fields: Sequence[str] | None = None,
        language: str | None = None,
        unnest_files: bool,
    ) -> RESTSurveyResponsesPage | RESTSurveyFilesPage: ...

    def list_(
        self,
        survey_id: int,
        *,
        filters: Sequence[Mapping[str, Any]] | None = None,
        filter_set: Sequence[RESTResponseFilter] | None = None,
        sort: Mapping[str, Any] | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
        fields: Sequence[str] | None = None,
        language: str | None = None,
        unnest_files: bool = False,
    ) -> RESTSurveyResponsesPage | RESTSurveyFilesPage:
        """Get one page of the responses of a survey.

        Args:
            survey_id: Survey ID.
            filters: Filters, each a mapping with ``key`` (response column names),
                ``filterMethod`` (e.g. ``equal`` or ``contain``) and ``value``.
            filter_set: Filters by question, survey data or participant. They are
                combined from first to last, so ``a``, ``b`` and ``or c`` match
                ``(a and b) or c``. Responses must match both ``filters`` and
                ``filter_set``, if given.
            sort: Sort definition, as accepted by LimeSurvey.
            page_size: Number of responses per page. LimeSurvey defaults to 15.
            current_page: Zero-based page number.
            fields: Response columns to return. The columns LimeSurvey needs to
                describe each response, like ``id`` and ``submitdate``, are always
                included.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.
            unnest_files: Whether to list the files of a single file upload
                column in ``fields``, one entry per file.

        Returns:
            The page of responses, or of files if ``unnest_files`` is set.

        .. note::
           The columns of each response depend on the survey, so they aren't typed.

        .. warning::
           LimeSurvey ignores the items of ``filter_set`` without a value to match,
           like a ``text``, instead of rejecting them. Versions older than 7.9.0
           ignore ``filter_set`` altogether. Both can return more responses than
           expected.

        Examples:
            >>> client.responses.list_(  # xdoctest: +SKIP
            ...     12345,
            ...     filter_set=[
            ...         {"source": "question", "qid": 1, "text": "coffee"},
            ...         {
            ...             "source": "surveyData",
            ...             "field": "submitdate",
            ...             "dateFrom": "2026-01-01",
            ...         },
            ...     ],
            ... )

        .. minlimesurvey:: 7.8.0

        .. minlimesurveyparam:: 7.9.0 filter_set

        .. versionadded:: NEXT_VERSION
        """
        page: dict[str, int] = {}
        if page_size is not None:
            page["pageSize"] = page_size
        if current_page is not None:
            page["currentPage"] = current_page

        body: dict[str, Any] = {
            "filters": filters,
            "filterSet": filter_set,
            "sort": sort,
            "page": page or None,
            "fields": fields,
            "language": language,
            "unnestFiles": unnest_files or None,
        }
        response = self._client.make_request(
            "POST",
            f"/rest/v1/survey-responses/{survey_id}",
            json={key: value for key, value in body.items() if value is not None},
        )
        return response.json()

    def patch(
        self,
        survey_id: int,
        patch_operations: Sequence[Mapping[str, Any]],
    ) -> RESTSurveyResponsesPatchResult:
        """Apply patch operations to the responses of a survey.

        Args:
            survey_id: Survey ID.
            patch_operations: Patch operations, applied in order. Each one has:

                - ``entity``: ``response``, or ``response-file`` for all the files
                  uploaded in a response.
                - ``op``: ``update`` or ``delete``. Files can only be deleted.
                - ``id``: Response ID.
                - ``props``: For updates, the new values keyed by response column
                  name.

        Returns:
            The number of operations applied, and the errors of those that failed.

        .. warning::
           LimeSurvey applies each operation separately and doesn't fail the request
           if one of them does, for example because the response doesn't exist. Check
           the result for ``exceptionErrors`` and ``validationErrors``.

        .. note::
           Deleting the files of a response removes them from the server, but the
           response still lists them, with ``(deleted)`` added to their names. The
           operation fails if the response has no files left to delete.

        Examples:
            >>> client.responses.patch(  # xdoctest: +SKIP
            ...     12345,
            ...     [
            ...         {
            ...             "entity": "response",
            ...             "op": "update",
            ...             "id": 1,
            ...             "props": {"submitdate": "2026-01-01 00:00:00"},
            ...         },
            ...         {"entity": "response", "op": "delete", "id": 2},
            ...     ],
            ... )
            {'operationsApplied': 2}

        .. minlimesurvey:: 6.16.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "PATCH",
            f"/rest/v1/survey-responses/{survey_id}",
            json={"patch": patch_operations},
        )
        return response.json()

    def export(
        self,
        survey_id: int,
        *,
        export_format: Literal[
            "csv",
            "html",
            "pdf",
            "excel",
            "word",
            "json",
            "spss",
            "stata",
            "r_syntax",
            "r_data",
        ] = "csv",
        language: str | None = None,
        answer_format: Literal["long", "short"] | None = None,
        csv_separator: Literal[",", ";", "\t"] | None = None,
        filters: Sequence[Mapping[str, Any]] | None = None,
        filter_set: Sequence[RESTResponseFilter] | None = None,
    ) -> bytes:
        """Export the responses of a survey to a file.

        Args:
            survey_id: Survey ID.
            export_format: Format of the exported file.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.
            answer_format: Whether to export the full answer texts (``long``) or
                the answer codes (``short``).
            csv_separator: Field separator, for CSV exports.
            filters: Filters, in the same format as for :meth:`list_`.
                All responses are exported if not given.
            filter_set: Filters by question, survey data or participant, as for
                :meth:`list_`.

        Returns:
            The content of the exported file.

        .. minlimesurvey:: 7.0.0

        .. minlimesurveyparam:: 7.9.0 filter_set

        .. versionadded:: NEXT_VERSION
        """
        body: dict[str, Any] = {
            "type": export_format,
            "language": language,
            "answerFormat": answer_format,
            "csvSeparator": csv_separator,
            "filters": filters,
            "filterSet": filter_set,
        }
        response = self._client.make_request(
            "POST",
            f"/rest/v1/survey-responses-export/{survey_id}",
            json={key: value for key, value in body.items() if value is not None},
        )
        return response.content


class RESTStatistics:
    """Operations on survey statistics.

    Use it through :attr:`citric.RESTClient.statistics` instead of creating it directly.

    Args:
        client: The REST client used to make the requests.

    .. minlimesurvey:: 7.0.0

    .. versionadded:: NEXT_VERSION
    """

    def __init__(self, client: RESTClient) -> None:
        self._client = client

    def overview(
        self,
        survey_id: int,
        *,
        language: str | None = None,
    ) -> RESTStatisticsOverviewResponse:
        """Get the statistics overview of a survey.

        It includes the response counts, the daily activity for the last 30 days
        and the latest responses.

        Args:
            survey_id: Survey ID.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.

        Returns:
            The statistics overview.

        .. minlimesurvey:: 7.0.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "GET",
            f"/rest/v1/statistics-overview/{survey_id}",
            params={"language": language} if language is not None else None,
        )
        return response.json()

    def glance(
        self,
        survey_id: int,
        *,
        language: str | None = None,
    ) -> RESTStatisticsGlance:
        """Get the statistics of a survey at a glance.

        Args:
            survey_id: Survey ID.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.

        Returns:
            The response counts and completion figures.

        .. minlimesurvey:: 7.0.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "GET",
            f"/rest/v1/statistics-glance/{survey_id}",
            params={"language": language} if language is not None else None,
        )
        return response.json()

    def get(
        self,
        survey_id: int,
        *,
        min_id: int | None = None,
        max_id: int | None = None,
        completed: bool | None = None,
        search: Sequence[str] | None = None,
        filter_set: Sequence[RESTResponseFilter] | None = None,
        language: str | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
    ) -> RESTStatisticsPage:
        """Get one page of the statistics of a survey, per question.

        Args:
            survey_id: Survey ID.
            min_id: Only include responses with an ID of at least this.
            max_id: Only include responses with an ID of at most this.
            completed: Only include complete (``True``) or incomplete (``False``)
                responses.
            search: Search terms, to only include responses containing them.
            filter_set: Filters by question, survey data or participant, as for
                :meth:`RESTResponses.list_ <citric.rest.RESTResponses.list_>`.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.
            page_size: Number of questions per page.
            current_page: Zero-based page number.

        Returns:
            The page of statistics.

        .. warning::
           Versions of LimeSurvey that don't support a parameter ignore it, so the
           statistics can include more responses than expected.

        .. minlimesurvey:: 7.0.0

        .. minlimesurveyparam:: 7.0.13 search

        .. minlimesurveyparam:: 7.0.13 page_size

        .. minlimesurveyparam:: 7.0.13 current_page

        .. minlimesurveyparam:: 7.9.0 filter_set

        .. versionadded:: NEXT_VERSION
        """
        return self._get(
            f"/rest/v1/statistics/{survey_id}",
            {
                "minId": min_id,
                "maxId": max_id,
                "completed": completed,
                "search[]": search,
                "language": language,
                "pageSize": page_size,
                "page": current_page,
            },
            filter_set,
        )

    def get_date_values(  # ruff: ignore[too-many-parameters]
        self,
        survey_id: int,
        question_id: int,
        *,
        date_from: str | None = None,
        date_to: str | None = None,
        decrypt: bool = False,
        min_id: int | None = None,
        max_id: int | None = None,
        completed: bool | None = None,
        search: Sequence[str] | None = None,
        filter_set: Sequence[RESTResponseFilter] | None = None,
        language: str | None = None,
    ) -> RESTStatisticsDateValues:
        """Get the number of answers to a date question, per day and time.

        Args:
            survey_id: Survey ID.
            question_id: ID of a date question.
            date_from: First date to include, as ``YYYY-MM-DD``.
            date_to: Last date to include, as ``YYYY-MM-DD``.
            decrypt: Whether to decrypt the answers. Required for encrypted
                questions, and rejected for the rest.
            min_id: Only include responses with an ID of at least this.
            max_id: Only include responses with an ID of at most this.
            completed: Only include complete (``True``) or incomplete (``False``)
                responses.
            search: Search terms, to only include responses containing them.
            filter_set: Filters by question, survey data or participant, as for
                :meth:`RESTResponses.list_ <citric.rest.RESTResponses.list_>`.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.

        Returns:
            The number of answers per day and time.

        .. minlimesurvey:: 7.12.0

        .. versionadded:: NEXT_VERSION
        """
        return self._get(
            f"/rest/v1/statistics-date-values/{survey_id}",
            {
                "qid": question_id,
                "from": date_from,
                "to": date_to,
                "decrypt": decrypt or None,
                "minId": min_id,
                "maxId": max_id,
                "completed": completed,
                "search[]": search,
                "language": language,
            },
            filter_set,
        )

    def _get(
        self,
        path: str,
        params: Mapping[str, Any],
        filter_set: Sequence[RESTResponseFilter] | None,
    ) -> Any:  # ruff: ignore[any-type]
        query = {
            key: str(value).lower() if isinstance(value, bool) else value
            for key, value in params.items()
            if value is not None
        }
        query.update(_nest_params("filterSet", list(filter_set or ())))
        return self._client.make_request("GET", path, params=query).json()


class RESTSurveys:
    """Operations on surveys.

    Use it through :attr:`citric.RESTClient.surveys` instead of creating it directly.

    Args:
        client: The REST client used to make the requests.

    .. versionadded:: NEXT_VERSION
    """

    def __init__(self, client: RESTClient) -> None:
        self._client = client

    def list_(self) -> list[dict[str, Any]]:
        """Get all surveys.

        Returns:
            List of surveys.

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request("GET", "/rest/v1/survey")
        return response.json()["surveys"]

    def get(self, survey_id: int) -> RESTSurveyDetail:
        """Get survey details.

        Args:
            survey_id: Survey ID.

        Returns:
            Survey details.

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "GET", f"/rest/v1/survey-detail/{survey_id}"
        )
        return response.json()["survey"]

    def patch(
        self,
        survey_id: int,
        patch_operations: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:
        """Apply RFC 6902-based patch operations to a survey.

        This method provides low-level access to the survey patch endpoint,
        allowing updates to any survey entity (questions, answers, groups, etc.).

        Args:
            survey_id: Survey ID.
            patch_operations: List of patch operations. Each operation should have:
                - entity: Entity type (e.g., "question", "questionAnswer", etc.)
                - op: Operation type (e.g., "update", "create", "delete")
                - id: Entity identifier (format varies by entity type)
                - props: Properties to update

        Returns:
            Patch operation result with operationsApplied.

        Examples:
            >>> # Update multiple question answers at once
            >>> client.surveys.patch(  # xdoctest: +SKIP
            ...     12345,
            ...     [
            ...         {
            ...             "entity": "questionAnswer",
            ...             "op": "update",
            ...             "id": {"aid": 15},
            ...             "props": {"sortOrder": 1000},
            ...         },
            ...         {
            ...             "entity": "questionAnswer",
            ...             "op": "update",
            ...             "id": {"aid": 16},
            ...             "props": {"sortOrder": 2000},
            ...         },
            ...     ],
            ... )
            {'operationsApplied': 2}

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "PATCH",
            f"/rest/v1/survey-detail/{survey_id}",
            json={"patch": patch_operations},
        )
        return response.json()

    def update(
        self,
        survey_id: int,
        **data: Any,
    ) -> dict[str, Any]:
        """Update survey details.

        Args:
            survey_id: Survey ID.
            data: Survey details.

        Returns:
            Patch operation result with operationsApplied.

        .. versionadded:: NEXT_VERSION
        """
        return self.patch(
            survey_id,
            [
                {
                    "entity": "survey",
                    "op": "update",
                    "id": survey_id,
                    "props": data,
                },
            ],
        )

    def import_(
        self,
        file: IO[bytes],
        *,
        file_type: Literal["lss", "lsa", "txt", "tsv"] = "lss",
        group_strategy: Literal["default", "from_survey"] = "default",
        translate_links: bool = True,
    ) -> RESTSurveyImportResult:
        """Import a complete survey from a file.

        Args:
            file: Binary file object.
            file_type: Type of file. One of LSS, LSA, TXT and TSV.
            group_strategy: Whether to put the survey in the default survey group
                or the one defined in the file.
            translate_links: Whether to convert links to the old survey.

        Returns:
            The import result.

        .. note::
           The result is typed for LSS files. Other file types may return
           additional keys.

        .. minlimesurvey:: 7.8.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "POST",
            "/rest/v1/survey-import",
            form={
                "surveysgroup": group_strategy,
                "translinksfields": "1" if translate_links else "0",
            },
            files={"file": (f"survey.{file_type}", file)},
        )
        return response.json()

    def get_template(
        self,
        survey_id: int,
        *,
        language: str | None = None,
    ) -> RESTSurveyTemplate:
        """Get the page of a survey, rendered with its theme.

        Args:
            survey_id: Survey ID.
            language: Language to render the survey in. Defaults to the survey's
                base language.

        Returns:
            The HTML of the page, and the title and description of the survey.

        Raises:
            citric.exceptions.LimeSurveyApiError: If LimeSurvey can't render the
                page.

        .. note::
           LimeSurvey renders the page by requesting it from its own public URL, so it
           must be able to reach it. LimeSurvey 7.10.0 and later also require either
           the ``publicurl`` setting, or a list of allowed hosts and the default port.

        .. minlimesurvey:: 6.6.0

        .. versionadded:: NEXT_VERSION
        """
        path = f"/rest/v1/survey-template/{survey_id}"
        response = (
            self._client.make_request("GET", path)
            if language is None
            else self._client.make_request("POST", path, json={"language": language})
        )
        result = response.json()
        # Older versions don't fail the request, and return an empty template
        template = result.get("template")
        if not template or not isinstance(template, str):
            msg = "Survey template could not be retrieved"
            raise LimeSurveyApiError(msg)
        return result

    def get_fieldnames(self, survey_id: int) -> dict[str, list[RESTQuestionField]]:
        """Get the response columns of each question.

        The names can be used in the ``fields`` and ``filters`` of
        :meth:`~citric.rest.RESTResponses.list_`, and to update responses with
        :meth:`~citric.rest.RESTResponses.patch`.

        Args:
            survey_id: Survey ID.

        Returns:
            Mapping of question IDs, as strings, to their response columns. It doesn't
            include the columns for comments and file counts.

        .. minlimesurvey:: 7.0.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "GET",
            f"/rest/v1/survey-questions-fieldname/{survey_id}",
        )
        # PHP encodes an empty mapping as a list
        return response.json() or {}

    def get_archives(self, survey_id: int) -> list[RESTSurveyArchive]:
        """Get the data that was archived each time a survey was deactivated.

        Args:
            survey_id: Survey ID.

        Returns:
            List of archives, oldest first. From LimeSurvey 6.16.0, if the survey is
            active, the last item stands for its current data and has the timestamp
            ``0``.

        .. minlimesurvey:: 6.15.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "GET",
            f"/rest/v1/survey-archives/{survey_id}",
        )
        archives = response.json()
        for archive in archives:
            # LimeSurvey 6.15 returns the count as a string
            archive["count"] = int(archive["count"])
        return archives

    def get_logic(
        self,
        survey_id: int,
        *,
        group_id: int | None = None,
        question_id: int | None = None,
        language: str | None = None,
        assessments: bool | None = None,
    ) -> RESTSurveyLogic:
        """Check the ExpressionScript logic of a survey.

        Args:
            survey_id: Survey ID.
            group_id: Only check this question group.
            question_id: Only check this question.
            language: Language of the survey texts in the report. Defaults to the
                survey's base language.
            assessments: Whether to include the assessment values. Defaults to the
                survey's setting.

        Returns:
            The report, and the number of errors found.

        .. minlimesurvey:: 7.0.1

        .. versionadded:: NEXT_VERSION
        """
        params: dict[str, Any] = {
            "gid": group_id,
            "qid": question_id,
            "lang": language,
            "assessments": None if assessments is None else "NY"[assessments],
        }
        response = self._client.make_request(
            "GET",
            f"/rest/v1/survey-logic/{survey_id}",
            params={k: v for k, v in params.items() if v is not None},
        )
        return response.json()["surveyLogic"]

    def validate_expression(
        self,
        survey_id: int,
        question_id: int,
        expression: str,
        *,
        date_limit: bool = False,
    ) -> RESTExpressionValidation:
        """Check an ExpressionScript expression, without saving it.

        To check the expressions already saved in the survey, use
        :meth:`~citric.rest.RESTSurveys.get_logic`.

        Args:
            survey_id: Survey ID.
            question_id: ID of the question that uses the expression.
            expression: The expression, with or without the outer curly braces.
            date_limit: Whether the expression is the minimum or maximum date of a
                question. If so, a year or a ``YYYY-MM-DD`` date is also valid, and
                outer curly braces are not.

        Returns:
            Whether the expression is valid, and the errors and warnings found.

        .. minlimesurvey:: 7.4.0

        .. minlimesurveyparam:: 7.14.0 date_limit

        .. versionadded:: NEXT_VERSION
        """
        data: dict[str, Any] = {"questionId": question_id, "expression": expression}
        if date_limit:
            data["dateLimit"] = True
        response = self._client.make_request(
            "POST",
            f"/rest/v1/expression-script-validation/{survey_id}",
            json=data,
        )
        return response.json()

    def upload_image(
        self,
        survey_id: int,
        filename: str,
        file: IO[bytes],
    ) -> RESTSurveyImageUploadResult:
        """Upload an image to a survey, to use it in its texts or theme options.

        Args:
            survey_id: Survey ID.
            filename: Name for the image, with an extension that matches its format.
                By default, LimeSurvey accepts GIF, ICO, JPEG and PNG images.
            file: Binary file object.

        Returns:
            The upload result, with the location of the image. LimeSurvey adds a
            number to the name if the survey already has a different image with it.

        Raises:
            citric.exceptions.LimeSurveyApiError: If LimeSurvey rejects the image.

        Examples:
            >>> with open("logo.png", "rb") as file:  # xdoctest: +SKIP
            ...     result = client.surveys.upload_image(12345, "logo.png", file)
            >>> result["uploaded"]["filePath"]  # xdoctest: +SKIP
            '/upload/surveys/12345/images/logo.png'

        .. minlimesurvey:: 6.10.4

        .. versionadded:: NEXT_VERSION
        """
        # LimeSurvey also validates the content type sent by the client
        content_type, _ = guess_file_type(filename)
        response = self._client.make_request(
            "POST",
            f"/rest/v1/file-upload-survey-image/{survey_id}",
            files={
                "file": (filename, file, content_type or "application/octet-stream"),
            },
        )
        result = response.json()
        # Rejected images don't fail the request
        if not result["success"]:
            raise LimeSurveyApiError(result["uploadResultMessage"])
        return result


class RESTI18n:
    """Operations on the translations of LimeSurvey's interface.

    Use it through :attr:`citric.RESTClient.i18n` instead of creating it directly.

    Args:
        client: The REST client used to make the requests.

    .. minlimesurvey:: 6.15.0

    .. versionadded:: NEXT_VERSION
    """

    def __init__(self, client: RESTClient) -> None:
        self._client = client

    def get(self, language: str) -> RESTTranslations:
        """Get the translations of LimeSurvey's interface to a language.

        Args:
            language: Language code, like ``es`` or ``pt-BR``.

        Returns:
            The translations, and the languages supported by LimeSurvey.

        Raises:
            citric.exceptions.LimeSurveyApiError: If LimeSurvey can't load the
                translations, for example because it doesn't support the language.

        .. minlimesurvey:: 6.15.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "GET",
            f"/rest/v1/i18n/{quote(language, safe='')}",
        )
        [result] = response.json()
        # Errors don't fail the request, and are returned in place of the translations
        translations = result["translations"]
        if "error" in translations and translations.keys() & {"path", "exception"}:
            raise LimeSurveyApiError(translations["error"])
        return result

    def get_languages(self, language: str) -> dict[str, RESTLanguage]:
        """Get the languages supported by LimeSurvey.

        Args:
            language: Code of the language to get the names of the languages in.

        Returns:
            The supported languages, keyed by language code.

        .. note::
           Some versions of LimeSurvey, like 7.16.0, ignore ``language`` and return
           the names in English. Look them up in the translations returned by
           :meth:`get` instead.

        .. minlimesurvey:: 6.15.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "GET",
            f"/rest/v1/i18n-refresh-languages/{quote(language, safe='')}",
        )
        return response.json()

    def add_missing(self, keys: Sequence[str]) -> str:
        """Report texts that are missing from LimeSurvey's translations.

        This is meant for the development of LimeSurvey. It doesn't translate the
        texts, only adds the ones without a German translation to
        ``application/helpers/editorTranslations.php``, in the server.

        Args:
            keys: Texts to translate, in English.

        Returns:
            A message listing the texts that were added, and the existing ones.

        Raises:
            citric.exceptions.LimeSurveyApiError: If LimeSurvey can't write the file.

        .. minlimesurvey:: 6.15.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "POST",
            "/rest/v1/i18n-missing",
            json={"keys": keys},
        )
        message = response.json()["message"]
        # Errors don't fail the request
        if message.startswith("Error:"):
            raise LimeSurveyApiError(message)
        return message


class RESTUsers:
    """Operations on users.

    Use it through :attr:`citric.RESTClient.users` instead of creating it directly.

    Args:
        client: The REST client used to make the requests.

    .. minlimesurvey:: 6.6.0

    .. versionadded:: NEXT_VERSION
    """

    def __init__(self, client: RESTClient) -> None:
        self._client = client

    def list_(self) -> list[RESTUser]:
        """Get all users.

        Returns:
            List of users.

        .. minlimesurvey:: 6.6.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request("GET", "/rest/v1/user")
        return response.json()["users"]

    def get(self, user_id: int) -> RESTUserDetail:
        """Get the details of a user.

        Args:
            user_id: User ID.

        Returns:
            User details.

        .. minlimesurvey:: 6.10.4

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request("GET", f"/rest/v1/user-detail/{user_id}")
        result = response.json()
        # Some 6.x versions, like 6.10.4 and 6.15.2, wrap the result
        return result.get("user", result)

    def get_permissions(self, survey_id: int | None = None) -> RESTUserPermissions:
        """Get the permissions of the authenticated user.

        Args:
            survey_id: Also get what the user can do in this survey.

        Returns:
            The global permissions, the ones granted on each survey and, with a survey
            ID, the effective ones on that survey.

        .. minlimesurvey:: 6.17.0

        .. minlimesurveyparam:: 7.5.0 survey_id

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "GET",
            "/rest/v1/user-permissions",
            params=None if survey_id is None else {"surveyId": survey_id},
        )
        result = response.json()
        # PHP encodes empty mappings as lists
        permissions = result["permissions"]
        for key in ("global", "survey"):
            permissions[key] = permissions[key] or {}
        return result

    def get_setting(self, name: str) -> str:
        """Get a setting of the authenticated user.

        Args:
            name: Setting name.

        Returns:
            Setting value. An error is raised if the setting doesn't exist.

        .. minlimesurvey:: 6.16.0

        .. versionadded:: NEXT_VERSION
        """
        response = self._client.make_request(
            "GET",
            f"/rest/v1/user-setting/{quote(name, safe='')}",
        )
        return response.json()

    def set_setting(self, name: str, value: str) -> None:
        """Set a setting of the authenticated user, creating it if it doesn't exist.

        Args:
            name: Setting name.
            value: Setting value.

        .. minlimesurvey:: 6.16.0

        .. versionadded:: NEXT_VERSION
        """
        self._client.make_request(
            "POST",
            "/rest/v1/user-setting",
            form={"settingName": name, "settingValue": value},
        )


class RESTClient:  # ruff: ignore[too-many-public-methods]
    """LimeSurvey REST API client.

    Retrieves a session ID, used for authentication, the first time it is needed.
    Creating a client doesn't contact the server.

    .. warning::
       The REST API is still in early development, so the client is subject to changes.

    Args:
        url: LimeSurvey server URL. For example, ``http://www.yourdomain.com``.
        username: LimeSurvey user name.
        password: LimeSurvey password.
        transport: An :doc:`HTTP transport </guide/transports>` implementation.
        requests_session: Deprecated alias of ``transport``.
        timeout: Seconds to wait to connect to the server, and then to receive each
            chunk of the response. Use ``None`` to defer to the transport's own
            default. Defaults to 300 seconds.

    .. versionadded:: 0.10.0.post1

    .. version-changed:: 3.0.0
        Authentication is deferred until the session ID is first needed, instead of
        happening on creation. Credentials are kept in memory until then, or until
        the client is closed. Deferred authentication is thread-safe: concurrent
        users of a new client authenticate only once.

    .. versionchanged:: 3.0.0
        The ``requests_session`` parameter was deprecated in favor of its alias
        ``transport``. It also now accepts any object implementing
        :class:`~citric.transport.protocol.HTTPTransport`, not just
        :py:class:`requests.Session <requests.Session>`.

    .. deprecated:: 3.0.0
        The ``requests_session`` parameter, use ``transport`` instead.

    .. version-added:: 3.0.0
        The ``timeout`` parameter.
    """

    USER_AGENT = f"citric/{metadata.version('citric')}"
    AUTH_ENDPOINT = "/rest/v1/auth"

    def __init__(
        self,
        url: str,
        username: str,
        password: str,
        *,
        transport: HTTPTransport | None = None,
        requests_session: HTTPTransport | None = None,
        timeout: float | None = DEFAULT_TIMEOUT,
    ) -> None:
        self.url: str = url
        self._timeout = timeout
        self._transport = _transport_or_default(transport, requests_session)
        self.__lock = threading.RLock()
        self.__closed: bool = False
        self.__session_id: str | None = None
        self._headers = {
            "Accept": "application/json",
            "User-Agent": self.USER_AGENT,
        }
        self.__credentials: tuple[str, str] | None = (username, password)

    @cached_property
    def i18n(self) -> RESTI18n:
        """Operations on the translations of LimeSurvey's interface.

        .. minlimesurvey:: 6.15.0

        .. versionadded:: NEXT_VERSION
        """
        return RESTI18n(self)

    @cached_property
    def surveys(self) -> RESTSurveys:
        """Operations on surveys.

        .. versionadded:: NEXT_VERSION
        """
        return RESTSurveys(self)

    @cached_property
    def users(self) -> RESTUsers:
        """Operations on users.

        .. minlimesurvey:: 6.6.0

        .. versionadded:: NEXT_VERSION
        """
        return RESTUsers(self)

    @cached_property
    def responses(self) -> RESTResponses:
        """Operations on survey responses.

        .. versionadded:: NEXT_VERSION
        """
        return RESTResponses(self)

    @cached_property
    def statistics(self) -> RESTStatistics:
        """Operations on survey statistics.

        .. minlimesurvey:: 7.0.0

        .. versionadded:: NEXT_VERSION
        """
        return RESTStatistics(self)

    @property
    def _auth_headers(self) -> dict[str, str]:
        assert self.session_id is not None  # ruff: ignore[assert]
        return {
            **self._headers,
            "Authorization": f"Bearer {self.session_id}",
        }

    @property
    def session_id(self) -> str | None:
        """Session ID.

        The first access authenticates with the server.
        """
        with self.__lock:
            if self.__credentials is not None:
                self.authenticate(*self.__credentials)
            return self.__session_id

    @session_id.setter
    def session_id(self, value: str | None) -> None:
        """Set the session ID, replacing any pending deferred authentication."""
        with self.__lock:
            self.__credentials = None
            self.__session_id = value

    @staticmethod
    def _raise_for_status(r: HTTPResponse) -> None:
        if r.status_code >= http.HTTPStatus.BAD_REQUEST:
            msg = f"Request to LimeSurvey server failed with status {r.status_code}) ({r.content.decode(errors='replace')})"  # ruff: ignore[line-too-long]
            raise LimeSurveyApiError(msg)

    def authenticate(self, username: str, password: str) -> None:
        """Authenticate with the REST API.

        Args:
            username: LimeSurvey user name.
            password: LimeSurvey password.
        """
        with self.__lock:
            response = self.make_request(
                "POST",
                path=self.AUTH_ENDPOINT,
                json={"username": username, "password": password},
            )
            self.session_id = response.json()["token"]

    def refresh_token(self) -> None:
        """Refresh the session token."""
        with self.__lock:
            response = self.make_request("PUT", path=self.AUTH_ENDPOINT)
            self.session_id = response.json()["token"]

    def close(self) -> None:
        """Delete the session, if one was created.

        Closing a client more than once has no effect.
        """
        # Wait for an in-flight deferred connection so its session gets deleted
        with self.__lock:
            if self.__closed:
                return

            self.__credentials = None

            try:
                if self.__session_id is not None:
                    _ = self.make_request("DELETE", self.AUTH_ENDPOINT)
            finally:
                self._transport.close()
                self.session_id = None
                self.__closed = True

    def make_request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any | None = None,  # ruff: ignore[any-type]
        form: Mapping[str, str] | None = None,
        files: Mapping[
            str,
            tuple[str, bytes | IO[bytes]] | tuple[str, bytes | IO[bytes], str],
        ]
        | None = None,
    ) -> HTTPResponse:
        """Make a request to the REST API.

        Args:
            method: HTTP method.
            path: URL path.
            params: Query parameters.
            json: JSON data.
            form: Text fields for a ``multipart/form-data`` body.
            files: Mapping of field name to ``(filename, content)`` or
                ``(filename, content, content_type)`` for a ``multipart/form-data``
                body. The content is either bytes or a seekable binary file, which is
                streamed. The content type defaults to ``application/octet-stream``.

        Returns:
            Response.

        Raises:
            ValueError: If ``json`` is combined with ``form`` or ``files``, or if a
                field name, filename or content type contains a line break.

        .. versionchanged:: 3.0.0
           Added the ``form`` and ``files`` parameters.

        .. versionchanged:: NEXT_VERSION
           The items of ``files`` can include a content type.
        """
        if json is not None and (form or files):
            msg = "'json' can't be combined with 'form' or 'files'"
            raise ValueError(msg)

        headers = (
            self._headers
            if path == self.AUTH_ENDPOINT and method == "POST"
            else self._auth_headers
        )
        body: str | _MultipartBody | None = None
        if json is not None:
            headers = {**headers, "Content-Type": "application/json"}
            body = _json.dumps(json)
        elif form or files:
            body = _MultipartBody(form or {}, files or {})
            headers = {
                **headers,
                "Content-Type": body.content_type,
                "Content-Length": str(len(body)),
            }

        url = f"{self.url}{path}"
        url = _encode_params(url, params) if params else url

        response = self._transport.request(
            method=method,
            url=url,
            data=body,
            headers=headers,
            timeout=self._timeout,
        )
        self._raise_for_status(response)
        return response

    def __enter__(self: Self) -> Self:
        """Context manager for REST session.

        Returns:
            LimeSurvey REST client.
        """
        return self

    def __exit__(
        self,
        exc_type: Type[BaseException] | None,  # ruff: ignore[non-pep585-annotation]
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Safely exit a REST session.

        Args:
            exc_type: Exception class.
            exc_value: Exception instance.
            traceback: Error traceback.
        """
        self.close()

    def get_surveys(self) -> list[dict[str, Any]]:
        """Get all surveys.

        Same as :meth:`~citric.rest.RESTSurveys.list_`, available as
        ``client.surveys.list_``.

        Returns:
            List of surveys.
        """
        return self.surveys.list_()

    def get_survey_details(self, survey_id: int) -> RESTSurveyDetail:
        """Get survey details.

        Same as :meth:`~citric.rest.RESTSurveys.get`, available as
        ``client.surveys.get``.

        Args:
            survey_id: Survey ID.

        Returns:
            Survey details.
        """
        return self.surveys.get(survey_id)

    def patch_survey(
        self,
        survey_id: int,
        patch_operations: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Apply RFC 6902-based patch operations to a survey.

        Same as :meth:`~citric.rest.RESTSurveys.patch`, available as
        ``client.surveys.patch``.

        This method provides low-level access to the survey patch endpoint,
        allowing updates to any survey entity (questions, answers, groups, etc.).

        Args:
            survey_id: Survey ID.
            patch_operations: List of patch operations. Each operation should have:
                - entity: Entity type (e.g., "question", "questionAnswer", etc.)
                - op: Operation type (e.g., "update", "create", "delete")
                - id: Entity identifier (format varies by entity type)
                - props: Properties to update

        Returns:
            Patch operation result with operationsApplied.

        Examples:
            >>> # Update multiple question answers at once
            >>> client.patch_survey(  # xdoctest: +SKIP
            ...     12345,
            ...     [
            ...         {
            ...             "entity": "questionAnswer",
            ...             "op": "update",
            ...             "id": {"aid": 15},
            ...             "props": {"sortOrder": 1000},
            ...         },
            ...         {
            ...             "entity": "questionAnswer",
            ...             "op": "update",
            ...             "id": {"aid": 16},
            ...             "props": {"sortOrder": 2000},
            ...         },
            ...     ],
            ... )
            {'operationsApplied': 2}

        .. versionadded:: 2.0.0
        """
        return self.surveys.patch(survey_id, patch_operations)

    def update_survey_details(
        self,
        survey_id: int,
        **data: Any,
    ) -> dict[str, Any] | bool:
        """Update survey details.

        Same as :meth:`~citric.rest.RESTSurveys.update`, available as
        ``client.surveys.update``.

        Args:
            survey_id: Survey ID.
            data: Survey details.

        Returns:
            Updated survey details.
        """
        return self.surveys.update(survey_id, **data)

    def import_survey(
        self,
        file: IO[bytes],
        *,
        file_type: Literal["lss", "lsa", "txt", "tsv"] = "lss",
        group_strategy: Literal["default", "from_survey"] = "default",
        translate_links: bool = True,
    ) -> RESTSurveyImportResult:
        """Import a complete survey from a file.

        Same as :meth:`~citric.rest.RESTSurveys.import_`, available as
        ``client.surveys.import_``.

        Args:
            file: Binary file object.
            file_type: Type of file. One of LSS, LSA, TXT and TSV.
            group_strategy: Whether to put the survey in the default survey group
                or the one defined in the file.
            translate_links: Whether to convert links to the old survey.

        Returns:
            The import result.

        .. note::
           The result is typed for LSS files. Other file types may return
           additional keys.

        .. minlimesurvey:: 7.8.0

        .. versionadded:: 3.0.0
        """
        return self.surveys.import_(
            file,
            file_type=file_type,
            group_strategy=group_strategy,
            translate_links=translate_links,
        )

    @overload
    def get_survey_responses(
        self,
        survey_id: int,
        *,
        filters: Sequence[Mapping[str, Any]] | None = None,
        sort: Mapping[str, Any] | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
        fields: Sequence[str] | None = None,
        language: str | None = None,
        unnest_files: Literal[False] = False,
    ) -> RESTSurveyResponsesPage: ...

    @overload
    def get_survey_responses(
        self,
        survey_id: int,
        *,
        filters: Sequence[Mapping[str, Any]] | None = None,
        sort: Mapping[str, Any] | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
        fields: Sequence[str] | None = None,
        language: str | None = None,
        unnest_files: Literal[True],
    ) -> RESTSurveyFilesPage: ...

    @overload
    def get_survey_responses(
        self,
        survey_id: int,
        *,
        filters: Sequence[Mapping[str, Any]] | None = None,
        sort: Mapping[str, Any] | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
        fields: Sequence[str] | None = None,
        language: str | None = None,
        unnest_files: bool,
    ) -> RESTSurveyResponsesPage | RESTSurveyFilesPage: ...

    def get_survey_responses(
        self,
        survey_id: int,
        *,
        filters: Sequence[Mapping[str, Any]] | None = None,
        sort: Mapping[str, Any] | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
        fields: Sequence[str] | None = None,
        language: str | None = None,
        unnest_files: bool = False,
    ) -> RESTSurveyResponsesPage | RESTSurveyFilesPage:
        """Get one page of the responses of a survey.

        Same as :meth:`~citric.rest.RESTResponses.list_`, available as
        ``client.responses.list_``.

        Args:
            survey_id: Survey ID.
            filters: Filters, each a mapping with ``key`` (response column names),
                ``filterMethod`` (e.g. ``equal`` or ``contain``) and ``value``.
            sort: Sort definition, as accepted by LimeSurvey.
            page_size: Number of responses per page. LimeSurvey defaults to 15.
            current_page: Zero-based page number.
            fields: Response columns to return. The columns LimeSurvey needs to
                describe each response, like ``id`` and ``submitdate``, are always
                included.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.
            unnest_files: Whether to list the files of a single file upload
                column in ``fields``, one entry per file.

        Returns:
            The page of responses, or of files if ``unnest_files`` is set.

        .. note::
           The columns of each response depend on the survey, so they aren't typed.

        .. minlimesurvey:: 7.8.0

        .. versionadded:: 3.0.0
        """
        return self.responses.list_(
            survey_id,
            filters=filters,
            sort=sort,
            page_size=page_size,
            current_page=current_page,
            fields=fields,
            language=language,
            unnest_files=unnest_files,
        )

    def export_survey_responses(
        self,
        survey_id: int,
        *,
        export_format: Literal[
            "csv",
            "html",
            "pdf",
            "excel",
            "word",
            "json",
            "spss",
            "stata",
            "r_syntax",
            "r_data",
        ] = "csv",
        language: str | None = None,
        answer_format: Literal["long", "short"] | None = None,
        csv_separator: Literal[",", ";", "\t"] | None = None,
        filters: Sequence[Mapping[str, Any]] | None = None,
    ) -> bytes:
        """Export the responses of a survey to a file.

        Same as :meth:`~citric.rest.RESTResponses.export`, available as
        ``client.responses.export``.

        Args:
            survey_id: Survey ID.
            export_format: Format of the exported file.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.
            answer_format: Whether to export the full answer texts (``long``) or
                the answer codes (``short``).
            csv_separator: Field separator, for CSV exports.
            filters: Filters, in the same format as for :meth:`get_survey_responses`.
                All responses are exported if not given.

        Returns:
            The content of the exported file.

        .. minlimesurvey:: 7.0.0

        .. versionadded:: 3.0.0
        """
        return self.responses.export(
            survey_id,
            export_format=export_format,
            language=language,
            answer_format=answer_format,
            csv_separator=csv_separator,
            filters=filters,
        )

    def get_statistics_overview(
        self,
        survey_id: int,
        *,
        language: str | None = None,
    ) -> RESTStatisticsOverviewResponse:
        """Get the statistics overview of a survey.

        It includes the response counts, the daily activity for the last 30 days
        and the latest responses.

        Same as :meth:`~citric.rest.RESTStatistics.overview`, available as
        ``client.statistics.overview``.

        Args:
            survey_id: Survey ID.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.

        Returns:
            The statistics overview.

        .. minlimesurvey:: 7.0.0

        .. versionadded:: 3.0.0
        """
        return self.statistics.overview(survey_id, language=language)

    def get_statistics_glance(
        self,
        survey_id: int,
        *,
        language: str | None = None,
    ) -> RESTStatisticsGlance:
        """Get the statistics of a survey at a glance.

        Same as :meth:`~citric.rest.RESTStatistics.glance`, available as
        ``client.statistics.glance``.

        Args:
            survey_id: Survey ID.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.

        Returns:
            The response counts and completion figures.

        .. minlimesurvey:: 7.0.0

        .. versionadded:: 3.0.0
        """
        return self.statistics.glance(survey_id, language=language)

    def get_statistics(
        self,
        survey_id: int,
        *,
        min_id: int | None = None,
        max_id: int | None = None,
        completed: bool | None = None,
        search: Sequence[str] | None = None,
        language: str | None = None,
        page_size: int | None = None,
        current_page: int | None = None,
    ) -> RESTStatisticsPage:
        """Get one page of the statistics of a survey, per question.

        Same as :meth:`~citric.rest.RESTStatistics.get`, available as
        ``client.statistics.get``.

        Args:
            survey_id: Survey ID.
            min_id: Only include responses with an ID of at least this.
            max_id: Only include responses with an ID of at most this.
            completed: Only include complete (``True``) or incomplete (``False``)
                responses.
            search: Search terms, to only include responses containing them.
            language: Language of the question and answer texts. Defaults to the
                survey's base language.
            page_size: Number of questions per page.
            current_page: Zero-based page number.

        Returns:
            The page of statistics.

        .. minlimesurvey:: 7.0.0

        .. versionadded:: 3.0.0
        """
        return self.statistics.get(
            survey_id,
            min_id=min_id,
            max_id=max_id,
            completed=completed,
            search=search,
            language=language,
            page_size=page_size,
            current_page=current_page,
        )

    def get_site_settings(self) -> RESTSiteSettings:
        """Get the settings of the LimeSurvey site.

        Returns:
            The site name, time zone, languages, date formats and upload limit.

        .. minlimesurvey:: 6.6.0

        .. versionadded:: NEXT_VERSION
        """
        response = self.make_request("GET", "/rest/v1/site-settings")
        return response.json()

    def get_version_info(self) -> RESTVersionInfo:
        """Get the version information of the LimeSurvey instance.

        Returns:
            The database and assets versions.

        .. versionadded:: 3.0.0
        """
        response = self.make_request("GET", "/rest/v1/version-info")
        return response.json()

    def get_survey_groups(self) -> RESTSurveyGroupList:
        """Get the survey groups.

        LimeSurvey serves the same list from ``survey-groups`` and
        ``survey-group-list``. This method uses ``survey-groups``.

        Returns:
            The survey groups.

        .. versionadded:: 3.0.0
        """
        response = self.make_request("GET", "/rest/v1/survey-groups")
        return response.json()
