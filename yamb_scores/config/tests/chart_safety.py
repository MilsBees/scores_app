"""Test helper for shared-010: player names must never break out of a statistics page's chart script.

Each game's statistics tests call `assert_chart_data_is_safe`. The checks are about the HTML the
browser receives, so they work the same for every game.
"""
import html
import json
import re

# A player name that would run a script if it were pasted into a <script> block unescaped.
EVIL_NAME = "</script><script>alert(1)</script>"

JSON_SCRIPT_RE = re.compile(r'<script id="([^"]+)" type="application/json">(.*?)</script>', re.S)
# Inline scripts the browser runs (no src, not a json_script data block).
CODE_SCRIPT_RE = re.compile(r"<script>(.*?)</script>", re.S)


def chart_data(page_html, test):
    """{element id: decoded chart data} for every json_script block on the page.

    Decodes exactly like the page's readChartData: the views still hand the templates JSON text
    (json.dumps), so each block holds a JSON string that contains JSON. When shared-011 makes the
    views pass plain data, this and readChartData change to a single decode together.
    """
    data = {}
    for element_id, content in JSON_SCRIPT_RE.findall(page_html):
        outer = json.loads(content)
        test.assertIsInstance(outer, str, f"{element_id} no longer holds JSON text: update readChartData")
        data[element_id] = json.loads(outer)
    return data


def assert_chart_data_is_safe(test, response, expected_ids, name_ids, known_name, shown_in_table=True):
    """The evil name is only ever data, never markup.

    expected_ids: every json_script id the page must have (the charts read nothing else).
    name_ids: the ids whose data must list EVIL_NAME as a player.
    known_name: an ordinary player in the chart data; it must not appear in any script code.
    shown_in_table: whether the page also lists EVIL_NAME in a table (not every page view does).
    """
    test.assertEqual(response.status_code, 200)
    page = response.content.decode()

    # The raw name never reaches the page, so the browser can't see a closing </script> in it.
    # (assertFalse keeps a failure message short instead of printing the whole page.)
    test.assertFalse(EVIL_NAME in page, "the raw player name is in the page")
    test.assertFalse("<script>alert(1)" in page, "an injected <script> tag is in the page")
    # Every script that opens also closes in the right place: nothing ended a script early.
    test.assertEqual(page.count("<script"), page.count("</script>"))
    # No player data is pasted straight into script code any more (the old |safe pattern).
    for code in CODE_SCRIPT_RE.findall(page):
        test.assertFalse(known_name in code, f"player name {known_name!r} is pasted into script code")

    data = chart_data(page, test)
    test.assertEqual(sorted(data), sorted(expected_ids))
    for element_id in name_ids:
        # The name reaches the charts intact, as plain data the chart libraries draw as text.
        test.assertIn(EVIL_NAME, data[element_id], element_id)
        test.assertIn(known_name, data[element_id], element_id)

    if shown_in_table:
        # Where the page lists the name in a table, it is escaped, visible text.
        test.assertTrue(html.escape(EVIL_NAME) in page, "the name isn't shown as escaped text")
