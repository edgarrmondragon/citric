# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Python types for the LimeSurvey REST API."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from typing import Any, Literal, NotRequired, TypeAlias

if sys.version_info >= (3, 15):
    from typing import TypedDict
else:
    from typing_extensions import TypedDict

__all__ = [
    "RESTAnswer",
    "RESTAnswerL10n",
    "RESTDateFormat",
    "RESTEffectivePermissions",
    "RESTExpressionDiagnostic",
    "RESTExpressionValidation",
    "RESTLanguage",
    "RESTParticipantFilter",
    "RESTPermission",
    "RESTPermissions",
    "RESTQuestion",
    "RESTQuestionField",
    "RESTQuestionFilter",
    "RESTQuestionGroup",
    "RESTQuestionGroupL10n",
    "RESTQuestionL10n",
    "RESTResponseData",
    "RESTResponseFilter",
    "RESTShowGroupInfo",
    "RESTShowQNumCode",
    "RESTSiteSettings",
    "RESTStatisticsDataPoint",
    "RESTStatisticsDateValues",
    "RESTStatisticsGlance",
    "RESTStatisticsItem",
    "RESTStatisticsOverview",
    "RESTStatisticsOverviewData",
    "RESTStatisticsOverviewResponse",
    "RESTStatisticsPage",
    "RESTSurveyArchive",
    "RESTSurveyDataFilter",
    "RESTSurveyDetail",
    "RESTSurveyFile",
    "RESTSurveyFilesPage",
    "RESTSurveyGroup",
    "RESTSurveyGroupList",
    "RESTSurveyImage",
    "RESTSurveyImageUploadResult",
    "RESTSurveyImportResult",
    "RESTSurveyLanguageSettings",
    "RESTSurveyLogic",
    "RESTSurveyOwner",
    "RESTSurveyResponsesMeta",
    "RESTSurveyResponsesPage",
    "RESTSurveyResponsesPagination",
    "RESTSurveyResponsesPatchExceptionError",
    "RESTSurveyResponsesPatchResult",
    "RESTSurveyResponsesPatchValidationError",
    "RESTSurveyTemplate",
    "RESTTranslations",
    "RESTUser",
    "RESTUserDetail",
    "RESTUserPermissions",
    "RESTVersionInfo",
]


class RESTSurveyLanguageSettings(TypedDict):
    """Survey language settings, as returned by the REST API."""

    sid: int
    language: str
    title: str
    description: str | None
    welcomeText: str | None
    endText: str | None
    policyNotice: str | None
    policyError: str | None
    alias: str | None
    policyNoticeLabel: str | None
    url: str | None
    urlDescription: str | None
    dateFormat: int
    numberFormat: int


class RESTAnswerL10n(TypedDict):
    """Localized answer text, as returned by the REST API."""

    id: int
    aid: int
    answer: str
    language: str


class RESTAnswer(TypedDict):
    """Question answer option, as returned by the REST API."""

    aid: int
    qid: int
    code: str
    sortOrder: int
    assessmentValue: int
    scaleId: int
    l10ns: dict[str, RESTAnswerL10n]
    """Localized answer texts, keyed by language code."""


class RESTQuestionL10n(TypedDict):
    """Localized question text, as returned by the REST API."""

    id: int
    qid: int
    question: str
    help: str | None
    script: str | None
    language: str


class RESTQuestion(TypedDict):
    """Question or subquestion, as returned by the REST API."""

    qid: int
    parentQid: int
    sid: int
    gid: int
    type: str
    title: str
    preg: str | None
    other: bool
    mandatory: bool | str
    encrypted: bool
    sortOrder: int
    scaleId: int
    sameDefault: bool
    questionThemeName: str | None
    moduleName: str | None
    relevance: str | None
    sameScript: bool
    showAssessmentValue: NotRequired[bool]

    l10ns: dict[str, RESTQuestionL10n]
    """Localized question texts, keyed by language code."""

    attributes: dict[str, dict[str, str]]
    """Question attributes, keyed by attribute name, then by language code."""

    scenarios: Any
    """Condition scenarios of the question."""

    conditiontext: str
    """Human-readable condition text."""

    answers: list[RESTAnswer]
    """Answer options."""

    subquestions: NotRequired[list[RESTQuestion]]
    """Subquestions, if the question has any."""


class RESTQuestionGroupL10n(TypedDict):
    """Localized question group text, as returned by the REST API."""

    id: int
    gid: int
    groupName: str
    description: str | None
    language: str


class RESTQuestionGroup(TypedDict):
    """Question group, as returned by the REST API."""

    gid: int
    sid: int
    sortOrder: int
    randomizationGroup: str | None
    gRelevance: str | None

    l10ns: dict[str, RESTQuestionGroupL10n]
    """Localized group texts, keyed by language code."""

    questions: list[RESTQuestion]
    """Questions in the group."""


class RESTSurveyGroup(TypedDict):
    """Survey group, as returned by the REST API."""

    gsid: int
    name: str
    title: str | None
    description: str | None
    sortOrder: int
    alwaysAvailable: bool | None


