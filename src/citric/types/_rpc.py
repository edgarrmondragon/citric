# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Python types for the LimeSurvey RemoteControl 2 API."""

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
    "RPCRequest",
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
    "YesNo",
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

    usecaptcha: Literal[
        "A",
        "B",
        "C",
        "D",
        "X",
        "R",
        "S",
        "N",
        "E",
        "F",
        "G",
        "H",
        "I",
        "J",
        "K",
        "L",
        "M",
        "O",
        "P",
        "T",
        "U",
        "1",
        "2",
        "3",
        "4",
        "5",
        "6",
    ]
    """Where the survey uses CAPTCHA.

    Each code combines the settings for survey access, registration, and saving and
    loading responses. For example, ``A`` enables all of them, ``N`` none of them, and
    ``E`` inherits all of them. See `SurveyUseCaptcha.php
    <https://github.com/LimeSurvey/LimeSurvey/blob/f1a0baf/application/models/services/SurveyUseCaptcha.php>`_
    for the other codes.
    """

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
