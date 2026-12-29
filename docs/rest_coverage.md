# REST endpoints coverage

| Name | Implemented |
| :----------------------------------------- | :-------------------------------------------------- |
| `POST /rest/v1/session` | [Yes](citric.RESTClient.authenticate) |
| `DELETE /rest/v1/session` | [Yes](citric.RESTClient.close) |
| `GET /rest/v1/survey` | [Yes](citric.rest.RESTSurveys.list_) |
| `GET /rest/v1/survey-detail/{survey_id}` | [Yes](citric.rest.RESTSurveys.get) |
| `PATCH /rest/v1/survey-detail/{survey_id}` | [Yes](citric.rest.RESTSurveys.patch) |
| `POST /rest/v1/survey-import` | [Yes](citric.rest.RESTSurveys.import_) |
| `POST /rest/v1/file-upload-survey-image/{survey_id}` | [Yes](citric.rest.RESTSurveys.upload_image) |
| `POST /rest/v1/survey-responses/{survey_id}` | [Yes](citric.rest.RESTResponses.list_) |
| `PATCH /rest/v1/survey-responses/{survey_id}` | [Yes](citric.rest.RESTResponses.patch) |
| `POST /rest/v1/survey-responses-export/{survey_id}` | [Yes](citric.rest.RESTResponses.export) |
| `GET /rest/v1/statistics-overview/{survey_id}` | [Yes](citric.RESTClient.get_statistics_overview) |
| `GET /rest/v1/statistics-glance/{survey_id}` | [Yes](citric.RESTClient.get_statistics_glance) |
| `GET /rest/v1/statistics/{survey_id}` | [Yes](citric.RESTClient.get_statistics) |
| `GET /rest/v1/version-info` | [Yes](citric.RESTClient.get_version_info) |
| `GET /rest/v1/survey-groups` | [Yes](citric.RESTClient.get_survey_groups) |
| `GET /rest/v1/survey-group-list` | [Yes](citric.RESTClient.get_survey_groups) |
| `GET /rest/v1/i18n/{lang}` | [Yes](citric.rest.RESTI18n.get) |
| `GET /rest/v1/i18n-refresh-languages/{lang}` | [Yes](citric.rest.RESTI18n.get_languages) |
| `POST /rest/v1/i18n-missing` | [Yes](citric.rest.RESTI18n.add_missing) |
