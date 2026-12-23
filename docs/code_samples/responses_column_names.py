# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Add responses using column names instead of question codes."""

# ruff: file-ignore[hardcoded-password-string]

from __future__ import annotations

# start example
from citric import Client

URL = "http://localhost:8001/index.php/admin/remotecontrol"
USERNAME = "iamadmin"
PASSWORD = "secret"

survey_id = 12

with Client(URL, USERNAME, PASSWORD) as client:
    # Look up the column names once
    columns = {
        field["title"]: column
        for column, field in client.get_fieldmap(survey_id).items()
        if field.get("qid") and not field.get("aid")
    }

    # Reuse them for as many calls as needed
    for answer in ("Y", "N"):
        client.add_response(
            survey_id,
            {columns["G02Q04"]: answer},
            map_question_codes=False,
        )
# end example
