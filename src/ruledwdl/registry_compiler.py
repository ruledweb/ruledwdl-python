"""
Registry compiler module for Schema V2.0/V2.1 Scoped CSS rules (@scope), token inheritance (uses), and registry normalization.
"""

import re
from typing import Any, Dict, List, Set, Tuple, Union, Optional
from .token_expander import expand_scoped_vars, resolve_variable_value


def expand_css_value(
    val: Any, local_vars: Optional[Dict[str, Any]] = None, global_tokens: Optional[Dict[str, Any]] = None
) -> str:
    if not isinstance(val, str):
        return str(val if val is not None else "")

    result = val

    # Replace $_{local-var}
    def local_repl(match: re.Match) -> str:
        var_name = match.group(1)
        res = resolve_variable_value(var_name, local_vars, global_tokens)
        return res if res is not None else match.group(0)

    result = re.sub(r"\$_{([a-zA-Z0-9_-]+)}", local_repl, result)

    # Replace ${global-token}
    def global_repl(match: re.Match) -> str:
        token_name = match.group(1)
        return f"var(--{token_name})"

    result = re.sub(r"\$\{([a-zA-Z0-9_-]+)\}", global_repl, result)

    return result


def compile_component_rules(
    key: str, entry: Optional[Dict[str, Any]] = None, global_tokens: Optional[Dict[str, Any]] = None, tag: str = "div"
) -> str:
    if not entry or not isinstance(entry, dict):
        return ""

    local_vars = entry.get("vars", {})
    root_body: List[str] = []
    nested_body: List[str] = []

    # 1. Process flat rules array
    rules = entry.get("rules")
    if isinstance(rules, list):
        for rule in rules:
            if not isinstance(rule, dict) or not isinstance(rule.get("css"), dict):
                continue
            decls = "".join([
                f"{p}:{expand_css_value(v, local_vars, global_tokens)};"
                for p, v in rule["css"].items()
            ])
            sel = rule.get("selector") or ":scope"
            media = rule.get("media")
            if sel == ":scope" and not media:
                root_body.append(decls)
            elif media:
                nested_body.append(f"@media {media}{{{sel}{{{decls}}}}}")
            else:
                nested_body.append(f"{sel}{{{decls}}}")

    # 2. Process variant CSS rule maps
    variants = entry.get("variants")
    if isinstance(variants, dict):
        for v_name, v_def in variants.items():
            if isinstance(v_def, dict) and isinstance(v_def.get("css"), dict):
                decls = "".join([
                    f"{p}:{expand_css_value(v, local_vars, global_tokens)};"
                    for p, v in v_def["css"].items()
                ])
                nested_body.append(f':scope[data-variant="{v_name}"]{{{decls}}}')

    if not root_body and not nested_body:
        return ""

    body_str = "".join(root_body) + "".join(nested_body)
    return f"@scope ({tag}.{key}){{:scope{{{body_str}}}}}"


def compile_global_tokens(tokens_vars: Optional[Dict[str, Any]] = None) -> str:
    if not tokens_vars or not isinstance(tokens_vars, dict):
        return ""
    rules = []
    for k, v in tokens_vars.items():
        if v is not None and v != "":
            rules.append(f"  --{k}: {v};")
    if not rules:
        return ""
    return ":root {\n" + "\n".join(rules) + "\n}"


