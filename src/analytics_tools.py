"""Member 1 - L4 capability: allowlisted, read-only analytics tools.

The orchestrator (Member 2) never lets the LLM/rules touch pandas directly.
It can only call `execute_tool(df, tool_name, args, filters)` and every call is
validated against the allowlists below. Nothing here can write, delete or run
arbitrary code: no eval/exec, no file or network access.

Contract returned to callers (always a dict, never raises for user mistakes):
    {"ok": True,  "tool": str, "args": dict, "filters": dict,
     "rows": [ {col: value, ...}, ... ], "explanation": str}
    {"ok": False, "tool": str, "error": str, "hint": str}
"""
from typing import Any, Dict, List, Optional

import pandas as pd

# ----- Allowlists (the security boundary) ---------------------------------
ALLOWED_METRICS = ["Sales", "Profit", "Quantity", "Discount"]
ALLOWED_GROUP_BY = ["Region", "State", "City", "Category", "Sub-Category",
                    "Segment", "Ship Mode", "Year", "Month"]
ALLOWED_FILTERS = ["Region", "State", "City", "Category", "Sub-Category",
                   "Segment", "Ship Mode", "Year"]
ALLOWED_AGGS = ["sum", "mean", "count", "max", "min"]
MAX_ROWS = 50


class ToolError(Exception):
    """Raised internally for invalid user/tool input; converted to a result dict."""

    def __init__(self, message: str, hint: str = ""):
        super().__init__(message)
        self.hint = hint


# ----- Validation helpers --------------------------------------------------
def _match_choice(value: Any, allowed: List[str], what: str) -> str:
    """Case-insensitive match of `value` against `allowed`, else ToolError."""
    for item in allowed:
        if str(value).strip().lower() == item.lower():
            return item
    raise ToolError("Unsupported {}: '{}'".format(what, value),
                    "Allowed {}: {}".format(what, ", ".join(allowed)))


