"""Each script on the web pages must be asked for by the version of its contents."""

import importlib.util
from pathlib import Path

import pytest

FILE = Path(__file__).resolve().parents[1] / "figures" / "web_versions.py"
spec = importlib.util.spec_from_file_location("web_versions", FILE)
version = importlib.util.module_from_spec(spec)
spec.loader.exec_module(version)


@pytest.mark.parametrize("page", version.PAGES, ids=lambda page: page.parent.name)
def test_scripts_have_their_current_version(page):
    text = page.read_text(encoding="utf-8")
    assert text.count(".js?v=") == text.count("<script src=") > 0
    assert text == version.versioned(page), "Run: python figures/web_versions.py"
