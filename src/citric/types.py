# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Citric Python types."""

from __future__ import annotations

__lazy_modules__ = {
    "citric",
    "io",
}

import io
import sys
from typing import Any, Literal, NotRequired, Required, TypeAlias

from citric import enums

if sys.version_info >= (3, 15):
    from typing import TypedDict
else:
    from typing_extensions import TypedDict

__all__ = [
    "CPDBParticipantImportResult",
    "EncodedFile",
    "ExportAdditionalOptions",
    "FileMetadata",
    "FileUploadResult",
    "GroupProperties",
    "LanguageProperties",
    "LanguagePropertiesUpdate",
    "MailOutcome",
    "MailParticipantOutcome",
    "OperationStatus",
    "PartialLanguageProperties",
    "ParticipantData",
    "ParticipantInfo",
    "ParticipantListElement",
    "Permission",
    "QuestionProperties",
    "QuestionPropertiesUpdate",
    "QuestionReference",
    "QuestionsListElement",
    "QuotaListElement",
    "QuotaProperties",
    "RESTAnswer",
    "RESTAnswerL10n",
    "RESTQuestion",
    "RESTQuestionGroup",
    "RESTQuestionGroupL10n",
    "RESTQuestionL10n",
    "RESTResponseData",
    "RESTShowGroupInfo",
    "RESTShowQNumCode",
    "RESTStatisticsDataPoint",
    "RESTStatisticsGlance",
    "RESTStatisticsItem",
    "RESTStatisticsOverview",
    "RESTStatisticsOverviewData",
    "RESTStatisticsOverviewResponse",
    "RESTStatisticsPage",
    "RESTSurveyDetail",
    "RESTSurveyFile",
    "RESTSurveyFilesPage",
    "RESTSurveyGroup",
    "RESTSurveyGroupList",
    "RESTSurveyImportResult",
    "RESTSurveyLanguageSettings",
    "RESTSurveyOwner",
    "RESTSurveyResponsesMeta",
    "RESTSurveyResponsesPage",
    "RESTSurveyResponsesPagination",
    "RESTSurveyResponsesPatchExceptionError",
    "RESTSurveyResponsesPatchResult",
    "RESTSurveyResponsesPatchValidationError",
    "RESTVersionInfo",
    "RPCResponse",
    "ReadableFile",
    "ResponseData",
    "ResponseExportFormat",
    "Result",
    "SetQuotaPropertiesResult",
    "SurveyListElement",
    "SurveyProperties",
    "SurveySummary",
    "SurveyUserActivationSettings",
    "UserDetails",
    "UserRole",
]

Result: TypeAlias = Any

#: Yes/No/Inherit type alias.
YesNo: TypeAlias = Literal["Y", "N", "I"]


class _FileMetadataBase(TypedDict):
    """Common metadata for file upload result or uploaded file."""

    size: int
    """The size of the file."""

    name: str
    """The name of the file."""

    ext: str
    """The extension of the file."""

    filename: str
    """The filename of the file."""


class FileUploadResult(_FileMetadataBase):
    """File upload result."""

    success: bool
    """Whether the file was uploaded successfully."""

    msg: str
    """The message of the file."""


class GroupProperties(TypedDict, total=False):
    """Group properties."""

    gid: int
    """The group ID."""

    sid: int
    """The survey ID."""

    group_order: int
    """The group order."""

    randomization_group: str
    """The randomization group."""

    grelevance: str
    """The group relevance."""

    group_name: str
    """The group name."""

    description: str
    """The group description."""


