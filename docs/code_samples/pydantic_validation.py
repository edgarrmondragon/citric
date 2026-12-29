# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Validate survey responses with Pydantic."""

# ruff: file-ignore[print]

from __future__ import annotations

# start example
from citric import Client
from citric.types import ResponseData
from pydantic import BaseModel, ConfigDict, NaiveDatetime, TypeAdapter

survey_id = 123456

client = Client(
    "https://mylimeserver.com/index.php/admin/remotecontrol",
    "iamadmin",
    "secret",
)

responses = client.export_responses_dict(survey_id)

# Validate the responses with the type that Citric already has for them
validated = TypeAdapter(list[ResponseData]).validate_python(responses)


# Or write a model with the fields you need, to also convert them to other types
class Response(BaseModel):
    """A survey response."""

    model_config = ConfigDict(extra="allow")  # Keep the answers

    id: int
    submitdate: NaiveDatetime | None


for response in TypeAdapter(list[Response]).validate_python(responses):
    print(response.id, response.submitdate, response.model_extra)
# end example
