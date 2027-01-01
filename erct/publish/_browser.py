"""Opening a headless browser, and saying something useful when it cannot be opened.

Two different things stop a browser from opening, and they need the same answer from
the caller. Playwright may not be installed, which raises ImportError; or Playwright
is installed and the browser binary was never downloaded, which raises a Playwright
error naming an executable path the reader has no use for.

The products that need a browser already treat ImportError as "skip this output and
say so". So the second case is translated into the first, with the command that fixes
it. The README promises that the rest of a run still builds when rendering is not
available; before this, a missing binary failed five products with a file path.
"""

from __future__ import annotations

INSTALL = "python -m playwright install chromium"


def launch(pw):
    """Launch chromium, or raise ImportError with the command that would fix it."""
    try:
        return pw.chromium.launch()
    except Exception as e:                                       # noqa: BLE001
        text = str(e)
        if "Executable doesn't exist" in text or "playwright install" in text:
            raise ImportError(
                f"no headless browser is installed. Run `{INSTALL}` to get one."
            ) from e
        raise


def start():
    """The Playwright context manager, or ImportError naming what to install."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise ImportError(
            "Playwright is not installed. Run `pip install -e \".[render]\"` and "
            f"`{INSTALL}`."
        ) from e
    return sync_playwright()
