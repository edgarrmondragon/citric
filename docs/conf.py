# Copyright (c) 2026 Edgar Ramírez-Mondragón

"""Sphinx configuration."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

import citric

sys.path.append(str(Path("./_ext").resolve()))

if TYPE_CHECKING:
    from sphinx.application import Sphinx

# -- Project information ---------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = "citric"

author = "Edgar Ramírez Mondragón"
project_copyright = f"2020-2026, {author}"
version = citric.__version__
release = citric.__version__

# -- General configuration -------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

suppress_warnings = [
    "ref.python",  # https://github.com/sphinx-doc/sphinx/issues/14223
]

extensions = [
    # Built-in extensions
    "sphinx.ext.autodoc",
    "sphinx.ext.extlinks",
    "sphinx.ext.intersphinx",
    "sphinx.ext.linkcode",
    "sphinx.ext.napoleon",
    # Third-party extensions
    "autoapi.extension",
    "myst_parser",
    "sphinx_copybutton",
    "notfound.extension",
    "sphinx_llm.txt",
    "sphinx_reredirects",
    # Custom extensions
    "minlimesurvey",
]

source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}

nitpicky = True
nitpick_ignore = {
    ("py:class", "citric.objects._group.QuestionGroup"),
    ("py:class", "citric.objects._question.Question"),
    ("py:class", "citric.types.Result"),
    ("py:class", "Result"),
    ("py:class", "YesNo"),
    ("py:obj", "_FileMetadataBase"),
    ("py:class", "T"),
    ("py:obj", "T"),
}

# -- Options for internationalization --------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-internationalization

# -- Options for Math ------------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-math

# -- Options for HTML output -----------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_favicon: Final[str] = "static/pythons.svg"
html_theme = "furo"
html_static_path = ["static"]
html_theme_options = {
    "navigation_with_keys": True,
    "source_repository": "https://github.com/edgarrmondragon/citric/",
    "source_branch": "main",
    "source_directory": "docs/",
    "light_logo": "stacked-light.svg",
    "dark_logo": "stacked-dark.svg",
    "sidebar_hide_name": True,
}
html_title = "Citric - Python client for LimeSurvey"
html_short_title = "Citric"
html_extra_path = [
    "googled10b55fb460af091.html",
    "code.png",
]

# -- Options for Autodoc ---------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/extensions/autodoc.html#configuration

autodoc_typehints = "description"
autodoc_typehints_description_target = "documented"

# -- Options for extlinks --------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/extensions/extlinks.html

extlinks = {
    "rpc_method": (
        "https://api.limesurvey.org/classes/remotecontrol-handle.html#method_%s",
        "RPC method %s",
    ),
    "ls_manual": (
        "https://limesurvey.org/manual/%s",
        "%s",
    ),
}

# -- Options for intersphinx -----------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/extensions/intersphinx.html#configuration

intersphinx_mapping = {
    "httpx2": ("https://pydantic.dev/docs/httpx2/", None),
    "requests": ("https://requests.readthedocs.io/en/stable/", None),
    "requests-cache": ("https://requests-cache.readthedocs.io/en/stable/", None),
    "python": ("https://docs.python.org/3/", None),
    "typeguard": ("https://typeguard.readthedocs.io/en/latest/", None),
    "urllib3": ("https://urllib3.readthedocs.io/en/stable/", None),
}

# -- Options for linkcode --------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/extensions/linkcode.html#configuration


def linkcode_resolve(domain: str, info: dict) -> str | None:
    """Get URL to source code.

    Args:
        domain: Language domain the object is in.
        info: A dictionary with domain-specific keys.

    Returns:
        A URL.
    """
    if domain != "py":
        return None
    if not info["module"]:
        return None
    path = Path("src", *info["module"].split("."))
    if (Path(__file__).parent.parent / path).is_dir():
        path /= "__init__.py"
    else:
        path = path.with_suffix(".py")
    return f"https://github.com/edgarrmondragon/citric/blob/main/{path.as_posix()}"


# -- Options for Napoleon --------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/extensions/napoleon.html#configuration

# -- Options for AutoAPI ---------------------------------------------------------------
# https://sphinx-autoapi.readthedocs.io/en/latest/reference/config.html

autoapi_dirs = [
    Path("../src").resolve(),
]
autoapi_options = [
    "members",
    "undoc-members",
    "show-inheritance",
    "inherited-members",
    "show-module-summary",
    "special-members",
    "imported-members",
]
autoapi_root = "_api"

# -- Options for Myst ------------------------------------------------------------------
# https://myst-parser.readthedocs.io/en/latest/configuration.html

myst_enable_extensions = [
    "colon_fence",
]
myst_heading_anchors = 2

# -- Options for sphinx-llm ------------------------------------------------------------
# https://github.com/NVIDIA/sphinx-llm#configuration

llms_txt_suppress_unknown_node_warnings = ["abbreviation", "meta"]

# -- Options for sphinx-reredirects ----------------------------------------------------

redirects = {
    "how-to.html": "guide/cookbook.html",
}


# Keys that newer LimeSurvey versions no longer return. They are kept in the types
# for older servers, but not documented.
REMOVED_MEMBERS = {
    # LimeSurvey 7.15.0 only returns the public owner fields in survey details
    # TODO(edgarrmondragon): Remove these entries along with the fields in
    # citric.types.rest.RESTSurveyOwner
    # https://github.com/LimeSurvey/LimeSurvey/blob/5e681943ae3202d8a87172b422697d230d87b0fb/application/libraries/Api/Command/V1/Transformer/Output/TransformerOutputSurveyDetail.php#L242-L248
    f"citric.types.rest.RESTSurveyOwner.{key}"
    for key in (
        "parentId",
        "lang",
        "htmlEditorMode",
        "templateEditorMode",
        "questionSelectorMode",
        "dateFormat",
        "lastLogin",
        "created",
        "modified",
        "userStatus",
    )
} | {
    # LimeSurvey 7.12.0 only returns the path and preview URL of uploaded images
    "citric.types.rest.RESTSurveyImage.fileUrl",
    "citric.types.rest.RESTSurveyImage.previewPath",
    "citric.types.rest.RESTSurveyImageUploadResult.allFilesInDir",
}


# ruff: disable[unused-function-parameter]
def skip_member_filter(
    app: Sphinx,
    what: str,
    name: str,
    obj: Any,  # ruff: ignore[any-type]
    skip: bool,  # ruff: ignore[boolean-annotated-positional-parameter]
    options: Any,  # ruff: ignore[any-type]
) -> bool | None:
    """Filter autoapi members.

    Args:
        app: Sphinx application object.
        what: The type of the object which the docstring belongs to.
        name: The fully qualified name of the object.
        obj: The object itself.
        skip: Whether AutoAPI will skip this member if the handler does not override
            the decision.
        options: The options given to the directive.

    Returns:
        Whether to skip the member.
    """
    # Re-exported from citric.types.rest, where they are documented
    if name.startswith("citric.types.REST"):
        skip = True
    if name in {"citric.client", "citric.rest.RESTClient"} or name in REMOVED_MEMBERS:
        skip = True
    return skip


# ruff: enable[unused-function-parameter]


def setup(sphinx: Sphinx) -> None:
    """Setup function.

    Args:
        sphinx: Sphinx application object.
    """
    sphinx.connect("autoapi-skip-member", skip_member_filter)