def validate_filters(df: pd.DataFrame, filters: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Normalise filters to {column: canonical value} and verify values exist."""
    clean = {}  # type: Dict[str, Any]
    for col, val in (filters or {}).items():
        col = _match_choice(col, ALLOWED_FILTERS, "filter column")
        if col == "Year":
            try:
                val = int(val)
            except (TypeError, ValueError):
                raise ToolError("Year must be a number, got '{}'".format(val))
            if val not in set(df["Year"].unique()):
                raise ToolError("No data for year {}".format(val),
                                "Years available: {}".format(sorted(int(y) for y in df["Year"].unique())))
        else:
            known = sorted(df[col].dropna().unique())
            val = _match_choice(val, known, "{} value".format(col)) if len(known) <= 60 else val
            if val not in known:
                raise ToolError("No {} named '{}'".format(col, val))
        clean[col] = val
    return clean


def apply_filters(df: pd.DataFrame, filters: Dict[str, Any]) -> pd.DataFrame:
    out = df
    for col, val in filters.items():
        out = out[out[col] == val]
    return out


def _check_n(n: Any) -> int:
    try:
        n = int(n)
    except (TypeError, ValueError):
        raise ToolError("n must be a whole number, got '{}'".format(n))
    if not 1 <= n <= MAX_ROWS:
        raise ToolError("n must be between 1 and {}".format(MAX_ROWS))
    return n


def _rows(frame: pd.DataFrame) -> List[Dict[str, Any]]:
    frame = frame.copy()
    for c in frame.columns:
        if pd.api.types.is_float_dtype(frame[c]):
            frame[c] = frame[c].round(2)
    return frame.to_dict(orient="records")


def _describe_filters(filters: Dict[str, Any]) -> str:
    return ", ".join("{}={}".format(k, v) for k, v in filters.items()) or "all data"


# ----- The tools ------------------------------------------------------------
def tool_describe_dataset(df, args, filters):
    cols = ALLOWED_GROUP_BY + ALLOWED_METRICS
    return ([{"rows_in_scope": int(len(df)), "metrics": ", ".join(ALLOWED_METRICS),
              "group_by_options": ", ".join(ALLOWED_GROUP_BY),
              "years": ", ".join(str(int(y)) for y in sorted(df["Year"].unique()))}],
            "Dataset has {} rows in scope ({}). I can analyse {} grouped by {}.".format(
                len(df), _describe_filters(filters), "/".join(ALLOWED_METRICS), "/".join(ALLOWED_GROUP_BY)))


def tool_total_metric(df, args, filters):
    metric = _match_choice(args.get("metric", "Sales"), ALLOWED_METRICS, "metric")
    agg = _match_choice(args.get("agg", "sum"), ALLOWED_AGGS, "aggregation")
    if df.empty:
        raise ToolError("No rows match the current filters", "Try clearing or changing a filter.")
    value = float(getattr(df[metric], agg)())
    return ([{"metric": metric, "aggregation": agg, "value": round(value, 2)}],
            "The {} of {} for {} is {:,.2f}.".format(agg, metric, _describe_filters(filters), value))


def tool_group_aggregate(df, args, filters):
    metric = _match_choice(args.get("metric", "Sales"), ALLOWED_METRICS, "metric")
    group_by = _match_choice(args.get("group_by"), ALLOWED_GROUP_BY, "group_by")
    agg = _match_choice(args.get("agg", "sum"), ALLOWED_AGGS, "aggregation")
    if df.empty:
        raise ToolError("No rows match the current filters", "Try clearing or changing a filter.")
    res = df.groupby(group_by)[metric].agg(agg).reset_index().sort_values(metric, ascending=False)
    res = res.head(MAX_ROWS)
    best = res.iloc[0]
    return (_rows(res),
            "{} of {} by {} ({}). Highest: {} at {:,.2f}.".format(
                agg, metric, group_by, _describe_filters(filters), best[group_by], best[metric]))


def tool_top_n(df, args, filters):
    metric = _match_choice(args.get("metric", "Sales"), ALLOWED_METRICS, "metric")
    group_by = _match_choice(args.get("group_by"), ALLOWED_GROUP_BY, "group_by")
    n = _check_n(args.get("n", 5))
    ascending = bool(args.get("ascending", False))
    if df.empty:
        raise ToolError("No rows match the current filters", "Try clearing or changing a filter.")
    res = (df.groupby(group_by)[metric].sum().reset_index()
             .sort_values(metric, ascending=ascending).head(n))
    return (_rows(res),
            "{} {} {} by total {} ({}).".format(
                "Bottom" if ascending else "Top", len(res), group_by, metric, _describe_filters(filters)))


def tool_count_rows(df, args, filters):
    return ([{"order_lines": int(len(df)), "unique_orders": int(df["Order ID"].nunique())}],
            "There are {} order lines across {} orders for {}.".format(
                len(df), df["Order ID"].nunique(), _describe_filters(filters)))


def tool_trend(df, args, filters):
    metric = _match_choice(args.get("metric", "Sales"), ALLOWED_METRICS, "metric")
    period = _match_choice(args.get("period", "Year"), ["Year", "Month"], "period")
    if df.empty:
        raise ToolError("No rows match the current filters", "Try clearing or changing a filter.")
    res = df.groupby(period)[metric].sum().reset_index().sort_values(period)
    first_label, last_label = res[period].iloc[0], res[period].iloc[-1]
    first_val, last_val = float(res[metric].iloc[0]), float(res[metric].iloc[-1])
    change = ((last_val - first_val) / first_val * 100) if first_val else 0.0
    return (_rows(res.tail(MAX_ROWS)),
            "{} by {} ({}). From {} to {} it changed {:+.1f}%.".format(
                metric, period.lower(), _describe_filters(filters), first_label, last_label, change))


TOOLS = {
    "describe_dataset": tool_describe_dataset,
    "total_metric": tool_total_metric,
    "group_aggregate": tool_group_aggregate,
    "top_n": tool_top_n,
    "count_rows": tool_count_rows,
    "trend": tool_trend,
}


def list_tools() -> List[str]:
    return sorted(TOOLS)


def execute_tool(df: pd.DataFrame, tool_name: str, args: Optional[Dict[str, Any]] = None,
                 filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Single entry point used by the orchestrator. Never raises for bad input."""
    args = dict(args or {})
    try:
        if tool_name not in TOOLS:
            raise ToolError("Unknown tool '{}'".format(tool_name),
                            "Available tools: {}".format(", ".join(list_tools())))
        clean_filters = validate_filters(df, filters)
        scoped = apply_filters(df, clean_filters)
        rows, explanation = TOOLS[tool_name](scoped, args, clean_filters)
        return {"ok": True, "tool": tool_name, "args": args, "filters": clean_filters,
                "rows": rows, "explanation": explanation}
    except ToolError as exc:
        return {"ok": False, "tool": tool_name, "error": str(exc), "hint": exc.hint}