class LanguageProperties(TypedDict):
    """Language properties, as returned when all settings are requested.

    Every column of the language settings table is present. Nullable columns are
    ``None`` when unset.
    """

    surveyls_survey_id: int
    """The survey ID."""

    surveyls_language: str
    """The language code."""

    surveyls_title: str
    """The survey title."""

    surveyls_description: str | None
    """The survey description."""

    surveyls_welcometext: str | None
    """The survey welcome text."""

    surveyls_endtext: str | None
    """The survey end text."""

    surveyls_policy_notice: str | None
    """The survey policy notice."""

    surveyls_policy_error: str | None
    """The survey policy error."""

    surveyls_policy_notice_label: str | None
    """The survey policy notice label."""

    surveyls_url: str | None
    """The survey URL."""

    surveyls_urldescription: str | None
    """The survey URL description."""

    surveyls_email_invite_subj: str | None
    """The survey email invite subject."""

    surveyls_email_invite: str | None
    """The survey email invite."""

    surveyls_email_remind_subj: str | None
    """The survey email remind subject."""

    surveyls_email_remind: str | None
    """The survey email remind."""

    surveyls_email_register_subj: str | None
    """The survey email register subject."""

    surveyls_email_register: str | None
    """The survey email register."""

    surveyls_email_confirm_subj: str | None
    """The survey email confirm subject."""

    surveyls_email_confirm: str | None
    """The survey email confirm."""

    surveyls_dateformat: int
    """The survey date format."""

    surveyls_attributecaptions: str | None
    """The survey attribute captions."""

    surveyls_alias: str | None
    """The survey alias."""

    email_admin_notification_subj: str | None
    """The email admin notification subject."""

    email_admin_notification: str | None
    """The email admin notification."""

    email_admin_responses_subj: str | None
    """The email admin responses subject."""

    email_admin_responses: str | None
    """The email admin responses."""

    surveyls_numberformat: int
    """The survey number format."""

    attachments: str | None
    """The attachments."""


class LanguagePropertiesUpdate(TypedDict, total=False):
    """Language properties the user can update.

    The survey ID and language can't be changed.
    """

    surveyls_title: str
    """The survey title."""

    surveyls_description: str | None
    """The survey description."""

    surveyls_welcometext: str | None
    """The survey welcome text."""

    surveyls_endtext: str | None
    """The survey end text."""

    surveyls_policy_notice: str | None
    """The survey policy notice."""

    surveyls_policy_error: str | None
    """The survey policy error."""

    surveyls_policy_notice_label: str | None
    """The survey policy notice label."""

    surveyls_url: str | None
    """The survey URL."""

    surveyls_urldescription: str | None
    """The survey URL description."""

    surveyls_email_invite_subj: str | None
    """The survey email invite subject."""

    surveyls_email_invite: str | None
    """The survey email invite."""

    surveyls_email_remind_subj: str | None
    """The survey email remind subject."""

    surveyls_email_remind: str | None
    """The survey email remind."""

    surveyls_email_register_subj: str | None
    """The survey email register subject."""

    surveyls_email_register: str | None
    """The survey email register."""

    surveyls_email_confirm_subj: str | None
    """The survey email confirm subject."""

    surveyls_email_confirm: str | None
    """The survey email confirm."""

    surveyls_dateformat: int
    """The survey date format."""

    surveyls_attributecaptions: str | None
    """The survey attribute captions."""

    surveyls_alias: str | None
    """The survey alias."""

    email_admin_notification_subj: str | None
    """The email admin notification subject."""

    email_admin_notification: str | None
    """The email admin notification."""

    email_admin_responses_subj: str | None
    """The email admin responses subject."""

    email_admin_responses: str | None
    """The email admin responses."""

    surveyls_numberformat: int
    """The survey number format."""

    attachments: str | None
    """The attachments."""


class PartialLanguageProperties(LanguagePropertiesUpdate, total=False):
    """Language properties, as returned when only some settings are requested."""

    surveyls_survey_id: int
    """The survey ID."""

    surveyls_language: str
    """The language code."""


class MailParticipantOutcome(TypedDict):
    """Individual outcome of sending an email to a participant."""

    name: str
    """The participant's full name."""

    email: str
    """The participant's email address."""

    status: Literal["OK", "fail"]
    """Whether the email was sent successfully."""

    warning: Any | None
    """Warnings raised while sending the email, if any."""

    error: str | None
    """The error message, if the email failed to send."""


class MailOutcome(TypedDict, extra_items=MailParticipantOutcome):  # type:ignore[call-arg]
    """Overall outcome of sending an email to a list of participants."""

    status: str
    """A summary status message, e.g. the number of emails left to send."""


