"""
Test Case 1: Search for iPhone on Amazon, add to cart, and print price.
Easy-to-understand Playwright test in Python.
"""

import pytest
from playwright.sync_api import Page, expect

from conftest import add_first_available_to_cart, set_us_zip


def test_search_iphone_and_add_to_cart(page: Page):
    # Step 1: Open Amazon homepage
    print("\n[iPhone Test] Opening Amazon.com ...")
    page.goto("https://www.amazon.com", timeout=60000)

    # Step 2: Sometimes Amazon shows a "Continue shopping" page. Handle it.
    try:
        if page.get_by_role("button", name="Continue shopping").is_visible(timeout=3000):
            page.get_by_role("button", name="Continue shopping").click()
    except Exception:
        pass  # Page didn't show that button, no problem.

    # Step 2b: Set a US ZIP so the buybox appears on shipping-gated listings.
    set_us_zip(page)

    # Step 3: Walk through search results until one has a working buybox.
    print("[iPhone Test] Searching for 'iPhone' and adding to cart ...")
    product_title, product_price = add_first_available_to_cart(
        page,
        search_url="https://www.amazon.com/s?k=iPhone",
        log_prefix="[iPhone Test]",
    )

    print("\n========== iPhone Test Result ==========")
    print(f"Product Title: {product_title[:80]}...")
    print(f"Product Price: {product_price}")
    print("========================================\n")

    # Step 4: Verify the item was added to the cart
    # Amazon shows a confirmation page or a sidebar with "Added to Cart".
    try:
        confirmation = page.get_by_text("Added to Cart", exact=False).first
        confirmation.wait_for(timeout=15000)
        print("[iPhone Test] ✅ iPhone added to cart successfully!\n")
    except Exception:
        # Fallback: just check the cart icon shows at least 1 item
        cart_count = page.locator("#nav-cart-count").inner_text()
        print(f"[iPhone Test] Cart now has {cart_count} item(s).\n")
        assert int(cart_count) >= 1, "Cart should have at least 1 item"