class RESTSurveyOwner(TypedDict):
    """Survey owner, as returned by the REST API.

    Since LimeSurvey 7.15.0, survey details only include the owner's ``uid``,
    ``name``, ``fullName`` and ``email``. Older versions return more keys. See
    `TransformerOutputSurveyDetail.php
    <https://github.com/LimeSurvey/LimeSurvey/blob/5e681943ae3202d8a87172b422697d230d87b0fb/application/libraries/Api/Command/V1/Transformer/Output/TransformerOutputSurveyDetail.php#L242-L248>`_.
    """

    uid: int
    name: str
    fullName: str
    email: str

    # TODO(edgarrmondragon): Remove these fields, they will no longer be returned by
    # the API in the future
    # https://github.com/LimeSurvey/LimeSurvey/blob/5e681943ae3202d8a87172b422697d230d87b0fb/application/libraries/Api/Command/V1/Transformer/Output/TransformerOutputSurveyDetail.php#L242-L248
    parentId: NotRequired[int]
    lang: NotRequired[str]
    htmlEditorMode: NotRequired[str]
    templateEditorMode: NotRequired[str]
    questionSelectorMode: NotRequired[str]
    dateFormat: NotRequired[int]
    lastLogin: NotRequired[str | None]
    created: NotRequired[str | None]
    modified: NotRequired[str | None]
    userStatus: NotRequired[int]


class RESTShowGroupInfo(TypedDict):
    """Whether to show group name and description."""

    showGroupName: bool
    showGroupDescription: bool


class RESTShowQNumCode(TypedDict):
    """Whether to show question number and code."""

    showNumber: bool
    showCode: bool


class RESTSurveyDetail(TypedDict):
    """Survey details, as returned by the REST API.

    Derived from LimeSurvey's ``TransformerOutputSurveyDetail`` and
    ``TransformerOutputSurvey``, not from its (inaccurate) OpenAPI schema.
    """

    sid: int

    code: NotRequired[str | None]
    """The survey code, an internal title of up to 128 characters.

    .. version-added:: 3.1.0
    .. minlimesurveyattribute:: 7.13.0
    """

    gsid: int
    ownerId: int
    active: bool
    admin: str | None
    adminEmail: str | None
    language: str
    additionalLanguages: str | None
    expires: str | None
    startDate: str | None
    anonymized: bool
    saveTimings: bool
    datestamp: bool
    useCookie: bool
    allowRegister: bool
    allowSave: bool
    autoNumberStart: int
    autoRedirect: bool
    allowPrev: bool
    printAnswers: bool
    ipAddr: bool
    ipAnonymize: bool
    refUrl: bool
    saveQuotaExit: NotRequired[bool]
    dateCreated: str | None
    publicStatistics: bool
    publicGraphs: bool
    listPublic: bool
    sendConfirmation: bool
    tokenAnswersPersistence: bool
    htmlEmail: bool
    assessments: bool
    useCaptcha: str
    useCaptchaAccess: bool
    useCaptchaRegistration: bool
    useCaptchaSaveLoad: bool
    useTokens: bool
    bounceEmail: str | None
    attributeDescriptions: Any
    emailResponseTo: str | None
    emailNotificationTo: str | None
    tokenLength: int
    showXQuestions: bool
    showGroupInfo: RESTShowGroupInfo
    showNoAnswer: bool
    preselectNoAnswer: NotRequired[bool]
    showQNumCode: RESTShowQNumCode
    bounceTime: int | None
    bounceProcessing: bool
    bounceAccountType: str | None
    bounceAccountHost: str | None
    bounceAccountPass: str | None
    bounceAccountEncryption: str | None
    bounceAccountUser: str | None
    showWelcome: bool
    showProgress: bool
    questionIndex: int
    navigationDelay: int
    allowedItAfterCompletion: bool
    googleAnalyticsStyle: int | None
    googleAnalyticsApiKey: str | None
    showSurveyPolicyNotice: int
    template: str
    format: str
    access_mode: str | None

    welcomeImage: NotRequired[str | None]
    """JSON-encoded path and settings for image to be displayed on welcome screen.

    https://github.com/LimeSurvey/LimeSurvey/blob/122c67a50a6ad313ee3fd18b3c563d4112aee39f/application/models/Survey.php#L156
    """

    languageSettings: dict[str, RESTSurveyLanguageSettings]
    """Language settings, keyed by survey language code."""

    languages: list[str]
    """All survey language codes."""

    questionGroups: list[RESTQuestionGroup]
    """Question groups, with their questions and answers."""

    answerOptionLayouts: NotRequired[dict[str, str]]
    """Answer option layout of each question type that has answer options.

    Keyed by question type code. The layout is ``<answer scales>-<subquestion scales>``,
    for example ``1-0``. Changing a question to a type with the same layout keeps its
    answer options.

    .. version-added:: 3.1.0
    .. minlimesurveyattribute:: 7.12.0
    """

    subquestionScales: NotRequired[dict[str, Literal[0, 1, 2]]]
    """Number of subquestion scales of each question type.

    Keyed by question type code. ``2`` for types with rows and columns, ``1`` for
    other types with subquestions and ``0`` for types without subquestions. See
    `QuestionService.php
    <https://github.com/LimeSurvey/LimeSurvey/blob/e810204d699801ad6f7faeea2676a687d4de2dde/application/models/services/QuestionAggregateService/QuestionService.php#L513-L529>`_.

    .. version-added:: NEXT_VERSION
    .. minlimesurveyattribute:: 7.16.0
    """

    templateInherited: str
    formatInherited: str
    isEditorCompatible: NotRequired[bool]
    hasTokens: bool
    previewLink: str
    surveyGroup: RESTSurveyGroup | None
    owner: RESTSurveyOwner | None
    ownerInherited: RESTSurveyOwner | None
    questionTypeDefaultAttributeValues: NotRequired[dict[str, Any] | list[Any]]
    """An empty PHP array is serialized as a JSON list."""
    hasSurveyUpdatePermission: bool

    canChangeSurveyGroup: NotRequired[bool]
    """Whether the current user may move the survey to another survey group.

    See `Survey.php
    <https://github.com/LimeSurvey/LimeSurvey/blob/e810204d699801ad6f7faeea2676a687d4de2dde/application/models/Survey.php#L2821-L2832>`_.

    .. version-added:: NEXT_VERSION
    .. minlimesurveyattribute:: 7.16.0
    """

    surveyMenus: dict[str, Any]
    googleAnalyticsApiKeySetting: str | None
    ownersList: list[dict[str, Any]]
    availableThemes: NotRequired[list[dict[str, Any]]]
    groupsList: dict[str, str]
    """Survey group names, keyed by survey group ID."""

    themesettings: dict[str, Any]
    templatePreview: str
    noKeyboard: NotRequired[bool]
    """Only returned by LimeSurvey 6."""

    hasResponsesTable: NotRequired[bool]
    """Whether the survey has a responses table in the backend.

    .. version-added:: 3.0.0
    """

    participantEncryptedAttributes: NotRequired[list[str] | None]
    """List of encrypted attributes in the survey.

    .. version-added:: 3.0.0
    """