class OperationStatus(TypedDict):
    """Delete language result."""

    status: str
    """The status of the operation."""


class QuestionsListElement(TypedDict):
    """List questions result."""

    id: int
    """The question ID."""
    qid: int
    """The question ID."""
    parent_qid: int
    """The parent question ID."""
    gid: int
    """The group ID."""
    sid: int
    """The survey ID."""

    question: str
    """The question."""
    help: str
    """The question help text."""
    language: str
    """The question language."""

    type: str
    """The question type."""

    title: str
    """The question title."""

    preg: str
    """The question preg."""

    other: YesNo
    """Whether the question has an "other" option."""

    mandatory: YesNo
    """Whether the question is mandatory."""

    encrypted: YesNo
    """Whether the question is encrypted."""

    question_order: int
    """The question order."""

    scale_id: int
    """The question scale ID."""

    same_default: int
    """The question same default."""

    relevance: str
    """The question relevance."""

    question_theme_name: str
    """The question theme name."""

    modulename: str
    """The question module name."""

    same_script: int
    """The question same script."""


class QuestionProperties(TypedDict, total=False):
    """Question properties result."""

    qid: int
    """The question ID."""

    parent_qid: int
    """The parent question ID."""

    gid: int
    """The group ID."""

    sid: int
    """The survey ID."""

    question: str
    """The question text in the survey language."""

    help: str
    """The question help text in the survey language."""

    script: str
    """The question script."""

    questionl10ns: dict[str, Any]
    """The question language-specific attributes."""

    type: str
    """The question type."""

    title: str
    """The question title."""

    preg: str
    """The question preg."""

    other: YesNo
    """Whether the question has an "other" option."""

    mandatory: YesNo
    """Whether the question is mandatory."""

    encrypted: YesNo
    """Whether the question is encrypted."""

    question_order: int
    """The question order."""

    scale_id: int
    """The question scale ID."""

    same_default: int
    """The question same default."""

    relevance: str
    """The question relevance."""

    question_theme_name: str
    """The question theme name."""

    modulename: str
    """The question module name."""

    same_script: int
    """The question same script."""

    available_answers: dict[str, Any] | list[Any] | Literal["No available answers"]
    """The available answers, keyed by answer code.

    ``"No available answers"`` if the question has no subquestions.

    LimeSurvey versions before 7.8.0+ may return a list instead of a mapping when
    all the codes are numeric (``0``, ``1``, ...).
    """

    answeroptions: dict[str, Any] | list[Any] | Literal["No available answer options"]
    """The answer options, keyed by answer code.

    ``"No available answer options"`` if the question has no answer options.

    LimeSurvey versions before 7.8.0+ may return a list instead of a mapping when
    all the codes are numeric (``0``, ``1``, ...).
    """

    subquestions: Any
    """The subquestions."""

    default_values: Any
    """The default values."""

    defaultvalue: str | None
    """The default value for the requested language."""

    attributes: dict[str, Any] | Literal["No available attributes"]
    """The question attributes."""

    attributes_lang: dict[str, Any] | Literal["No available attributes"]
    """The question attributes language."""


class QuestionPropertiesUpdate(TypedDict, total=False):
    """Question properties the user can update."""

    question: str
    """The question text in the survey language."""

    help: str
    """The question help text in the survey language."""

    script: str
    """The question script."""

    questionl10ns: dict[str, Any]
    """The question language-specific attributes."""

    title: str
    """The question title."""

    preg: str
    """The question preg."""

    other: YesNo
    """Whether the question has an "other" option."""

    mandatory: YesNo
    """Whether the question is mandatory."""

    encrypted: YesNo
    """Whether the question is encrypted."""

    scale_id: int
    """The question scale ID."""

    same_default: int
    """The question same default."""

    relevance: str
    """The question relevance."""

    question_theme_name: str
    """The question theme name."""

    modulename: str
    """The question module name."""

    same_script: int
    """The question same script."""

    available_answers: dict[str, Any] | list[Any]
    """The available answers, keyed by answer code.

    LimeSurvey versions before 7.8.0+ may return a list instead of a mapping when
    all the codes are numeric (``0``, ``1``, ...).
    """

    answeroptions: dict[str, Any] | list[Any]
    """The answer options, keyed by answer code.

    LimeSurvey versions before 7.8.0+ may return a list instead of a mapping when
    all the codes are numeric (``0``, ``1``, ...).
    """

    subquestions: Any
    """The subquestions."""

    default_values: Any
    """The default values."""

    attributes: dict[str, Any]
    """The question attributes."""

    attributes_lang: dict[str, Any]
    """The question attributes language."""


