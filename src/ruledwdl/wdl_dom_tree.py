"""
WDL Layer State Machine & DOM Tree engine.
Maintains an ordered state list of 5-element tuples: [depth, operator, tag, semantic_id, repeator].
Enforces strict WDL rules: single semantic_id per node (no .class1.class2) and allowed WDL operators.
"""

import re
from typing import Any, List, Tuple, Union, Optional

ALLOWED_OPS = {"", ">", "+", "<"}


def validate_operator(op: Any) -> str:
    """Validates a WDL operator string. Supports "", ">", "+", "<", "<*N", "<@N"."""
    if op is None or op == "":
        return ""
    str_op = str(op).strip()
    if str_op in ALLOWED_OPS:
        return str_op
    if re.match(r"^<\*\d+$", str_op):  # <*N repeater
        return str_op
    if re.match(r"^<@\d+$", str_op):  # <@N depth reference
        return str_op
    raise ValueError(
        f'WDLDomTree: Invalid operator "{op}". Allowed operators are: "", ">", "+", "<", "<*N", "<@N".'
    )


def validate_semantic_id(sem: Any) -> str:
    """Strictly enforces 1 semantic_id per node (forbids multiple dot selectors like class1.class2)."""
    if not sem:
        return ""
    str_sem = str(sem).strip().lstrip(".")
    if "." in str_sem:
        raise ValueError(
            f'WDLDomTree: Multiple dot selectors in "{sem}" are not allowed. '
            f"WDL Layers strictly enforce one semantic_id per node (no .class1.class2)."
        )
    return str_sem


def parse_string_token_to_tuple(token_str: str) -> List[Any]:
    """Parses a single WDL string token (e.g. "> div.container*3" or "<@1 a.forgot") into a 5-element tuple."""
    if not token_str or not isinstance(token_str, str):
        return [0, "", "div", "", None]

    s = token_str.strip()
    op = ""

    if s.startswith("<*"):
        m = re.match(r"^<\*\d+", s)
        if m:
            op = m.group(0)
            s = s[len(op):].strip()
    elif s.startswith("<@"):
        m = re.match(r"^<@\d+", s)
        if m:
            op = m.group(0)
            s = s[len(op):].strip()
    elif s.startswith(">"):
        op = ">"
        s = s[1:].strip()
    elif s.startswith("+"):
        op = "+"
        s = s[1:].strip()
    elif s.startswith("<"):
        count = 0
        while s.startswith("<"):
            count += 1
            s = s[1:]
        op = f"<*{count}" if count > 1 else "<"
        s = s.strip()

    validate_operator(op)

    rep = None
    mult_idx = s.find("*")
    if mult_idx != -1:
        rep = s[mult_idx + 1:]
        s = s[:mult_idx]

    tag = "div"
    sem = ""

    if "." in s:
        parts = s.split(".")
        if len(parts) > 2:
            raise ValueError(
                f'WDLDomTree: Multiple dot selectors in "{token_str}" are not allowed. '
                f"WDL Layers strictly enforce one semantic_id per node (no .class1.class2)."
            )
        tag = parts[0] or "div"
        sem = validate_semantic_id(parts[1])
    else:
        tag = s or "div"

    return [0, op, tag.lower(), sem, rep]


def normalize_tuple(entry: Any) -> List[Any]:
    """Normalizes a layer entry into a validated 5-element tuple [depth, operator, tag, semantic_id, repeator]."""
    if isinstance(entry, (list, tuple)):
        if len(entry) > 0 and isinstance(entry[0], int):
            depth = max(0, int(entry[0]))
            op = validate_operator(entry[1] if len(entry) > 1 else "")
            tag = str(entry[2] if len(entry) > 2 else "div").lower()
            sem = validate_semantic_id(entry[3] if len(entry) > 3 else "")
            rep = str(entry[4]) if len(entry) > 4 and entry[4] else None
        else:
            depth = 0
            op = validate_operator(entry[0] if len(entry) > 0 else "")
            tag = str(entry[1] if len(entry) > 1 else "div").lower()
            sem = validate_semantic_id(entry[2] if len(entry) > 2 else "")
            rep = str(entry[3]) if len(entry) > 3 and entry[3] else None
        return [depth, op, tag, sem, rep]

    if isinstance(entry, dict):
        depth = max(0, int(entry.get("depth", 0)))
        op = validate_operator(entry.get("op") or entry.get("operator") or "")
        tag = str(entry.get("tag") or entry.get("node") or "div").lower()
        sem = validate_semantic_id(entry.get("semantic_id") or entry.get("class") or "")
        rep = entry.get("repeator") or entry.get("loopKey")
        return [depth, op, tag, sem, str(rep) if rep else None]

    if isinstance(entry, str):
        return parse_string_token_to_tuple(entry)

    return [0, "", "div", "", None]


