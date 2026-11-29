"""Member 2 - L1-L3: input processing, intent -> tool call, response control.

CONTRACT with Member 1 (do not change without telling them):
    from src.analytics_tools import execute_tool
    result = execute_tool(df, tool_name, args_dict, filters_dict)
    # result["ok"] True  -> use result["rows"] and result["explanation"]
    # result["ok"] False -> show result["error"] and result["hint"] to the user

CONTRACT with Member 3: filters_dict comes from src/memory.py (conversation state).
TODO (Member 2): parse user text -> (tool_name, args, new_filters) via rules or an LLM.
"""