class QuotaListElement(TypedDict):
    """List quotas result."""

    id: int
    """The quota ID."""

    name: str
    """The quota name."""

    action: int
    """The quota action."""

    limit: int
    """The quota limit."""

    active: int
    """Whether the quota is active."""

    autoload_url: int
    """Whether the quota autoload URL is active."""


class QuotaProperties(TypedDict, total=False):
    """Quota properties result."""

    id: int
    """The quota ID."""

    sid: int
    """The survey ID."""

    name: str
    """The quota name."""

    qlimit: int
    """The quota limit."""

    action: int
    """The quota action."""

    active: int
    """Whether the quota is active."""

    autoload_url: int
    """Whether the quota autoload URL is active."""

    completeCount: int
    """Count of completed interviews for this quota."""

    # Quota Language Settings

    quotals_message: str
    """Quota message for this language."""

    quotals_url: str
    """Quota end-URL for this language."""

    quotals_urldescrip: str
    """Quota end-URL description for this language."""


class RPCRequest(TypedDict):
    """RPC response payload."""

    method: str
    """RPC method name."""

    params: list[Any]
    """RPC method parameters."""

    id: int
    """The ID of the request."""


class RPCResponse(TypedDict):
    """RPC response payload."""

    id: int
    """The ID of the request."""

    result: Result
    """The result of the RPC call."""

    error: str | None
    """The error message of the RPC call."""


class SetQuotaPropertiesResult(TypedDict):
    """Set quota properties result."""

    success: bool
    """Whether the operation was successful."""

    message: QuotaProperties
    """The quota properties."""


class SurveyListElement(TypedDict):
    """List surveys result."""

    sid: int
    """The survey ID."""

    gsid: NotRequired[int | None]
    """The survey group ID.

    .. minlimesurveyattribute:: 6.10.0
    """

    surveyls_title: str
    """The survey title."""

    startdate: str | None
    """The survey start date."""

    expires: str | None
    """The survey expiration date."""

    active: YesNo
    """Whether the survey is active."""


