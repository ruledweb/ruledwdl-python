"""
Layers parser for WDL expressions.
Parses Emmet-like layer string syntax (tag.semantic_id, >, +, <, <*N, <@N, *repeat, *loopKey)
into AST node dictionaries.
"""

import re
from typing import Any, Dict, List, Union
from .wdl_dom_tree import WDLDomTree


def parse_layers(raw: Any) -> List[Dict[str, Any]]:
    if isinstance(raw, WDLDomTree):
        return parse_layers(raw.to_string())
    if isinstance(raw, list):
        return parse_layers(WDLDomTree.from_input(raw).to_string())

    raw_str = str(raw)
    cleaned_str = re.sub(r"[()]", "", raw_str)

    bad = re.search(r"[{}[\]^]", cleaned_str)
    if bad:
        ch = bad.group(0)
        if ch in ("{", "}"):
            hint = "Inline text `{...}` is not supported. Reference DATA with ${key} or set text via attr object."
        elif ch in ("[", "]"):
            hint = "Inline attributes `[name=value]` are not supported. Put attributes in attr object."
        else:
            hint = "Climb-up `^` is not supported. Use `<` for de-indentation / subset instead."
        raise ValueError(f'parse_layers: unsupported character "{ch}" in "{cleaned_str}". {hint}')

    root = {"tag": "__root__", "classes": [], "children": []}
    stack = [root]

    def top() -> Dict[str, Any]:
        return stack[-1]

    i = 0
    length = len(cleaned_str)

    def parse_element_token() -> Dict[str, Any]:
        nonlocal i
        is_component = False
        if i < length and cleaned_str[i] == "@":
            is_component = True
            i += 1

        tag = ""
        while i < length and re.match(r"[a-zA-Z0-9_-]", cleaned_str[i]):
            tag += cleaned_str[i]
            i += 1

        id_match = re.search(r"#([\w-]+)", tag)
        elem_id = id_match.group(1) if id_match else None

        classes = []
        while i < length and cleaned_str[i] == ".":
            if len(classes) >= 1:
                err_token = ("@" if is_component else "") + tag + "." + classes[0] + "."
                i += 1
                while i < length and re.match(r"[a-zA-Z0-9_-]", cleaned_str[i]):
                    err_token += cleaned_str[i]
                    i += 1
                raise ValueError(
                    f'parse_layers: Multiple dot selectors in "{err_token}" are not allowed. '
                    f'WDL Layers strictly enforce one semantic_id per element (e.g. "tag.semantic_id"). '
                    f'For additional CSS classes, use REGISTRY tokens or the attr object (e.g. attr[".{classes[0]}"].class).'
                )
            i += 1
            cls = ""
            while i < length and re.match(r"[a-zA-Z0-9_-]", cleaned_str[i]):
                cls += cleaned_str[i]
                i += 1
            if cls:
                classes.append(cls)

        repeat = 1
        loop_key = None
        if i < length and cleaned_str[i] == "*":
            i += 1
            mult = ""
            while i < length and re.match(r"[a-zA-Z0-9_.]", cleaned_str[i]):
                mult += cleaned_str[i]
                i += 1
            if mult.isdigit():
                repeat = int(mult)
            elif mult:
                loop_key = mult

        node: Dict[str, Any] = {
            "tag": ("@" if is_component else "") + (tag or "div"),
            "classes": classes,
            "children": [],
        }
        if elem_id:
            node["id"] = elem_id
        if loop_key:
            node["loopKey"] = loop_key
        if repeat > 1:
            node["repeat"] = repeat

        return node

    while i < length:
        ch = cleaned_str[i]
        if ch == ">":
            parent = top()
            if parent["children"]:
                last = parent["children"][-1]
                stack.append(last)
            i += 1
        elif ch == "+":
            i += 1
        elif ch == "<":
            i += 1
            if i < length and cleaned_str[i] == "*":
                i += 1
                num_str = ""
                while i < length and cleaned_str[i].isdigit():
                    num_str += cleaned_str[i]
                    i += 1
                count = int(num_str) if num_str else 1
                for _ in range(count):
                    if len(stack) > 1:
                        stack.pop()
            elif i < length and cleaned_str[i] == "@":
                i += 1
                num_str = ""
                while i < length and cleaned_str[i].isdigit():
                    num_str += cleaned_str[i]
                    i += 1
                target_depth = int(num_str) if num_str else 0
                target_stack_len = target_depth + 1
                while len(stack) > target_stack_len and len(stack) > 1:
                    stack.pop()
            else:
                count = 1
                while i < length and cleaned_str[i] == "<":
                    count += 1
                    i += 1
                for _ in range(count):
                    if len(stack) > 1:
                        stack.pop()
        elif ch.isspace():
            i += 1
        else:
            el = parse_element_token()
            top()["children"].append(el)

    return root["children"]


def match_attr(node: Dict[str, Any], attr: Dict[str, Any]) -> Dict[str, Any]:
    for c in node.get("classes", []):
        dot_key = "." + c
        if dot_key in attr:
            return attr[dot_key]
    tag = node.get("tag", "div")
    return attr.get(tag, {})