class RESTSurveyResponsesPagination(TypedDict):
    """Pagination metadata of a page of survey responses.

    .. version-added:: 3.0.0
    """

    pageSize: int
    """Number of items per page."""

    currentPage: int
    """Zero-based page number."""

    totalItems: int
    """Total number of items across all pages."""

    totalPages: int
    """Total number of pages."""


class RESTSurveyResponsesMeta(TypedDict):
    """Metadata of a page of survey responses.

    .. version-added:: 3.0.0
    """

    pagination: RESTSurveyResponsesPagination
    """Pagination metadata."""

    filters: Any
    """The filters sent in the request."""

    sort: Any
    """The sort definition sent in the request."""

    sortableColumns: NotRequired[list[str]]
    """Keys of the response columns that the responses can be sorted by.

    .. version-added:: 3.1.0
    .. minlimesurveyattribute:: 7.12.0
    """


class RESTResponseData(TypedDict, extra_items=Any):  # type: ignore[call-arg]
    """A survey response."""

    id: int
    """The response ID."""

    language: str
    """The response language."""

    seed: str | None
    """A random seed."""

    lastPage: int | None
    """The last accessed paged in the survey."""

    submitDate: str | None
    """
    The date when the response was submitted, if it has been, as an SQL datetime
    (``YYYY-MM-DD HH:mm:ss``).
    """

    token: str | None
    """The participant token associated to the response."""

    startDate: str
    """
    The date when the response was created, as an SQL datetime
    (``YYYY-MM-DD HH:mm:ss``).
    """

    dateLastAction: str
    """
    The date when the response was last updated, as an SQL datetime
    (``YYYY-MM-DD HH:mm:ss``).
    """


class RESTSurveyResponsesPage(TypedDict):
    """A page of survey responses from the REST API.

    .. version-added:: 3.0.0
    """

    responses: list[RESTResponseData]
    """The responses, keyed by response column name.

    The columns depend on the survey.
    """

    surveyQuestions: Any
    """Metadata of the question columns."""

    timingFields: list[dict[str, Any]]
    """Metadata of the timing columns.

    Empty if the survey doesn't save timings.
    """

    _meta: RESTSurveyResponsesMeta
    """Pagination, filters and sort."""


class RESTSurveyResponsesPatchExceptionError(TypedDict):
    """A survey responses patch operation that failed while being applied.

    .. version-added:: NEXT_VERSION
    """

    error: str | None
    """The error message."""

    code: int
    """The code of the PHP exception."""

    entity: str
    """The entity of the operation."""

    id: str | None
    """The ID given in the operation, always as a string."""

    op: str
    """The type of the operation."""

    context: dict[str, Any]
    """The context of the operation, with the survey ID."""


