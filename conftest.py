"""
conftest.py - Pytest configuration for Playwright tests.

This file customizes the browser context so Amazon doesn't block us
and the tests look like a real user.
"""

import re

import pytest


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    """
    Make the test browser look like a real Chrome browser.
    Amazon blocks default Playwright user-agents sometimes.
    """
    return {
        **browser_context_args,
        "viewport": {"width": 1366, "height": 768},
        "user_agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        ),
        "locale": "en-US",
    }


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    """Launch browser with helpful arguments."""
    return {
        **browser_type_launch_args,
        "args": ["--disable-blink-features=AutomationControlled"],
    }


def set_us_zip(page, zip_code="10001"):
    """Set Amazon's delivery ZIP so buyboxes appear for shipping-gated items.

    Without a US ZIP, popular listings (especially Renewed sellers) hide the
    Add-to-Cart button with 'cannot be shipped to your selected location'.
    """
    try:
        # Cloud machines (LambdaTest etc.) load the popover slower than local
        # Chromium — bump these timeouts to be tolerant of cold-start latency.
        page.locator("#nav-global-location-popover-link").click(timeout=15000)
        page.locator("#GLUXZipUpdateInput").wait_for(timeout=15000)
        page.locator("#GLUXZipUpdateInput").fill(zip_code)
        page.locator("#GLUXZipUpdate input[aria-labelledby='GLUXZipUpdate-announce']").click(timeout=10000)
        try:
            page.get_by_role("button", name="Continue").click(timeout=3000)
        except Exception:
            pass
        try:
            page.locator("#GLUXConfirmClose").click(timeout=3000)
        except Exception:
            pass
        page.wait_for_load_state("domcontentloaded")
    except Exception as exc:
        print(f"[set_us_zip] could not set ZIP {zip_code}: {exc}")


def try_add_to_cart(page, timeout=6000):
    """Click Add-to-Cart on the current product page if a buybox is present.

    Tries the canonical buybox id, then a couple of fallbacks Amazon uses
    for variant/used-item buyboxes. Returns True on a successful click,
    False if no buybox is reachable (e.g. listing only offers
    'See All Buying Options' or is unavailable for the chosen ZIP).
    """
    selectors = [
        "#add-to-cart-button",
        "#add-to-cart-button-ub",
        "input[name='submit.add-to-cart']",
    ]
    for sel in selectors:
        try:
            btn = page.locator(sel).first
            btn.wait_for(state="visible", timeout=timeout)
            btn.click()
            return True
        except Exception:
            continue
    try:
        btn = page.get_by_role("button", name=re.compile(r"^\s*Add to [Cc]art\s*$"))
        btn.first.wait_for(state="visible", timeout=timeout)
        btn.first.click()
        return True
    except Exception:
        return False


def add_first_available_to_cart(page, search_url, log_prefix, max_attempts=4):
    """Walk through the first few search results and add the first product
    whose buybox actually exposes an Add-to-Cart button.

    Returns (title, price) of the product that was added. Raises
    AssertionError if none of the attempted listings had a buybox.
    """
    for attempt in range(max_attempts):
        # Headed mode sometimes races with a pending background navigation
        # (e.g. the ZIP popover's reload), which aborts our goto. Retry once.
        for goto_try in range(2):
            try:
                page.goto(search_url, timeout=60000, wait_until="domcontentloaded")
                break
            except Exception as exc:
                if goto_try == 0 and "ERR_ABORTED" in str(exc):
                    page.wait_for_timeout(500)
                    continue
                raise
        page.wait_for_selector("[data-component-type='s-search-result']", timeout=20000)

        result_cards = page.locator("[data-component-type='s-search-result'] a:has(h2)")
        if attempt >= result_cards.count():
            break
        result_cards.nth(attempt).click()

        page.wait_for_load_state("domcontentloaded")
        try:
            page.wait_for_selector("span#productTitle", timeout=15000)
        except Exception:
            print(f"{log_prefix} result #{attempt + 1} is not a product page, skipping.")
            continue

        title = page.locator("span#productTitle").inner_text().strip()
        try:
            price_locator = page.locator(".a-price .a-offscreen").first
            price_locator.wait_for(timeout=10000)
            price = price_locator.inner_text().strip()
        except Exception:
            price = "(price not shown)"

        if try_add_to_cart(page):
            return title, price

        print(
            f"{log_prefix} result #{attempt + 1} has no Add-to-Cart buybox, "
            "trying the next listing."
        )

    raise AssertionError(
        f"None of the first {max_attempts} search results had an Add-to-Cart buybox."
    )
