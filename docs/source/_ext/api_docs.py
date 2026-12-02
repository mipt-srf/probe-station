"""Normalize API markup brought in from dependency docstrings and type hints."""

import re

from sphinx.ext.intersphinx import resolve_reference_detect_inventory
from sphinx.ext.napoleon.docstring import GoogleDocstring

_TYPE_REFERENCES = {
    "pathlib._local.Path": ("class", "pathlib.Path"),
    "pandas.core.frame.DataFrame": ("class", "pandas.DataFrame"),
    "pandas.core.series.Series": ("class", "pandas.Series"),
    "numpy.float64": ("attr", "numpy.float64"),
}

_B1500_INHERITED_DOCSTRINGS = {
    "add_vector_to_wgfmu_pattern",
    "add_vectors_to_wgfmu_pattern",
    "clear_wgfmu",
    "read",
    "set_wgfmu_measure_event",
    "write",
}

_INLINE_IDENTIFIER = re.compile(r"(?<![:`\w])`([A-Za-z_]\w*)`(?![`_])")


def resolve_public_type(_app, env, node, contnode):
    target = _TYPE_REFERENCES.get(node["reftarget"])
    if node.get("refdomain") == "py" and node.get("reftype") == "class" and target is not None:
        public_ref = node.copy()
        public_ref["reftype"], public_ref["reftarget"] = target
        return resolve_reference_detect_inventory(env, public_ref, contnode)
    return None


def format_b1500_docstring(_app, _what, name, _obj, _options, lines):
    owner, _, method = name.rpartition(".")
    if owner != "probe_station.measurements.b1500.B1500" or method not in _B1500_INHERITED_DOCSTRINGS:
        return

    lines[:] = [_INLINE_IDENTIFIER.sub(r"``\1``", line) for line in lines]
    if method == "set_wgfmu_measure_event":
        lines[:] = [line.replace("``average``=0", "``average=0``") for line in lines]
        lines[:] = GoogleDocstring(lines).lines()


def setup(app):
    app.connect("missing-reference", resolve_public_type)
    app.connect("autodoc-process-docstring", format_b1500_docstring, priority=400)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