class RESTSurveyResponsesPatchValidationError(TypedDict):
    """A survey responses patch operation that LimeSurvey rejected as invalid.

    .. version-added:: NEXT_VERSION
    """

    error: str
    """The error message."""

    systemErrors: list[str]
    """The reasons why the operation is invalid."""

    entity: str
    """The entity of the operation."""

    id: Any
    """The ID given in the operation, unchanged."""

    op: str
    """The type of the operation."""

    context: dict[str, Any]
    """The context of the operation, with the survey ID."""


class RESTSurveyResponsesPatchResult(TypedDict):
    """Result of patching survey responses with the REST API.

    .. version-added:: NEXT_VERSION
    """

    operationsApplied: int
    """Number of operations applied."""

    validationErrors: NotRequired[list[RESTSurveyResponsesPatchValidationError]]
    """The operations that were rejected as invalid, if any."""

    exceptionErrors: NotRequired[list[RESTSurveyResponsesPatchExceptionError]]
    """The operations that failed while being applied, if any."""


class RESTSurveyFile(TypedDict):
    """An uploaded file in a response to a file upload question.

    .. version-added:: 3.0.0
    """

    responseId: int
    """ID of the response the file belongs to."""

    index: int | str
    """Position of the file in the response's list of files."""

    name: str
    """File name."""

    title: str
    """File title."""

    comment: str
    """File comment."""

    size: float
    """File size, in kilobytes."""

    ext: str
    """Lowercase file extension."""


class RESTSurveyFilesPage(TypedDict):
    """A page of files uploaded in survey responses from the REST API.

    .. version-added:: 3.0.0
    """

    files: list[RESTSurveyFile]
    """The files, one per entry."""

    _meta: RESTSurveyResponsesMeta
    """Pagination, filters and sort."""


class RESTVersionInfo(TypedDict):
    """Version information, as returned by the REST API.

    .. version-added:: 3.0.0
    """

    dbVersion: int | None
    """Version of the database schema."""

    assetsVersionNumber: str | None
    """Version number used to bust the cache of static assets."""

    needsDbUpdate: bool | None
    """Whether the database needs to be updated."""


class RESTSurveyGroupList(TypedDict):
    """List of survey groups, as returned by the REST API.

    .. version-added:: 3.0.0
    """

    surveyGroups: list[RESTSurveyGroup]
    """The survey groups."""


class RESTStatisticsOverview(TypedDict):
    """Response counts and completion figures of a survey.

    .. version-added:: 3.0.0
    """

    totalResponses: int
    """Number of responses."""

    incompleteResponses: int
    """Number of incomplete responses."""

    completionRate: float
    """Percentage of complete responses, rounded to two decimals."""

    avgCompletionTime: float | None
    """Average time to complete, rounded to two decimals.

    ``None`` if there are no completed responses.
    """


class RESTStatisticsGlance(TypedDict):
    """Survey statistics at a glance, as returned by the REST API.

    .. version-added:: 3.0.0
    """

    statistics: RESTStatisticsOverview
    """Response counts and completion figures."""


class RESTStatisticsDataPoint(TypedDict):
    """A data point of a statistics item."""

    key: str
    """Identifier of the data point."""

    title: str
    """Display title of the data point."""

    value: int
    """Count for the data point."""


class RESTStatisticsItem(TypedDict):
    """Statistics of a question or metric."""

    title: str
    """Title of the item."""

    legend: list[str]
    """Labels of the data points."""

    data: list[RESTStatisticsDataPoint]
    """The data points."""

    total: int | None
    """Total count, if applicable."""

    meta: NotRequired[dict[str, Any]]
    """Additional metadata, like the ``period`` of the daily activity.

    Omitted if empty. Defined by the ``$meta`` argument of LimeSurvey's
    `StatisticsChartDTO
    <https://github.com/LimeSurvey/LimeSurvey/blob/master/application/models/services/SurveyStatistics/Charts/StatisticsChartDTO.php>`_.
    """


class RESTStatisticsOverviewData(TypedDict):
    """Content of the statistics overview of a survey."""

    statistics: RESTStatisticsOverview
    """Response counts and completion figures."""

    dailyActivity: RESTStatisticsItem
    """Responses per day, for the last 30 days."""

    responses: list[dict[str, Any]]
    """The latest responses, with their answers."""

    surveyQuestions: NotRequired[dict[str, Any] | list[Any]]
    """Metadata of the question columns of the latest responses, by field name.

    Empty if the user may not read the responses. An empty PHP array is serialized
    as a JSON list. See
    `StatisticsOverview.php
    <https://github.com/LimeSurvey/LimeSurvey/blob/5e681943ae3202d8a87172b422697d230d87b0fb/application/libraries/Api/Command/V1/StatisticsOverview.php#L95-L110>`_.

    .. version-added:: 3.1.0
    .. minlimesurveyattribute:: 7.15.0
    """


