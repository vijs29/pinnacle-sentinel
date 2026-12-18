"""Style baseline of the shared site crawler (INF-038): pure summary functions and the browser measurement."""
import importlib.util
import sys
from pathlib import Path

import pytest

AUDIT = Path(__file__).resolve().parents[1] / "tools" / "audit"
sys.path.insert(0, str(AUDIT))
import site_style as ss

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "style.html"


# ── near-duplicate colours ────────────────────────────────────────────────────
def test_gold_and_red_written_two_ways_are_grouped():
    groups = ss.color_groups({"#c9a84c": 500, "#d4af37": 300, "#d4443f": 200, "#e24b4a": 100, "#1d9e75": 400})
    assert [[h for h, _ in g] for g in groups] == [["#c9a84c", "#d4af37"], ["#d4443f", "#e24b4a"]]


def test_unrelated_colours_are_not_grouped():
    assert ss.color_groups({"#ffffff": 5, "#000000": 5, "#1d9e75": 5, "#e24b4a": 5}) == []


def test_the_most_used_colour_leads_its_group():
    g = ss.color_groups({"#d4af37": 10, "#c9a84c": 90})[0]
    assert g[0] == ("#c9a84c", 90)


def test_the_tolerance_edge():
    near = ss.color_groups({"#000000": 5, "#00001e": 5})          # distance 30: same colour
    far = ss.color_groups({"#000000": 5, "#00001f": 5})           # distance 31: different
    assert len(near) == 1 and far == []


# ── summary ───────────────────────────────────────────────────────────────────
def _page(sizes, colors=None, low=0, screens=1.0, min_size=None):
    chars = sum(sizes.values())
    return {"sizes": {str(k): v for k, v in sizes.items()}, "colors": colors or {}, "chars": chars, "lowChars": low,
            "minSize": min(sizes) if min_size is None else min_size, "screens": screens}


def test_size_bands_split_at_12_14_and_16():
    sm = ss.summarize_styles({"/a": _page({11: 10, 11.5: 10, 12: 10, 13.5: 10, 14: 10, 15.5: 10, 16: 10, 24: 10})})
    assert [(l, n) for l, n, _ in sm["bands"]] == [("under 12px", 20), ("12 to 13.5px", 20), ("14 to 15.5px", 20), ("16px and over", 20)]
    assert [p for *_, p in sm["bands"]] == [25.0, 25.0, 25.0, 25.0]


def test_sizes_and_colours_are_added_across_pages():
    sm = ss.summarize_styles({"/a": _page({11: 30}, {"#aaaaaa": 30}), "/b": _page({11: 10, 16: 60}, {"#aaaaaa": 10, "#ffffff": 60})})
    assert sm["sizes"] == {11.0: 40, 16.0: 60} and sm["colors"] == {"#aaaaaa": 40, "#ffffff": 60} and sm["chars"] == 100


def test_low_contrast_share_and_worst_pages():
    sm = ss.summarize_styles({"/a": _page({13: 100}, low=50), "/b": _page({13: 100}, low=10), "/c": _page({13: 100}, low=0)})
    assert sm["low_contrast_pct"] == 20.0
    assert sm["worst_contrast"] == [("/a", 50.0), ("/b", 10.0)]


def test_pages_over_three_screens_are_long_but_exactly_three_is_not():
    sm = ss.summarize_styles({"/a": _page({13: 5}, screens=3.0), "/b": _page({13: 5}, screens=3.1), "/c": _page({13: 5}, screens=7.5)})
    assert sm["long_pages"] == [("/c", 7.5), ("/b", 3.1)]


def test_pages_with_text_under_12px_are_listed_smallest_first():
    sm = ss.summarize_styles({"/a": _page({9: 5, 13: 5}), "/b": _page({11: 5}), "/c": _page({12: 5})})
    assert sm["small_pages"] == [("/a", 9), ("/b", 11)]


