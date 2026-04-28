"""
Test Case 2: Search for Galaxy device on Amazon, add to cart, and print price.
Easy-to-understand Playwright test in Python.
"""

import pytest
from playwright.sync_api import Page, expect

from conftest import add_first_available_to_cart, set_us_zip


def test_search_galaxy_and_add_to_cart(page: Page):
    # Step 1: Open Amazon homepage
    print("\n[Galaxy Test] Opening Amazon.com ...")
    page.goto("https://www.amazon.com", timeout=60000)

    # Step 2: Handle the "Continue shopping" page if it appears
    try:
        if page.get_by_role("button", name="Continue shopping").is_visible(timeout=3000):
            page.get_by_role("button", name="Continue shopping").click()
    except Exception:
        pass

    # Step 2b: Set a US ZIP so the buybox appears on shipping-gated listings.
    set_us_zip(page)

    # Step 3: Walk through search results until one has a working buybox.
    print("[Galaxy Test] Searching for 'Samsung Galaxy' and adding to cart ...")
    product_title, product_price = add_first_available_to_cart(
        page,
        search_url="https://www.amazon.com/s?k=Samsung+Galaxy",
        log_prefix="[Galaxy Test]",
    )

    print("\n========== Galaxy Test Result ==========")
    print(f"Product Title: {product_title[:80]}...")
    print(f"Product Price: {product_price}")
    print("========================================\n")

    # Step 4: Verify item was added to cart
    try:
        confirmation = page.get_by_text("Added to Cart", exact=False).first
        confirmation.wait_for(timeout=15000)
        print("[Galaxy Test] ✅ Galaxy device added to cart successfully!\n")
    except Exception:
        cart_count = page.locator("#nav-cart-count").inner_text()
        print(f"[Galaxy Test] Cart now has {cart_count} item(s).\n")
        assert int(cart_count) >= 1, "Cart should have at least 1 item"