class RESTStatisticsOverviewResponse(TypedDict):
    """Statistics overview of a survey, as returned by the REST API.

    .. version-added:: 3.0.0
    """

    overview: RESTStatisticsOverviewData
    """The overview."""


class RESTStatisticsPage(TypedDict):
    """A page of survey statistics from the REST API.

    .. version-added:: 3.0.0
    """

    statistics: list[RESTStatisticsItem]
    """Statistics for each question or metric."""

    pagination: dict[str, Any] | None
    """Pagination metadata."""


class RESTStatisticsDateValues(TypedDict):
    """The answers to a date question, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    hasTime: bool
    """Whether the question asks for a time."""

    total: int
    """Number of answers with a valid date."""

    days: dict[str, dict[str, int]]
    """Number of answers, keyed by day (``YYYY-MM-DD``) and time (``HH:MM:SS``).

    The time is empty if the question doesn't ask for it.
    """


class RESTSurveyImportResult(TypedDict):
    """Result of importing a survey with the REST API.

    Derived from the value returned by LimeSurvey's ``XMLImportSurvey`` for
    LSS files, which ``importSurveyFile`` passes through.

    .. version-added:: 3.0.0
    """

    newsid: int | str
    """ID of the new survey.

    LimeSurvey keeps the ID read from the file as a string, and only uses an
    integer when it has to assign a new, random ID.
    """

    oldsid: str
    """ID of the survey in the imported file."""

    languages: int
    """Number of languages supported by the survey."""

    surveys: int
    """Number of surveys imported."""

    groups: int
    """Number of question groups imported."""

    questions: int
    """Number of questions imported."""

    subquestions: int
    """Number of subquestions imported."""

    answers: int
    """Number of answers imported."""

    question_attributes: int
    """Number of question attributes imported."""

    defaultvalues: int
    """Number of default values imported."""

    assessments: int
    """Number of assessments imported."""

    quota: int
    """Number of quotas imported."""

    quotals: int
    """Number of quota language settings imported."""

    quotamembers: int
    """Number of quota members imported."""

    plugin_settings: int
    """Number of plugin settings imported."""

    themes: int
    """Number of themes imported."""

    survey_url_parameters: int
    """Number of survey URL parameters imported."""

    conditions: NotRequired[int]
    """Number of conditions imported."""

    importwarnings: list[str]
    """Warnings generated during the import, possibly containing HTML."""

    access_mode: str
    """Survey access mode, either ``O`` (open) or ``C`` (closed)."""

    theme_options_original_data: str
    """JSON-encoded theme options data from the imported survey."""

    theme_options_differences: list[Any]
    """Differences between the imported survey's theme options and the current one's."""

    theme_original: NotRequired[str]
    """JSON-encoded theme data from the imported survey."""

    template_deleted: NotRequired[str]
    """Flag indicating whether the template used by the imported survey was deleted."""

    FieldReMap: dict[str, str] | list[Any]
    """Mapping of old to new response field names.

    LimeSurvey returns an empty list instead of an empty object when there is
    nothing to map.
    """


class RESTSurveyImage(TypedDict):
    """Location of an image uploaded to a survey.

    .. version-added:: NEXT_VERSION
    """

    filePath: str
    """Path of the image in the server's URL, to use it in the survey."""

    previewUrl: str
    """Full URL of the image."""

    # LimeSurvey 7.12.0 no longer returns these keys
    fileUrl: NotRequired[str]
    """URL built from the image's path on the server. Use ``previewUrl`` instead."""

    previewPath: NotRequired[str]
    """Same as ``filePath``."""


class RESTSurveyImageUploadResult(TypedDict):
    """Result of uploading an image to a survey with the REST API.

    .. version-added:: NEXT_VERSION
    """

    success: Literal[True]
    """Whether the image was uploaded. Rejected images raise an exception instead."""

    uploadResultMessage: str
    """Message describing the result."""

    uploaded: RESTSurveyImage
    """The uploaded image."""

    fileName: NotRequired[str]
    """Name the image was saved with.

    .. minlimesurveyattribute:: 7.0.12
    """

    # LimeSurvey 7.12.0 no longer returns this key
    allFilesInDir: NotRequired[list[RESTSurveyImage]]
    """All the images uploaded to the survey, including the new one."""


class RESTLanguage(TypedDict):
    """A language supported by LimeSurvey, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    description: str
    """Name of the language."""

    nativedescription: str
    """Name of the language in the language itself, possibly with HTML entities."""

    rtl: bool
    """Whether the language is written from right to left."""

    dateformat: int
    """ID of the default date format of the language."""

    radixpoint: Literal[0, 1]
    """Default decimal separator, either a dot (``0``) or a comma (``1``)."""

    momentjs: NotRequired[str | None]
    """Moment.js locale."""

    cldr: NotRequired[str]
    """CLDR locale, if it differs from the language code."""

    bcp47: NotRequired[str]
    """BCP 47 language tag, if it differs from the language code.

    .. minlimesurveyattribute:: 7.2.0
    """

    fdow: NotRequired[Literal[0, 1, 2, 3, 4, 5, 6]]
    """First day of the week, from ``0`` (Sunday) to ``6`` (Saturday).

    .. minlimesurveyattribute:: 7.7.0
    """


class RESTTranslations(TypedDict):
    """Translations of LimeSurvey's interface, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    translations: dict[str, str]
    """The translated texts, keyed by the English ones."""

    languages: dict[str, RESTLanguage]
    """The languages supported by LimeSurvey, keyed by language code.

    See :meth:`citric.rest.RESTI18n.get_languages`.
    """


