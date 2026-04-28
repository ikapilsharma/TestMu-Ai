"""
lambdatest_runner.py - Run the same two test cases on LambdaTest Cloud.

How it works:
1. We connect Playwright to a remote browser hosted on LambdaTest.
2. We run Test Case 1 (iPhone) and Test Case 2 (Galaxy) IN PARALLEL
   using Python's threading module.
3. Each test prints its product price to the console.

Before running, set these environment variables:
    LT_USERNAME = your LambdaTest username
    LT_ACCESS_KEY = your LambdaTest access key

You get both from: https://accounts.lambdatest.com/security
"""

import json
import os
import threading
import urllib.parse
from playwright.sync_api import sync_playwright

from conftest import add_first_available_to_cart, set_us_zip


# ----- Read credentials from environment variables -----
LT_USERNAME = os.environ.get("LT_USERNAME", "YOUR_LAMBDATEST_USERNAME")
LT_ACCESS_KEY = os.environ.get("LT_ACCESS_KEY", "YOUR_LAMBDATEST_ACCESS_KEY")


def build_lambdatest_url(test_name: str, browser_name: str = "Chrome") -> str:
    """Builds the WebSocket URL that connects Playwright to LambdaTest."""
    capabilities = {
        "browserName": browser_name,
        "browserVersion": "latest",
        "LT:Options": {
            "platform": "Windows 10",
            "build": "Amazon Playwright Tests",
            "name": test_name,
            "user": LT_USERNAME,
            "accessKey": LT_ACCESS_KEY,
            "network": True,
            "video": True,
            "console": True,
        },
    }
    caps_encoded = urllib.parse.quote(json.dumps(capabilities))
    return f"wss://cdp.lambdatest.com/playwright?capabilities={caps_encoded}"


def search_and_add_to_cart(search_term: str, test_label: str):
    """
    The shared logic used by both tests.
    Connects to LambdaTest, searches Amazon, adds first available result
    to cart, and prints the price.
    """
    print(f"\n[{test_label}] Connecting to LambdaTest cloud ...")

    with sync_playwright() as p:
        ws_url = build_lambdatest_url(test_label)
        browser = p.chromium.connect(ws_url)
        context = browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        try:
            # Open Amazon and dismiss the interstitial if present.
            print(f"[{test_label}] Opening Amazon.com ...")
            page.goto("https://www.amazon.com", timeout=60000)
            try:
                if page.get_by_role("button", name="Continue shopping").is_visible(timeout=3000):
                    page.get_by_role("button", name="Continue shopping").click()
            except Exception:
                pass

            # Set a US ZIP so the buybox isn't hidden by shipping restrictions.
            set_us_zip(page)

            print(f"[{test_label}] Searching for '{search_term}' ...")
            search_url = f"https://www.amazon.com/s?k={urllib.parse.quote_plus(search_term)}"
            # Cloud Chromium often can't open Amazon's ZIP popover, so first-page
            # results may be dominated by Renewed/3P sellers without a buybox.
            # Walk deeper into the results to compensate.
            title, price = add_first_available_to_cart(
                page,
                search_url=search_url,
                log_prefix=f"[{test_label}]",
                max_attempts=8,
            )

            print(f"\n========== {test_label} Result ==========")
            print(f"Product: {title[:80]}...")
            print(f"Price:   {price}")
            print(f"==========================================\n")
            print(f"[{test_label}] ✅ Added to cart on LambdaTest cloud!\n")

            # Mark test as PASSED in the LambdaTest dashboard
            page.evaluate(
                "_ => {}",
                "lambdatest_action: {\"action\": \"setTestStatus\", \"arguments\": {\"status\": \"passed\", \"remark\": \"Test completed successfully\"}}",
            )

        except Exception as e:
            print(f"[{test_label}] ❌ Test failed: {e}")
            raise
        finally:
            context.close()
            browser.close()


def run_in_parallel():
    """Run Test Case 1 and Test Case 2 at the same time."""
    print("\n🚀 Running both tests in PARALLEL on LambdaTest Cloud ...\n")

    t1 = threading.Thread(
        target=search_and_add_to_cart,
        # More specific term: Apple's own SKUs surface first and have buyboxes
        # even when the cloud machine can't set a US ZIP.
        args=("Apple iPhone 15", "iPhone Test"),
    )
    t2 = threading.Thread(
        target=search_and_add_to_cart,
        args=("Samsung Galaxy", "Galaxy Test"),
    )

    t1.start()
    t2.start()

    t1.join()
    t2.join()

    print("\n✅ Both LambdaTest cloud tests finished.\n")


if __name__ == "__main__":
    if LT_USERNAME == "YOUR_LAMBDATEST_USERNAME" or LT_ACCESS_KEY == "YOUR_LAMBDATEST_ACCESS_KEY":
        print("❌ Please set LT_USERNAME and LT_ACCESS_KEY environment variables first.")
        print("   Get them from: https://accounts.lambdatest.com/security")
    else:
        run_in_parallel()
