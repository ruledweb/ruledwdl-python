"""
Token expander module for prefix-$_{scoped-var} placeholder syntax resolution into Tailwind arbitrary utility classes.
"""

import re
from typing import Any, Dict, Optional


def resolve_variable_value(
    var_name: str, local_vars: Optional[Dict[str, Any]] = None, global_vars: Optional[Dict[str, Any]] = None
) -> Optional[str]:
    local_vars = local_vars or {}
    global_vars = global_vars or {}

    val = local_vars.get(var_name)

    if val is None:
        val = global_vars.get(var_name)
        if val is not None:
            return f"var(--{var_name})"
        return None

    if isinstance(val, str) and val.startswith("${") and val.endswith("}"):
        user_token_key = val[2:-1].strip()
        return f"var(--{user_token_key})"

    return str(val)


def expand_scoped_vars(
    class_string: Any, local_vars: Optional[Dict[str, Any]] = None, global_vars: Optional[Dict[str, Any]] = None
) -> str:
    if not class_string or not isinstance(class_string, str):
        return ""
    if "$_{" not in class_string:
        return class_string

    regex = re.compile(r"([a-zA-Z0-9_@:-]+-)?\$_{([a-zA-Z0-9_-]+)}")

    def replacer(match: re.Match) -> str:
        prefix = match.group(1) or ""
        var_name = match.group(2)
        resolved = resolve_variable_value(var_name, local_vars, global_vars)
        if resolved is None:
            return match.group(0)

        if prefix:
            return f"{prefix}[{resolved}]"
        return resolved

    return regex.sub(replacer, class_string)