class RESTDateFormat(TypedDict):
    """A date format, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    phpdate: str
    """Format for PHP, like ``Y-m-d``."""

    jsdate: str
    """Format for JavaScript, like ``YYYY-MM-DD``."""

    dateformat: str
    """Format to show to users, like ``yyyy-mm-dd``."""


class RESTSiteSettings(TypedDict):
    """Settings of the LimeSurvey site, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    siteName: str
    """Name of the site."""

    timezone: str
    """Time zone of the server."""

    languages: NotRequired[dict[str, RESTLanguage]]
    """The languages available in the site, keyed by language code.

    .. minlimesurveyattribute:: 6.9.0
    """

    dateFormats: NotRequired[dict[str, RESTDateFormat]]
    """The date formats, keyed by ID.

    .. minlimesurveyattribute:: 6.9.0
    """

    maximumFileUploadSize: NotRequired[int]
    """Maximum size of uploaded files, in bytes.

    .. minlimesurveyattribute:: 7.6.0
    """


class RESTUser(TypedDict):
    """A user, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    uid: int
    """User ID."""

    name: str
    """Username."""

    fullName: str
    """Full name."""

    parentId: int
    """ID of the user that created this one, or ``0``."""

    lang: str | None
    """Language code."""

    email: str | None
    """Email address."""

    htmlEditorMode: Literal["default", "inline", "popup", "none"] | None
    """HTML editor mode."""

    templateEditorMode: Literal["default", "full", "none"]
    """Template editor mode."""

    questionSelectorMode: Literal["default", "full", "none"]
    """Question type selector mode."""

    dateFormat: int
    """ID of the date format."""

    lastLogin: str | None
    """Date and time of the last login."""

    created: str | None
    """Date and time the user was created."""

    modified: str | None
    """Date and time the user was last modified."""

    userStatus: int
    """Whether the user is active (``1``) or not (``0``)."""


class RESTUserDetail(RESTUser):
    """The details of a user, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    timezone: NotRequired[str]
    """Time zone used to display dates.

    .. minlimesurveyattribute:: 7.0.0
    """

    isSuperAdmin: NotRequired[bool]
    """Whether the user is a super administrator.

    .. minlimesurveyattribute:: 7.7.0
    """


RESTPermission = TypedDict(
    "RESTPermission",
    {
        "create": bool,
        "read": bool,
        "update": bool,
        "delete": bool,
        "import": bool,
        "export": bool,
    },
)
"""Whether each action is allowed by a permission, as returned by the REST API.

- ``create``: Whether the user can create items.
- ``read``: Whether the user can view items.
- ``update``: Whether the user can update items.
- ``delete``: Whether the user can delete items.
- ``import``: Whether the user can import items.
- ``export``: Whether the user can export items.

Actions that don't apply to a permission are always ``False``.

.. version-added:: NEXT_VERSION
"""


