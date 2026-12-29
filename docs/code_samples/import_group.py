# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Create and import a question group using Python objects."""

from __future__ import annotations

# start example
from citric import Client
from citric.enums import QuestionType
from citric.objects import GroupL10n, Question, QuestionGroup, QuestionL10n

LS_URL = "http://localhost:8001/index.php/admin/remotecontrol"

client = Client(LS_URL, "iamadmin", "secret")

survey_id = client.list_surveys()[0]["sid"]

group = QuestionGroup(
    title="Your feedback",
    description="Tell us what you think",
    l10ns={
        "es": GroupL10n(title="Tu opinión", description="Cuéntanos qué piensas"),
    },
    questions=[
        Question(
            title="FB01",
            type=QuestionType.LONG_FREE_TEXT,
            l10ns={
                "en": QuestionL10n(question="What did you like?"),
                "es": QuestionL10n(question="¿Qué te gustó?"),
            },
        ),
    ],
)

group_id = client.import_group(group.to_lsg(), survey_id)
# end example