class SurveyProperties(TypedDict, total=False):
    """Survey properties result."""

    sid: int
    """The survey ID."""

    code: str | None
    """The survey code, an internal title of up to 128 characters.

    .. version-added:: 3.1.0
    .. minlimesurveyattribute:: 7.13.0
    """

    owner_id: int
    """The survey owner ID."""

    gsid: int
    """The survey group ID."""

    active: YesNo
    """Whether the survey is active."""

    expires: str | None
    """The survey expiration date."""

    startdate: str | None
    """The survey start date."""

    anonymized: YesNo
    """Whether the survey is anonymized."""

    faxto: str
    """The survey fax number."""

    format: enums.NewSurveyType | Literal["A", "G", "S", "I"]
    """The survey format.

    Options: all in one, group by group, question by question, or inherit.
    """

    savetimings: YesNo
    """Whether the survey saves timing."""

    template: str
    """The survey template."""

    datestamp: YesNo
    """Whether the survey stamps dates."""

    usecookie: YesNo
    """Whether the survey uses cookies."""

    allowregister: YesNo
    """Whether the survey allows registration."""

    allowsave: YesNo
    """Whether the survey allows saving."""

    autonumber_start: int
    """The survey autonumber start."""

    autoredirect: YesNo
    """Whether the survey auto-redirects."""

    allowprev: YesNo
    """Whether the survey allows previous."""

    printanswers: YesNo
    """Whether the survey prints answers."""

    ipaddr: YesNo
    """Whether the survey uses IP addresses."""

    ipanonymize: YesNo
    """Whether the survey anonymizes IP addresses."""

    refurl: YesNo
    """Whether the survey uses referrer URLs."""

    savequotaexit: YesNo
    """Whether to save matched quota ID."""

    datecreated: str
    """The survey creation date."""

    showsurveypolicynotice: Literal[0, 1, 2]
    """Whether the survey shows policy notice."""

    publicstatistics: YesNo
    """Whether the survey is public."""

    publicgraphs: YesNo
    """Whether the survey graphs are public."""

    listpublic: YesNo
    """Whether the survey is listed publicly."""

    tokenanswerspersistence: YesNo
    """Whether the survey token answers persist."""

    assessments: YesNo
    """Whether the survey uses assessments."""

    usecaptcha: YesNo
    """Whether the survey uses CAPTCHA."""

    usetokens: YesNo
    """Whether the survey uses tokens."""

    attributedescriptions: str | None
    """The survey attribute descriptions."""

    tokenlength: int
    """The survey token length."""

    alloweditaftercompletion: YesNo
    """Whether the survey allows editing after completion."""

    googleanalyticsstyle: str | None
    """Whether the survey uses Google Analytics style."""

    googleanalyticsapikey: str | None
    """The survey Google Analytics API key."""

    tokenencryptionoptions: str
    """The survey token encryption options."""

    showxquestions: YesNo
    """Whether the survey shows x questions."""

    showgroupinfo: Literal["B", "N", "D", "X", "I"]
    """Whether the survey shows group info."""

    shownoanswer: YesNo
    """Whether the survey shows no answer."""

    showqnumcode: Literal["B", "N", "C", "X", "I"]
    """Whether the survey shows question number code."""

    showwelcome: YesNo
    """Whether the survey shows welcome."""

    showprogress: YesNo
    """Whether the survey shows progress."""

    questionindex: int
    """Index of the survey question."""

    navigationdelay: int
    """The survey navigation delay."""

    nokeyboard: YesNo
    """Whether the survey should allow keyboard input."""

    bouncetime: int | None
    """The survey bounce time."""

    bounceprocessing: YesNo
    """Whether the survey bounces are processed."""

    bounceaccounttype: str | None
    """The survey bounce account type."""

    bounceaccounthost: str | None
    """The survey bounce account host."""

    bounceaccountpass: str | None
    """The survey bounce account password."""

    bounceaccountencryption: str | None
    """The survey bounce account encryption."""

    bounceaccountuser: str | None
    """The survey bounce account user."""

    htmlemail: YesNo
    """Whether the survey emails are HTML."""

    sendconfirmation: YesNo
    """Whether the survey sends confirmation."""

    bounce_email: str | None
    """The survey bounce email."""

    emailresponseto: str | None
    """The survey email response to."""

    emailnotificationto: str | None
    """The survey email notification to."""

    admin: str
    """The survey admin."""

    admin_email: str
    """The survey admin email."""

    language: str
    """The survey language."""

    additional_languages: str
    """The survey additional languages."""

    access_mode: str
    """Whether the access mode is open (O) or closed (C).

    If O token-based participation may be supported, if C, it's enforced."""

    adminemail: str
    """Survey administrator email address."""

    lastmodified: str
    """Last modification date as an SQL datetime (``YYYY-MM-DD HH:mm:ss``)."""

    preselectnoanswer: Literal["Y", "N", "I"]
    """Whether to preselect "No answer" (yes, no or inherit)."""

    showregisterpolicy: Literal["Y", "N", "I"]
    """Whether to show the registration policy (yes, no or inherit)."""

    showtokenpolicy: Literal["Y", "N", "I"]
    """Whether to show the token policy (yes, no or inherit)."""

    welcome_image: str | None
    """JSON-encoded path and settings for image to be displayed on welcome screen.

    https://github.com/LimeSurvey/LimeSurvey/blob/122c67a50a6ad313ee3fd18b3c563d4112aee39f/application/models/Survey.php#L156
    """