class RESTEffectivePermissions(TypedDict):
    """What a user can do in a survey, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    surveyRead: bool
    """Whether the user can view the survey."""

    surveyUpdate: bool
    """Whether the user can update the survey's content, settings or texts."""

    surveyContentUpdate: NotRequired[bool]
    """Whether the user can update the survey's content.

    .. minlimesurveyattribute:: 7.16.0
    """

    scriptUpdate: NotRequired[bool]
    """Whether the user can update the scripts of the survey's questions.

    .. minlimesurveyattribute:: 7.17.0
    """

    surveyContentCreate: NotRequired[bool]
    """Whether the user can add content to the survey.

    .. minlimesurveyattribute:: 7.16.0
    """

    surveyContentDelete: NotRequired[bool]
    """Whether the user can delete content from the survey.

    .. minlimesurveyattribute:: 7.16.0
    """

    surveySettingsUpdate: NotRequired[bool]
    """Whether the user can update the survey's settings.

    .. minlimesurveyattribute:: 7.16.0
    """

    surveyLocaleUpdate: NotRequired[bool]
    """Whether the user can update the survey's texts.

    .. minlimesurveyattribute:: 7.16.0
    """

    themeOptionsUpdate: NotRequired[bool]
    """Whether the user can update the theme options.

    .. minlimesurveyattribute:: 7.16.0
    """

    tokensCreate: NotRequired[bool]
    """Whether the user can add participants.

    .. minlimesurveyattribute:: 7.16.0
    """

    tokensDelete: NotRequired[bool]
    """Whether the user can delete participants.

    .. minlimesurveyattribute:: 7.16.0
    """

    participantsAccess: NotRequired[bool]
    """Whether the user can open the list of participants.

    .. minlimesurveyattribute:: 7.16.0
    """

    responsesRead: bool
    """Whether the user can view responses or statistics, or update responses."""

    responsesUpdate: bool
    """Whether the user can update responses."""

    responsesList: NotRequired[bool]
    """Whether the user can list responses.

    .. minlimesurveyattribute:: 7.16.0
    """

    responsesExport: NotRequired[bool]
    """Whether the user can export responses.

    .. minlimesurveyattribute:: 7.16.0
    """

    responsesDelete: NotRequired[bool]
    """Whether the user can delete responses.

    .. minlimesurveyattribute:: 7.16.0
    """

    statisticsRead: NotRequired[bool]
    """Whether the user can view statistics.

    .. minlimesurveyattribute:: 7.16.0
    """

    responsesCreate: NotRequired[bool]
    """Whether the user can add responses.

    .. minlimesurveyattribute:: 7.16.0
    """

    surveyActivation: NotRequired[bool]
    """Whether the user can activate and deactivate the survey.

    .. minlimesurveyattribute:: 7.16.0
    """

    surveyContentImport: NotRequired[bool]
    """Whether the user can import content into the survey.

    .. minlimesurveyattribute:: 7.16.0
    """

    surveyExport: NotRequired[bool]
    """Whether the user can export the survey.

    .. minlimesurveyattribute:: 7.16.0
    """

    surveyArchiveExport: NotRequired[bool]
    """Whether the user can export the survey archive.

    .. minlimesurveyattribute:: 7.16.0
    """

    surveyCreate: NotRequired[bool]
    """Whether the user can create surveys.

    .. minlimesurveyattribute:: 7.16.0
    """

    surveyPermissions: NotRequired[dict[str, RESTPermission]]
    """The permissions on the survey, keyed by name.

    .. minlimesurveyattribute:: 7.16.0
    """


RESTPermissions = TypedDict(
    "RESTPermissions",
    {
        "global": dict[str, RESTPermission],
        "survey": dict[str, dict[str, RESTPermission]],
        "effective": NotRequired[RESTEffectivePermissions],
    },
)
"""The permissions of a user, as returned by the REST API.

- ``global``: The global permissions, keyed by name.
- ``survey``: The permissions granted on each survey, keyed by survey ID and name.
- ``effective``: What the user can do in the requested survey. Only returned for a
  survey ID, by LimeSurvey 7.5.0 and later.

.. version-added:: NEXT_VERSION
"""


class RESTUserPermissions(TypedDict):
    """The result of getting the permissions of a user with the REST API.

    .. version-added:: NEXT_VERSION
    """

    permissions: RESTPermissions
    """The permissions."""

    permissionsHash: NotRequired[str]
    """Hash that changes with the user's permissions on the survey.

    Only returned for the ID of an existing survey.

    .. minlimesurveyattribute:: 7.16.0
    """


class RESTQuestionFilter(TypedDict):
    """Filter responses by the answer to a question.

    The keys to use depend on the type of the question:

    - Single and multiple choice: ``answerCodes``.
    - Text: ``text``.
    - Numerical input: ``numberMin`` and ``numberMax``.
    - Date: ``dateFrom`` and ``dateTo``.
    - Multiple short text and multiple numerical input: ``subquestion``, and the
      same keys as for text or numerical input.
    - Arrays: ``row`` and ``column``, and ``column2`` for the second scale.
    - Arrays of numbers or texts: ``row`` and ``column``, and the same keys as for
      numerical input or text.
    - Ranking: ``row`` and ``column``.
    - File upload: ``fileUploaded``, and ``text`` for the titles of the files.

    .. minlimesurvey:: 7.9.0

    .. version-added:: NEXT_VERSION
    """

    source: Literal["question"]
    """Kind of filter."""

    join: NotRequired[Literal["and", "or"]]
    """How to combine the filter with the ones before it. Defaults to ``and``."""

    qid: int
    """Question ID."""

    answerCodes: NotRequired[Sequence[str | int]]
    """Answers to match any of.

    Answer codes, or subquestion IDs for multiple choice questions. Use ``-oth-`` for
    the "Other" option.
    """

    text: NotRequired[str]
    """Text that the answer contains."""

    numberMin: NotRequired[float]
    """Minimum value, inclusive."""

    numberMax: NotRequired[float]
    """Maximum value, inclusive."""

    dateFrom: NotRequired[str]
    """First date, as ``YYYY-MM-DD``."""

    dateTo: NotRequired[str]
    """Last date, as ``YYYY-MM-DD``."""

    subquestion: NotRequired[int]
    """Subquestion ID."""

    row: NotRequired[int]
    """Subquestion ID of the row, or the position for ranking questions, from 1."""

    column: NotRequired[str | int]
    """Answer code, or subquestion ID of the column for arrays of numbers or texts."""

    column2: NotRequired[str | int]
    """Answer code in the second scale."""

    fileUploaded: NotRequired[Literal["Y", "N"]]
    """Whether files were uploaded."""