def resolve_token_inheritance(
    key: str, registry: Dict[str, Any], visited: Optional[Set[str]] = None
) -> Dict[str, Any]:
    visited = visited if visited is not None else set()
    raw = registry.get(key)
    if not raw or not isinstance(raw, dict):
        return raw or {}
    if key in visited:
        return dict(raw)
    visited.add(key)

    uses = raw.get("uses")
    if not isinstance(uses, list) or not uses:
        return dict(raw)

    merged: Dict[str, Any] = {
        "vars": {},
        "base": "",
        "variants": {},
        "states": {},
        "breakpoints": {},
        "containers": {},
        "scopes": {},
        "rules": [],
    }

    for parent_key in uses:
        parent_resolved = resolve_token_inheritance(parent_key, registry, visited)
        if parent_resolved and isinstance(parent_resolved, dict):
            merged["vars"].update(parent_resolved.get("vars", {}))
            base_parts = [merged["base"], parent_resolved.get("base", "")]
            merged["base"] = " ".join([b for b in base_parts if b]).strip()
            merged["variants"].update(parent_resolved.get("variants", {}))
            merged["states"].update(parent_resolved.get("states", {}))
            merged["breakpoints"].update(parent_resolved.get("breakpoints", {}))
            merged["containers"].update(parent_resolved.get("containers", {}))
            merged["scopes"].update(parent_resolved.get("scopes", {}))
            merged["rules"].extend(parent_resolved.get("rules", []))

    # Merge child entry on top of inherited parent
    res = dict(merged)
    res.update(raw)
    res["vars"] = {**merged["vars"], **raw.get("vars", {})}
    child_base_parts = [merged["base"], raw.get("base", "")]
    res["base"] = " ".join([b for b in child_base_parts if b]).strip()
    res["variants"] = {**merged["variants"], **raw.get("variants", {})}
    res["states"] = {**merged["states"], **raw.get("states", {})}
    res["breakpoints"] = {**merged["breakpoints"], **raw.get("breakpoints", {})}
    res["containers"] = {**merged["containers"], **raw.get("containers", {})}
    res["scopes"] = {**merged["scopes"], **raw.get("scopes", {})}
    res["rules"] = merged["rules"] + raw.get("rules", [])
    return res


def normalize_registry_entry(entry: Any, global_tokens: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if not entry:
        return {}

    # Case 1: Legacy v1.0 String (e.g. "p-4 bg-white")
    if isinstance(entry, str):
        return {"class": entry}

    if not isinstance(entry, dict):
        return {}

    # Case 2: Detect V2.0 / V2.1 Structured Entry
    v2_keys = {"base", "variants", "states", "breakpoints", "containers", "scopes", "uses", "vars", "rules"}
    is_v2 = any(k in entry for k in v2_keys)

    # Case 3: Legacy v1.0 Flat Attribute Object
    if not is_v2:
        return dict(entry)

    # Case 4: V2.0 / V2.1 Structured Entry Compilation
    local_vars = entry.get("vars", {})
    classes: List[str] = []

    if entry.get("base"):
        classes.append(expand_scoped_vars(entry["base"], local_vars, global_tokens))

    active_variant = entry.get("defaultVariant")
    variants = entry.get("variants")
    if isinstance(variants, dict):
        variant_names = list(variants.keys())
        if not active_variant and variant_names:
            active_variant = variant_names[0]
        if active_variant and active_variant in variants:
            v_val = variants[active_variant]
            if isinstance(v_val, str):
                classes.append(expand_scoped_vars(v_val, local_vars, global_tokens))

    for field_name in ("states", "breakpoints", "containers"):
        obj = entry.get(field_name)
        if isinstance(obj, dict):
            for state_key, cls in obj.items():
                if isinstance(cls, str) and cls:
                    expanded = expand_scoped_vars(cls, local_vars, global_tokens)
                    formatted_parts = [
                        c if ":" in c else f"{state_key}:{c}"
                        for c in expanded.split()
                    ]
                    classes.append(" ".join(formatted_parts))

    final_class = " ".join([c for c in classes if c]).strip()

    skip_v2_keys = {"base", "variants", "defaultVariant", "states", "breakpoints", "containers", "scopes", "uses", "vars", "rules"}
    extra_attrs = {k: v for k, v in entry.items() if k not in skip_v2_keys}

    if active_variant and "data-variant" not in extra_attrs:
        extra_attrs["data-variant"] = active_variant

    return {
        "class": final_class,
        **extra_attrs
    }


def normalize_registry(raw_registry: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if not raw_registry or not isinstance(raw_registry, dict):
        return {"normalizedRegistry": {}, "themeCss": "", "componentCss": ""}

    tokens_dict = raw_registry.get("__tokens__")
    global_tokens = tokens_dict.get("vars", {}) if isinstance(tokens_dict, dict) else {}
    theme_css = compile_global_tokens(global_tokens)

    normalized_registry: Dict[str, Any] = {}
    component_css_rules: List[str] = []

    for key in raw_registry:
        if key in ("__tokens__", "$version"):
            continue
        resolved_entry = resolve_token_inheritance(key, raw_registry)
        normalized_registry[key] = normalize_registry_entry(resolved_entry, global_tokens)

        comp_css = compile_component_rules(key, resolved_entry, global_tokens)
        if comp_css:
            component_css_rules.append(comp_css)

    component_css = "\n".join(component_css_rules)

    return {
        "normalizedRegistry": normalized_registry,
        "themeCss": theme_css,
        "componentCss": component_css,
    }
