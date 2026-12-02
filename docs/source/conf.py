import datetime
import os
import pathlib
import sys
from importlib.metadata import version as _version

from packaging.version import Version

_root = pathlib.Path(__file__).parents[2]
sys.path.insert(0, (_root / "src").resolve().as_posix())
sys.path.insert(0, (pathlib.Path(__file__).parent / "_ext").resolve().as_posix())

project = "Probe Station"
author = "Sergey Ilyev"
copyright = f"{datetime.datetime.now().year}, {author}"
release = _version("probe-station")
_package_version = Version(release)
_release_tag = None if _package_version.is_devrelease else f"v{_package_version.public}"
_docs_version = _package_version.public if _release_tag else "development"
html_title = f"{project} {_docs_version}"

_repository_url = "https://github.com/mipt-srf/probe-station"
_install_url = f"git+{_repository_url}.git"
_clone_command = "git clone"
if _release_tag:
    _install_url += f"@{_release_tag}"
    _clone_command += f" --branch {_release_tag}"

rst_prolog = f"""
.. |name| replace:: {project}
.. |install-url| replace:: {_install_url}
.. |clone-command| replace:: {_clone_command} {_repository_url}
"""

extensions = [
    "sphinx.ext.autodoc",  # generate documentation from docstrings
    "sphinx.ext.intersphinx",  # link to other projects' documentation
    "sphinx.ext.doctest",  # test snippets in the documentation
    "sphinx.ext.autosummary",  # create summaries for modules
    "sphinx.ext.viewcode",  # add links to source code
    "sphinx_copybutton",  # add copy buttons to code blocks
    "sphinx_autodoc_typehints",  #  move typehints to descriptions
    "sphinx_design",  # add tab elements
    "sphinx_codeautolink",  # add intersphinx links in code blocks
    "sphinx.ext.autosectionlabel",  # add automatic labels for sections to use in :ref:
    "jupyter_sphinx",  # add executed inline code cells
    "api_docs",  # local extension: API markup and public type references
    "filetree",  # local extension: source tree rendered from the filesystem
    # "nbsphinx",
]

filetree_root = str(_root)
filetree_base_url = _repository_url
filetree_ref = os.environ.get("READTHEDOCS_GIT_COMMIT_HASH", _release_tag or "master")

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "numpy": ("https://numpy.org/doc/stable/", None),
    "scipy": ("https://docs.scipy.org/doc/scipy/", None),
    "matplotlib": ("https://matplotlib.org/stable/", None),
    "pandas": ("https://pandas.pydata.org/docs/", None),
    "pymeasure": ("https://pymeasure.readthedocs.io/en/latest/", None),
    "pyvisa": ("https://pyvisa.readthedocs.io/en/stable/", None),
}

copybutton_exclude = ".linenos, .gp"  # to exclude prompts ($, >>>, etc.) from copied code
copybutton_prompt_text = " "  # to remove space in (.venv) $

typehints_use_rtype = False
typehints_defaults = "comma"

autosectionlabel_prefix_document = True

jupyter_execute_kwargs = {
    "cwd": str(pathlib.Path(__file__).parent),  # kernel cwd = docs/source
}

templates_path = ["_templates"]
html_static_path = ["_static"]
html_css_files = ["custom.css"]  # theme-aware restyling of jupyter-sphinx cells
exclude_patterns = []

default_role = "any"
trim_footnote_reference_space = True
html_favicon = "https://estore.oxinst.com/INTERSHOP/static/WFS/Oxinst-US-Site/-/Oxinst/en_US/Category%20Images/Modes%20icons/piezoresponse-force-microscopy-pfm-afm-mode-icon-300x300.png"
html_last_updated_fmt = ""
html_show_sphinx = False
todo_include_todos = False

html_theme = "furo"