class RESTSurveyDataFilter(TypedDict):
    """Filter responses by their own data, like the submission date.

    The keys to use depend on the ``field``:

    - ``id`` and ``seed``: ``numberMin`` and ``numberMax``.
    - ``submitdate`` and ``datestamp``: ``dateFrom`` and ``dateTo``.
    - ``completed``: ``included``.
    - ``startlanguage``: ``languages``.

    .. minlimesurvey:: 7.9.0

    .. version-added:: NEXT_VERSION
    """

    source: Literal["surveyData"]
    """Kind of filter."""

    join: NotRequired[Literal["and", "or"]]
    """How to combine the filter with the ones before it. Defaults to ``and``."""

    field: Literal[
        "id",
        "seed",
        "submitdate",
        "datestamp",
        "completed",
        "startlanguage",
    ]
    """Field to filter by."""

    numberMin: NotRequired[float]
    """Minimum value, inclusive."""

    numberMax: NotRequired[float]
    """Maximum value, inclusive."""

    dateFrom: NotRequired[str]
    """First date, as ``YYYY-MM-DD``."""

    dateTo: NotRequired[str]
    """Last date, as ``YYYY-MM-DD``."""

    included: NotRequired[Literal["all", "complete", "incomplete"]]
    """Which responses to include."""

    languages: NotRequired[Sequence[str]]
    """Language codes to match any of."""


class RESTParticipantFilter(TypedDict):
    """Filter responses by the data of their participant.

    The survey can't be anonymized, and must have a participants table.

    .. minlimesurvey:: 7.9.0

    .. version-added:: NEXT_VERSION
    """

    source: Literal["participant"]
    """Kind of filter."""

    join: NotRequired[Literal["and", "or"]]
    """How to combine the filter with the ones before it. Defaults to ``and``."""

    attribute: str
    """Column of the participants table, like ``email`` or ``attribute_1``."""

    value: str | int
    """Text that the attribute contains, or the exact value of numerical attributes."""


RESTResponseFilter: TypeAlias = (
    RESTQuestionFilter | RESTSurveyDataFilter | RESTParticipantFilter
)
"""A filter for survey responses.

.. version-added:: NEXT_VERSION
"""


class RESTSurveyTemplate(TypedDict):
    """The rendered page of a survey, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    template: str
    """HTML of the page."""

    title: NotRequired[str]
    """Title of the survey. Omitted if the survey doesn't have the language."""

    subtitle: NotRequired[str | None]
    """Description of the survey. Omitted if the survey doesn't have the language."""


class RESTQuestionField(TypedDict):
    """A response column of a question, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    fieldname: str
    """Name of the column, for example ``Q12_S34``."""

    sid: int
    """The survey ID."""

    gid: int
    """The question group ID."""

    qid: int
    """The question ID."""

    sqid: int | None
    """The subquestion ID, if the column belongs to one."""

    aid: int | str
    """What the column holds within the question.

    For example, the code of a subquestion, ``other``, the position in a ranking
    question, or an empty string.
    """

    title: str
    """The question code."""

    scale_id: int | None
    """The answer scale, for questions with two of them."""


class RESTSurveyArchive(TypedDict):
    """The data LimeSurvey archived when a survey was deactivated.

    .. version-added:: NEXT_VERSION
    """

    timestamp: str | Literal[0]
    """When the data was archived, for example ``20261229212150``.

    It's ``0`` in the entry that stands for the current data of an active survey.
    """

    count: int
    """Number of archived responses. Always ``0`` for the current data."""

    types: list[Literal["questions", "survey", "timings", "tokens"]]
    """The kinds of tables in the archive. Empty for the current data."""

    newformat: NotRequired[bool]
    """Whether the archive includes the questions. Omitted for the current data."""

    hastokens: NotRequired[bool]
    """Whether the survey is active and has participants now.

    .. minlimesurveyattribute:: 6.16.0
    """


class RESTSurveyLogic(TypedDict):
    """The logic check of a survey, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    html: str
    """The report, as HTML."""

    errors: int
    """Number of errors found."""


RESTExpressionDiagnostic = TypedDict(
    "RESTExpressionDiagnostic",
    {
        "from": int,
        "to": int,
        "severity": Literal["error", "warning"],
        "message": str,
    },
)
"""A problem found in an ExpressionScript expression.

``from`` and ``to`` are the start and end of the affected text, in UTF-16 code units.
They match the indices of a Python string, unless it has characters like emoji.

.. version-added:: NEXT_VERSION
"""


class RESTExpressionValidation(TypedDict):
    """The validation of an ExpressionScript expression, as returned by the REST API.

    .. version-added:: NEXT_VERSION
    """

    valid: bool
    """Whether the expression has no errors. It can still have warnings."""

    diagnostics: list[RESTExpressionDiagnostic]
    """The errors and warnings found."""
