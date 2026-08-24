"""
RuledWDL Python Core Component Renderer (`ruledwdl`).

Pure, synchronous component rendering engine for Web Definition Language (WDL).
Zero runtime external dependencies. Replicates @ruledwdl/csr specification.
"""

from typing import Any, Dict, List, Optional
from .layers_parser import parse_layers, match_attr
from .element_builder import to_html, build_el
from .registry_compiler import (
    normalize_registry,
    normalize_registry_entry,
    compile_component_rules,
    compile_global_tokens,
)
from .token_expander import expand_scoped_vars, resolve_variable_value
from .data_resolver import resolve_path, resolve_str, resolve_all
from .wdl_dom_tree import WDLDomTree

__version__ = "0.3.3"
__author__ = "Pradeep Dabane <pradeep@ruledweb.com>"
__license__ = "AGPL-3.0-or-later"


def render(
    registry: Optional[Dict[str, Any]] = None,
    components: Optional[List[Dict[str, Any]]] = None,
    data: Optional[Dict[str, Any]] = None,
    opts: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Renders WDL component definitions (REGISTRY, COMPONENTS, DATA) into clean HTML markup.

    :param registry: REGISTRY object dictionary
    :param components: COMPONENTS list of component dictionaries
    :param data: DATA object dictionary
    :param opts: Optional transform hooks (transformData, transformText)
    :return: Compiled HTML string
    """
    registry = registry or {}
    components = components or []
    data = data or {}
    opts = opts or {}

    if callable(opts.get("transformData")):
        data = opts["transformData"](data)

    norm_res = normalize_registry(registry)
    normalized_registry = norm_res.get("normalizedRegistry", {})

    output_chunks = []
    for comp in components:
        if comp.get("_raw_html") is not None:
            output_chunks.append(str(comp["_raw_html"]))
            continue

        layers_expr = comp.get("layers", "div")
        attr_map = comp.get("attr", {})
        nodes = parse_layers(layers_expr)

        comp_html = "".join([
            to_html(node, attr_map, data, normalized_registry, opts)
            for node in nodes
        ])
        output_chunks.append(comp_html)

    return "".join(output_chunks)


__all__ = [
    "render",
    "parse_layers",
    "match_attr",
    "to_html",
    "build_el",
    "normalize_registry",
    "normalize_registry_entry",
    "compile_component_rules",
    "compile_global_tokens",
    "expand_scoped_vars",
    "resolve_variable_value",
    "resolve_path",
    "resolve_str",
    "resolve_all",
    "WDLDomTree",
    "__version__",
]
