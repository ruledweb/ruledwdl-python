"""
Data resolver module for path-based variable interpolation (${path.to.var}).
"""

import re
from typing import Any, Dict, List, Union


def resolve_path(obj: Any, path: str) -> Any:
    if not path or obj is None:
        return ""
    keys = path.split(".")
    curr = obj
    for k in keys:
        if isinstance(curr, dict) and k in curr:
            curr = curr[k]
        elif isinstance(curr, (list, tuple)) and k.isdigit():
            idx = int(k)
            if 0 <= idx < len(curr):
                curr = curr[idx]
            else:
                return ""
        else:
            return ""
    return curr if curr is not None else ""


def resolve_str(val: Any, data: Dict[str, Any]) -> Any:
    if not isinstance(val, str):
        return val

    def replacer(match: re.Match) -> str:
        p = match.group(1)
        res = resolve_path(data, p)
        return str(res) if res is not None else ""

    return re.sub(r"\$\{([\w.]+)\}", replacer, val)


def resolve_all(obj: Any, data: Dict[str, Any]) -> Any:
    if obj is None:
        return None
    if callable(obj):
        return ""
    if isinstance(obj, str):
        return resolve_str(obj, data)
    if isinstance(obj, list):
        return [resolve_all(v, data) for v in obj]
    if isinstance(obj, dict):
        return {k: resolve_all(v, data) for k, v in obj.items()}
    return obj
