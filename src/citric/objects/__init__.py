# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Python classes associated with LimeSurvey objects (surveys, questions, etc.)."""

__lazy_modules__ = {
    "citric.objects._participant",
    "citric.objects._question",
}

from ._group import GroupL10n, QuestionGroup
from ._participant import Participant, to_yes_no
from ._question import AnswerOption, Question, QuestionL10n
from ._survey import Survey, SurveyL10n

__all__ = [
    "AnswerOption",
    "GroupL10n",
    "Participant",
    "Question",
    "QuestionGroup",
    "QuestionL10n",
    "Survey",
    "SurveyL10n",
    "to_yes_no",
]
