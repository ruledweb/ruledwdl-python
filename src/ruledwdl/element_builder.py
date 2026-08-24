"""
Element builder module for AST nodes -> HTML string compilation.
Emits wdl-comp="{semantic_id}" attributes, data-wdl-index, handles void tags, and applies transformText hooks.
"""

from typing import Any, Callable, Dict, List, Optional, Set
from .data_resolver import resolve_all, resolve_path, resolve_str
from .layers_parser import match_attr
from .registry_compiler import normalize_registry_entry

VOID_TAGS: Set[str] = {
    "img", "br", "hr", "input", "link", "meta", "area",
    "base", "col", "embed", "param", "source", "track", "wbr"
}

RAW_TEXT_TAGS: Set[str] = {"script", "style"}
SKIP_ATTRS: Set[str] = {"alpine", "htmx", "attr-ref", "text", "class"}


def esc(val: Any) -> str:
    if val is None:
        return ""
    return (
        str(val)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_el(
    node: Dict[str, Any],
    attr: Dict[str, Any],
    data: Dict[str, Any],
    registry: Dict[str, Any],
    opts: Optional[Dict[str, Any]] = None,
) -> str:
    opts = opts or {}
    base: Dict[str, Any] = {}

    for c in node.get("classes", []):
        if c in registry:
            norm = normalize_registry_entry(registry[c])
            base.update(resolve_all(norm, data))

    matched = resolve_all(match_attr(node, attr), data)
    res = {**base, **matched}

    ref_key = resolve_str(res.get("attr-ref", ""), data)
    if ref_key and ref_key in registry:
        norm_ref = normalize_registry_entry(registry[ref_key])
        ref = resolve_all(norm_ref, data)
        res = {**ref, **matched}

    flat: Dict[str, Any] = {**res}
    if isinstance(res.get("alpine"), dict):
        flat.update(res["alpine"])
    if isinstance(res.get("htmx"), dict):
        flat.update(res["htmx"])

    if not flat.get("wdl-comp"):
        classes = node.get("classes", [])
        flat["wdl-comp"] = classes[0] if classes else node.get("tag", "div")

    if data and data.get("_index") is not None and flat.get("data-wdl-index") is None:
        flat["data-wdl-index"] = str(data["_index"])

    all_cls = []
    if base.get("class"):
        all_cls.extend(str(base["class"]).split())
    if flat.get("class"):
        all_cls.extend(str(flat["class"]).split())
    all_cls.extend(node.get("classes", []))

    # Unique class list preserving order
    uniq_cls = []
    for c in all_cls:
        if c and c not in uniq_cls:
            uniq_cls.append(c)

    attrs_str = ""
    if uniq_cls:
        attrs_str += ' class="' + " ".join(uniq_cls) + '"'

    node_id = node.get("id")
    if node_id:
        attrs_str += f' id="{node_id}"'

    for k, v in flat.items():
        if k in SKIP_ATTRS or v is None or v == "":
            continue
        attrs_str += f' {k}="{esc(v)}"'

    tag = node.get("tag", "div")
    if tag in VOID_TAGS:
        return f"<{tag}{attrs_str}>"

    txt = ""
    res_text = res.get("text")
    if res_text is not None and res_text != "":
        if tag in RAW_TEXT_TAGS:
            txt = str(res_text)
        elif callable(opts.get("transformText")):
            txt = opts["transformText"](str(res_text), node)
        else:
            txt = esc(res_text)

    children_html = "".join([
        to_html(c, attr, data, registry, opts)
        for c in node.get("children", [])
    ])

    return f"<{tag}{attrs_str}>{(children_html or txt)}</{tag}>"


def to_html(
    node: Dict[str, Any],
    attr: Dict[str, Any],
    data: Dict[str, Any],
    registry: Dict[str, Any],
    opts: Optional[Dict[str, Any]] = None,
) -> str:
    opts = opts or {}
    loop_key = node.get("loopKey")
    if loop_key:
        items = resolve_path(data, loop_key)
        if isinstance(items, (list, tuple)) and len(items) > 0:
            rendered_items = []
            for idx, item in enumerate(items):
                item_dict = item if isinstance(item, dict) else {"value": item}
                sub_data = {**data, **item_dict, "_index": idx}
                node_copy = {**node, "loopKey": None, "children": list(node.get("children", []))}
                rendered_items.append(build_el(node_copy, attr, sub_data, registry, opts))
            return "".join(rendered_items)
        return ""

    return build_el(node, attr, data, registry, opts)
