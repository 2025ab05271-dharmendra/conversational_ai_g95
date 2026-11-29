"""Member 1 unit tests. Run:  python -m unittest discover -s tests -v"""
import unittest

from src.analytics_tools import execute_tool, list_tools
from src.data_loader import load_superstore


class AnalyticsToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = load_superstore()

    # ---- positive tests ----
    def test_dataset_loads(self):
        self.assertEqual(len(self.df), 9994)
        self.assertIn("Year", self.df.columns)

    def test_total_sales(self):
        r = execute_tool(self.df, "total_metric", {"metric": "Sales"})
        self.assertTrue(r["ok"])
        self.assertAlmostEqual(r["rows"][0]["value"], round(self.df["Sales"].sum(), 2), places=2)

    def test_top_n_with_filter_context(self):
        r = execute_tool(self.df, "top_n", {"group_by": "Sub-Category", "metric": "Profit", "n": 3},
                         {"Region": "west"})  # lower-case must be normalised
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["rows"]), 3)
        self.assertEqual(r["filters"], {"Region": "West"})

    def test_group_aggregate(self):
        r = execute_tool(self.df, "group_aggregate", {"group_by": "Region", "metric": "Sales"})
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["rows"]), 4)

    def test_trend_by_year(self):
        r = execute_tool(self.df, "trend", {"metric": "Sales", "period": "Year"})
        self.assertTrue(r["ok"])
        self.assertEqual([row["Year"] for row in r["rows"]], [2014, 2015, 2016, 2017])

    def test_filtered_total_is_smaller(self):
        total = execute_tool(self.df, "total_metric", {"metric": "Sales"})["rows"][0]["value"]
        west = execute_tool(self.df, "total_metric", {"metric": "Sales"}, {"Region": "West"})["rows"][0]["value"]
        self.assertLess(west, total)

    # ---- negative / edge tests ----
    def test_unknown_tool_rejected(self):
        r = execute_tool(self.df, "drop_table")
        self.assertFalse(r["ok"])
        self.assertIn("Unknown tool", r["error"])

    def test_code_injection_rejected(self):
        r = execute_tool(self.df, "top_n", {"group_by": "Region; __import__('os')", "metric": "Sales"})
        self.assertFalse(r["ok"])

    def test_unknown_metric_rejected(self):
        r = execute_tool(self.df, "total_metric", {"metric": "Salary"})
        self.assertFalse(r["ok"])
        self.assertIn("Allowed", r["hint"])

    def test_bad_filter_value(self):
        r = execute_tool(self.df, "total_metric", {"metric": "Sales"}, {"Region": "Atlantis"})
        self.assertFalse(r["ok"])

    def test_year_without_data(self):
        r = execute_tool(self.df, "total_metric", {"metric": "Sales"}, {"Year": 1999})
        self.assertFalse(r["ok"])

    def test_n_out_of_range(self):
        r = execute_tool(self.df, "top_n", {"group_by": "Region", "n": 9999})
        self.assertFalse(r["ok"])

    def test_empty_result_after_filters(self):
        r = execute_tool(self.df, "total_metric", {"metric": "Sales"},
                         {"Region": "West", "State": "Texas"})  # Texas is in Central
        self.assertFalse(r["ok"])
        self.assertIn("No rows", r["error"])

    def test_registry(self):
        self.assertIn("top_n", list_tools())


if __name__ == "__main__":
    unittest.main()