class WDLDomTree:
    """Layer State Machine for WDL Layer trees."""

    def __init__(self, input_data: Any = None):
        self.state: List[List[Any]] = []
        if input_data is not None:
            self.load(input_data)

    @classmethod
    def from_input(cls, input_data: Any) -> "WDLDomTree":
        return cls(input_data)

    def load(self, input_data: Any) -> "WDLDomTree":
        if not input_data:
            self.state = []
            return self

        if isinstance(input_data, WDLDomTree):
            self.state = input_data.to_tuples()
            return self

        if isinstance(input_data, (list, tuple)):
            self.state = [normalize_tuple(item) for item in input_data]
            return self

        if isinstance(input_data, str):
            tokens = [t for t in input_data.strip().split() if t]
            self.state = [parse_string_token_to_tuple(t) for t in tokens]
            return self

        return self

    def __len__(self) -> int:
        return len(self.state)

    @property
    def length(self) -> int:
        return len(self.state)

    def get_at(self, index: int) -> Optional[List[Any]]:
        if 0 <= index < len(self.state):
            return list(self.state[index])
        return None

    def find_index_by_class(self, semantic_id: str) -> int:
        target = validate_semantic_id(semantic_id)
        for idx, tuple_item in enumerate(self.state):
            if tuple_item[3] == target:
                return idx
        return -1

    def find_index_by_tag(self, tag: str) -> int:
        target = str(tag).lower()
        for idx, tuple_item in enumerate(self.state):
            if tuple_item[2] == target:
                return idx
        return -1

    def append(
        self, depth: int, operator: str, tag: str, semantic_id: str, repeator: Optional[str] = None
    ) -> "WDLDomTree":
        tuple_item = [
            max(0, int(depth)),
            validate_operator(operator),
            str(tag or "div").lower(),
            validate_semantic_id(semantic_id),
            str(repeator) if repeator else None,
        ]
        self.state.append(tuple_item)
        return self

    def insert_at(self, index: int, entry: Any) -> "WDLDomTree":
        tuple_item = normalize_tuple(entry)
        safe_idx = max(0, min(index, len(self.state)))
        self.state.insert(safe_idx, tuple_item)
        return self

    def remove_at(self, index: int) -> "WDLDomTree":
        if 0 <= index < len(self.state):
            self.state.pop(index)
        return self

    def reorder(self, from_index: int, to_index: int) -> "WDLDomTree":
        if 0 <= from_index < len(self.state):
            moved = self.state.pop(from_index)
            safe_target = max(0, min(to_index, len(self.state)))
            self.state.insert(safe_target, moved)
        return self

    def wrap(self, target_index: int, wrapper_tag: str, wrapper_semantic_id: str) -> "WDLDomTree":
        if not (0 <= target_index < len(self.state)):
            return self

        target = self.state[target_index]
        parent_depth = target[0]

        wrapper = [
            parent_depth,
            target[1] or "+",
            str(wrapperTag if (wrapperTag := wrapper_tag) else "div").lower(),
            validate_semantic_id(wrapper_semantic_id),
            None,
        ]
        this_wrapper = [
            parent_depth,
            target[1] or "+",
            str(wrapper_tag or "div").lower(),
            validate_semantic_id(wrapper_semantic_id),
            None,
        ]
        self.state.insert(target_index, this_wrapper)

        # Indent target node as child of wrapper
        self.state[target_index + 1][0] = parent_depth + 1
        self.state[target_index + 1][1] = ">"
        return self

    def to_tuples(self) -> List[List[Any]]:
        return [list(t) for t in self.state]

    def to_string(self) -> str:
        tokens = []
        for t in self.state:
            op = f"{t[1]} " if t[1] else ""
            tag = t[2] or "div"
            sem = f".{t[3]}" if t[3] else ""
            rep = ""
            if t[4]:
                rep = t[4] if str(t[4]).startswith("*") else f"*{t[4]}"
            tokens.append(f"{op}{tag}{sem}{rep}")
        return " ".join(tokens)

    def __str__(self) -> str:
        return self.to_string()
