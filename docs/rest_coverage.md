# REST endpoints coverage

| Name | Implemented |
| :----------------------------------------- | :-------------------------------------------------- |
| `POST /rest/v1/auth` | [Yes](citric.RESTClient.authenticate) |
| `PUT /rest/v1/auth` | [Yes](citric.RESTClient.refresh_token) |
| `DELETE /rest/v1/auth` | [Yes](citric.RESTClient.close) |
| `GET /rest/v1/survey` | [Yes](citric.rest.RESTSurveys.list_) |
| `GET /rest/v1/survey-detail/{survey_id}` | [Yes](citric.rest.RESTSurveys.get) |
| `PATCH /rest/v1/survey-detail/{survey_id}` | [Yes](citric.rest.RESTSurveys.patch) |
| `POST /rest/v1/survey-import` | [Yes](citric.rest.RESTSurveys.import_) |
| `POST /rest/v1/file-upload-survey-image/{survey_id}` | [Yes](citric.rest.RESTSurveys.upload_image) |
| `GET /rest/v1/survey-template/{survey_id}` | [Yes](citric.rest.RESTSurveys.get_template) |
| `POST /rest/v1/survey-template/{survey_id}` | [Yes](citric.rest.RESTSurveys.get_template) |
| `GET /rest/v1/survey-questions-fieldname/{survey_id}` | [Yes](citric.rest.RESTSurveys.get_fieldnames) |
| `GET /rest/v1/survey-archives/{survey_id}` | [Yes](citric.rest.RESTSurveys.get_archives) |
| `GET /rest/v1/survey-logic/{survey_id}` | [Yes](citric.rest.RESTSurveys.get_logic) |
| `POST /rest/v1/expression-script-validation/{survey_id}` | [Yes](citric.rest.RESTSurveys.validate_expression) |
| `GET /rest/v1/questionThemeAttribute` | No |
| `POST /rest/v1/survey-responses/{survey_id}` | [Yes](citric.rest.RESTResponses.list_) |
| `PATCH /rest/v1/survey-responses/{survey_id}` | [Yes](citric.rest.RESTResponses.patch) |
| `POST /rest/v1/survey-responses-export/{survey_id}` | [Yes](citric.rest.RESTResponses.export) |
| `GET /rest/v1/statistics-overview/{survey_id}` | [Yes](citric.rest.RESTStatistics.overview) |
| `GET /rest/v1/statistics-glance/{survey_id}` | [Yes](citric.rest.RESTStatistics.glance) |
| `GET /rest/v1/statistics/{survey_id}` | [Yes](citric.rest.RESTStatistics.get) |
| `GET /rest/v1/statistics-date-values/{survey_id}` | [Yes](citric.rest.RESTStatistics.get_date_values) |
| `GET /rest/v1/version-info` | [Yes](citric.RESTClient.get_version_info) |
| `GET /rest/v1/survey-groups` | [Yes](citric.RESTClient.get_survey_groups) |
| `GET /rest/v1/survey-group-list` | [Yes](citric.RESTClient.get_survey_groups) |
| `GET /rest/v1/i18n/{lang}` | [Yes](citric.rest.RESTI18n.get) |
| `GET /rest/v1/i18n-refresh-languages/{lang}` | [Yes](citric.rest.RESTI18n.get_languages) |
| `POST /rest/v1/i18n-missing` | [Yes](citric.rest.RESTI18n.add_missing) |
| `GET /rest/v1/site-settings` | [Yes](citric.RESTClient.get_site_settings) |
| `GET /rest/v1/user` | [Yes](citric.rest.RESTUsers.list_) |
| `GET /rest/v1/user-detail/{user_id}` | [Yes](citric.rest.RESTUsers.get) |
| `GET /rest/v1/user-permissions` | [Yes](citric.rest.RESTUsers.get_permissions) |
| `GET /rest/v1/user-setting/{name}` | [Yes](citric.rest.RESTUsers.get_setting) |
| `POST /rest/v1/user-setting` | [Yes](citric.rest.RESTUsers.set_setting) |