class CPDBParticipantImportResult(TypedDict):
    """CPDB participant import result."""

    ImportCount: int
    """The number of participants imported."""

    UpdateCount: int
    """The number of participants updated."""

    RemoveCount: NotRequired[int]
    """The number of participants removed."""

    InvalidParticipantIds: NotRequired[list[str]]
    """The list of invalid participant IDs.

    .. minlimesurveyattribute:: 6.17.19
    .. minlimesurveyattribute:: 7.9.0
    """


class SurveyUserActivationSettings(TypedDict, total=False):
    """User settings for survey activation."""

    anonymized: bool
    """Whether the survey is anonymized."""

    datestamp: bool
    """Whether the survey records dates."""

    ipaddr: bool
    """Whether the survey records IP addresses."""

    ipanonymize: bool
    """Whether the survey anonymizes IP addresses."""

    refurl: bool
    """Whether the survey records referrer URLs."""

    savetimings: bool
    """Whether the survey saves response timings."""

    savequotaexit: bool
    """Whether the survey saves matched quota ID."""


class ExportAdditionalOptions(TypedDict, total=False):
    """Export formatting options."""

    convertY: bool
    """Convert ``Y`` response values.

    If ``response_type`` is ``short``, then this indicates that ``Y`` responses should
    be converted to another value that is specified by ``yValue``.
    """

    yValue: Any
    """The value to convert ``Y`` responses to."""

    convertN: bool
    """Convert ``N`` response values.

    If ``response_type`` is ``short``, then this indicates that ``N`` responses should
    be converted to another value that is specified by ``nValue``.
    """

    nValue: Any
    """The value to convert ``N`` responses to."""

    headerSpacesToUnderscores: bool
    """Indicates whether to convert spaces in question headers to underscores."""

    headingTextLength: int
    """Indicates whether to ellipsize each text part to."""

    useEMCode: bool
    """Indicates whether to use ExpressionScript Engine code."""

    headCodeTextSeparator: str
    """What is the characters to separate code and text."""

    csvFieldSeparator: str
    """What is the character to separate CSV fields."""

    csvMaskEquations: bool
    """Mask CSV/Excel equation fields to prevent CSV injection attacks."""

    stripHtmlCode: Literal["1", "0"]
    """Strip HTML code from the responses.

    - ``1``: Strip HTML code.
    - ``0``: No stripping.
    """


class Permission(TypedDict, total=False):
    """Permission."""

    id: int
    """The permission ID."""

    entity: str
    """The permission entity."""

    entity_id: int
    """The permission entity ID."""

    uid: int
    """The ID of the user the permission belongs to."""

    permission: str
    """The permission."""

    create_p: int
    """Whether the permission can create."""

    read_p: int
    """Whether the permission can read."""

    update_p: int
    """Whether the permission can update."""

    delete_p: int
    """Whether the permission can delete."""

    import_p: int
    """Whether the permission can import."""

    export_p: int
    """Whether the permission can export."""


class UserRole(TypedDict):
    """A role assigned to a user."""

    role_id: int
    """The role ID."""

    name: str
    """The role name."""

    description: str
    """The role description."""


class UserDetails(TypedDict, total=False):
    """User details."""

    uid: int
    """The user ID."""

    users_name: str
    """The user name."""

    full_name: str
    """The user full name."""

    parent_id: int
    """The user parent ID."""

    lang: str | None
    """The user preferred language."""

    email: str | None
    """The user email."""

    htmleditormode: str | None
    """The user preferred HTML editor mode."""

    templateeditormode: str
    """The user preferred template editor mode."""

    questionselectormode: str
    """The user preferred question type selector."""

    dateformat: int
    """The user date format."""

    created: str | None
    """The user creation date."""

    modified: str | None
    """The user modification date."""

    validation_key: str | None
    """The user validation key."""

    validation_key_expiration: str | None
    """The user validation key expiration."""

    last_forgot_email_password: str | None
    """The user last forgot email password."""

    permissions: list[Permission]
    """The user permissions."""

    last_login: str | None
    """The user last login."""

    user_status: Literal[0, 1]
    """The user status. See :class:`citric.enums.UserStatus`."""

    expires: str | None
    """The user expiration date."""

    session_token: str | None
    """The user session token."""

    effective_global_permissions: dict[str, dict[str, bool]]
    """The effective global permissions of the user, including those granted by roles.

    Maps each permission name to a mapping of action to whether it's allowed.
    """

    roles: list[UserRole]
    """The roles assigned to the user."""


