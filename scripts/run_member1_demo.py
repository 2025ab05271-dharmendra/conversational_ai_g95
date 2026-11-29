"""Member 1 demo: exercises the data layer + allowlisted tools and saves real output.

Run from the project root:
    python scripts/run_member1_demo.py
Output is printed AND saved to evidence/transcripts/member1_tool_demo.txt
(use that file as unedited runtime evidence for the report/video).
"""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.analytics_tools import execute_tool  # noqa: E402
from src.data_loader import load_superstore  # noqa: E402

CASES = [
    ("D1 dataset overview", "describe_dataset", {}, {}),
    ("D2 total sales", "total_metric", {"metric": "Sales"}, {}),
    ("D3 top 5 sub-categories by profit", "top_n", {"group_by": "Sub-Category", "metric": "Profit", "n": 5}, {}),
    ("D4 same question, filter carried over: West region", "top_n", {"group_by": "Sub-Category", "metric": "Profit", "n": 5}, {"Region": "West"}),
    ("D5 yearly sales trend for Technology", "trend", {"metric": "Sales", "period": "Year"}, {"Category": "Technology"}),
    ("D6 avg discount by segment", "group_aggregate", {"group_by": "Segment", "metric": "Discount", "agg": "mean"}, {}),
    ("N1 NEGATIVE unknown tool", "delete_rows", {}, {}),
    ("N2 NEGATIVE injection attempt in group_by", "top_n", {"group_by": "Region; import os", "metric": "Sales"}, {}),
    ("N3 NEGATIVE unknown region", "total_metric", {"metric": "Sales"}, {"Region": "Atlantis"}),
    ("N4 NEGATIVE empty slice (West + Texas)", "total_metric", {"metric": "Sales"}, {"Region": "West", "State": "Texas"}),
]


def main():
    df = load_superstore()
    lines = ["Member 1 tool demo - {}".format(datetime.now().isoformat(timespec="seconds")),
             "Dataset rows: {}".format(len(df)), ""]
    for label, tool, args, filters in CASES:
        res = execute_tool(df, tool, args, filters)
        lines.append("=== {} ===".format(label))
        lines.append("call   : {}({}) filters={}".format(tool, json.dumps(args), json.dumps(filters)))
        lines.append("status : {}".format("OK" if res["ok"] else "REJECTED"))
        if res["ok"]:
            lines.append("explain: {}".format(res["explanation"]))
            for row in res["rows"][:10]:
                lines.append("   {}".format(row))
        else:
            lines.append("error  : {}".format(res["error"]))
            lines.append("hint   : {}".format(res["hint"]))
        lines.append("")
    text = "\n".join(lines)
    print(text)
    out = ROOT / "evidence" / "transcripts" / "member1_tool_demo.txt"
    out.write_text(text, encoding="utf-8")
    print("Saved ->", out)


if __name__ == "__main__":
    main()