def test_an_empty_crawl_and_a_page_without_text_do_not_break_the_report():
    assert "no text measured" in "\n".join(ss.format_style_report({}))
    page = {"sizes": {}, "colors": {}, "chars": 0, "lowChars": 0, "minSize": None, "screens": 1.0}
    assert ss.summarize_styles({"/x": page})["low_contrast_pct"] == 0.0


def test_only_the_eight_most_used_sizes_are_listed():
    text = "\n".join(ss.format_style_report({"/a": _page({9 + i: 10 + i for i in range(12)})}))
    line = [l for l in text.splitlines() if l.startswith("- most used sizes")][0]
    assert line.count("px") == 8 and "20px" in line and "13px" in line and "12px" not in line


def test_the_median_is_the_middle_page_not_the_first_or_last():
    text = "\n".join(ss.format_style_report({"/a": _page({13: 5}, screens=1.0), "/b": _page({13: 5}, screens=2.0),
                                              "/c": _page({13: 5}, screens=9.0)}))
    assert "median 2, longest 9" in text


def test_the_report_names_each_section():
    text = "\n".join(ss.format_style_report({"/a": _page({11: 80, 16: 20}, {"#c9a84c": 50, "#d4af37": 50}, low=20, screens=4.2)}))
    for needle in ("### Text size", "under 12px: 80.0%", "11px 80.0%", "### Text colours", "#c9a84c / #d4af37",
                   "### Contrast", "20.0% of text is below the target", "/a (20.0%)", "### Page length", "/a (4.2)"):
        assert needle in text, needle


def test_the_crawler_wires_the_baseline_in():
    src = (AUDIT / "site_crawl.py").read_text()
    assert "from site_style import STYLE_JS, format_style_report" in src
    assert "styles[r] = pg.evaluate(STYLE_JS)" in src
    assert "*format_style_report(styles)" in src and "site_style_baseline.json" in src


# ── the measurement itself, in a real browser ─────────────────────────────────
@pytest.fixture(scope="module")
def page():
    pw = pytest.importorskip("playwright.sync_api")
    ctx = pw.sync_playwright().start()
    try:
        browser = ctx.chromium.launch()
    except Exception as e:                       # no browser installed here
        ctx.stop()
        pytest.skip(f"no browser: {e}")
    pg = browser.new_page(viewport={"width": 1280, "height": 900})
    pg.goto(FIXTURE.as_uri())
    yield pg
    browser.close()
    ctx.stop()


@pytest.fixture(scope="module")
def measured(page):
    return page.evaluate(ss.STYLE_JS)


def test_text_is_counted_by_size_and_rounded_to_half_pixels(measured):
    assert measured["sizes"] == {"11": len("Eleven px grey"), "12.5": len("Dim text here"),
                                 "16": len("Sixteen white text"), "14": len("Open me") + len("Half see-through"),
                                 "13": len("Just below target") + len("Just above target")}


def test_text_is_counted_by_colour(measured):
    assert measured["colors"] == {"#8892a4": len("Eleven px grey"), "#ffffff": len("Sixteen white text") + len("Open me"),
                                  "#3a3f4a": len("Dim text here"), "#737a8a": len("Just below target"),
                                  "#7a8191": len("Just above target"), "#85878d": len("Half see-through")}


def test_hidden_text_and_text_in_a_closed_box_are_not_counted(measured):
    assert measured["chars"] == (len("Eleven px grey") + len("Sixteen white text") + len("Dim text here") + len("Open me")
                                 + len("Just below target") + len("Just above target") + len("Half see-through"))
    assert "#ff0000" not in measured["colors"] and "#00ff00" not in measured["colors"] and "30" not in measured["sizes"]


def test_contrast_is_judged_at_4_5(measured):          # dim text 1.8, "below" 4.45 (flagged); "above" 4.9, grey 6.1 (fine)
    assert measured["low"] == 2 and measured["lowChars"] == len("Dim text here") + len("Just below target")


def test_smallest_size_and_page_length_in_screens(measured):
    assert measured["minSize"] == 11 and 3.3 <= measured["screens"] <= 3.6
    assert measured["screens"] == round(measured["screens"], 1)            # one decimal, not a long fraction