class QuestionReference(TypedDict):
    """Uploaded file question reference."""

    title: str
    """Question title."""

    qid: int
    """Question ID."""


class FileMetadata(_FileMetadataBase):
    """Uploaded file metadata."""

    question: QuestionReference
    """Reference to the question that the file was uploaded to."""

    index: int
    """File index."""


class EncodedFile(TypedDict):
    """A file uploaded to a survey response."""

    meta: FileMetadata
    """Metadata about the file."""

    content: str
    """File content as base64 encoded string."""


class ReadableFile(TypedDict):
    """A file uploaded to a survey response."""

    meta: FileMetadata
    """Metadata about the file."""

    content: io.BytesIO
    """File content as :py:class:`io.BytesIO <io.BytesIO>`."""


class SurveySummary(TypedDict, total=False):
    """Survey summary."""

    token_count: int
    """The number of tokens."""

    token_invalid: int
    """The number of invalid tokens."""

    token_sent: int
    """The number of tokens sent."""

    token_opted_out: int
    """The number of tokens opted out."""

    token_completed: int
    """The number of tokens completed."""

    token_screenout: int
    """The number of tokens screenout."""

    completed_responses: int
    """The number of completed responses."""

    incomplete_responses: int
    """The number of incomplete responses."""

    full_responses: int
    """The number of full responses."""


class ParticipantInfo(TypedDict):
    """Participant info."""

    firstname: str
    """The participant first name."""

    lastname: str
    """The participant last name."""

    email: str
    """The participant email."""


class ParticipantData(TypedDict, extra_items=Any):  # type: ignore[call-arg]
    """New participant details for :meth:`~citric.Client.add_participants`."""

    token: str
    """The participant access code."""

    firstname: str
    """The participant first name."""

    lastname: str
    """The participant last name."""

    email: str
    """The participant email."""


class ParticipantListElement(TypedDict, total=False):
    """Participant list element."""

    tid: Required[int]
    """The participant access code ID."""

    token: Required[str]
    """The participant access code."""

    participant_info: Required[ParticipantInfo]
    """The participant info."""

    emailstatus: str
    """The participant email status."""

    language: str
    """The participant language."""

    blacklisted: YesNo
    """Whether the participant is blacklisted."""

    sent: YesNo
    """Whether the participant invitation was sent."""

    remindersent: YesNo
    """Whether the participant reminder was sent."""

    remindercount: int
    """The total number of reminders sent."""

    completed: YesNo
    """Whether the participant completed the survey."""

    usesleft: int
    """How many uses left to fill questionnaire for this participant."""

    validfrom: str
    """Start date of the participant access code."""

    validuntil: str
    """End date of the participant access code."""


class ResponseExportFormat(TypedDict):
    """A response export format available on the server."""

    type: str
    """The export type, for example ``csv``."""

    label: str | None
    """The plain-text label, in English."""

    tooltip: str | None
    """The plain-text tooltip, in English."""

    isDefault: bool
    """Whether this is the default export format."""


class ResponseData(TypedDict, total=False, extra_items=Any):  # type: ignore[call-arg]
    """A survey response."""

    id: int
    """The response ID."""

    startlanguage: str
    """The response language."""

    seed: str | None
    """A random seed."""

    lastpage: int | None
    """The last accessed paged in the survey."""

    submitdate: str | None
    """
    The date when the response was submitted, if it has been, as an SQL datetime
    (``YYYY-MM-DD HH:mm:ss``).
    """

    token: str | None
    """The participant token associated to the response."""

    startdate: str
    """
    The date when the response was created, as an SQL datetime
    (``YYYY-MM-DD HH:mm:ss``).
    """

    datestamp: str
    """
    The date when the response was last updated, as an SQL datetime
    (``YYYY-MM-DD HH:mm:ss``).
    """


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
