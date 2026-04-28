# Amazon Playwright Automation (Python)

Automated tests using **Playwright + Python** that:

1. **Test Case 1** – Search **iPhone** on Amazon, add the first available result to the cart, and print the price.
2. **Test Case 2** – Search **Samsung Galaxy** on Amazon, add the first available result to the cart, and print the price.
3. **Bonus** – Run both tests **in parallel**, locally and on **LambdaTest Cloud**.

If the first search result has no Add-to-Cart buybox (out of stock, third-party-only, etc.), the helper in `conftest.py` walks through the next results until one works.

---

## Project Structure

```
testmu/
├── conftest.py              # Shared browser config + reusable Amazon helpers
├── test_iphone.py           # Test Case 1
├── test_galaxy.py           # Test Case 2
├── lambdatest_runner.py     # Bonus: run on LambdaTest cloud in parallel
├── pytest.ini               # Pytest settings (-s -v, testpaths, ignores)
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

Tests live at the project root — there is no `tests/` subfolder.

---

## Prerequisites

- **Python 3.9 or newer** (`python3 --version`)
- Internet connection (Playwright downloads Chromium on first install)

---

## Setup

From the project root:

### Mac / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### Windows (PowerShell)

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

---

## Running the Tests

All commands assume the venv is activated.

```bash
# Both tests, sequentially (headless)
pytest

# Both tests in parallel (the bonus requirement) — uses pytest-xdist
pytest -n 2

# Watch the browser while it runs
pytest --headed -n 2

# Slow each action down by 500 ms (helpful for demos / debugging)
pytest --headed --slowmo 500 -n 2

# Run only one test
pytest test_iphone.py
pytest test_galaxy.py

# Run on a different browser (Firefox / WebKit)
pytest --browser firefox
pytest --browser webkit
```

Console output prints the product title, the product price, and a confirmation that the item was added to the cart.

---

## Bonus: Run on LambdaTest Cloud

1. Sign up at [LambdaTest.com](https://www.lambdatest.com) (free tier works).
2. Grab your **Username** and **Access Key** from *Account → Password & Security*.
3. Export them as environment variables:

    **Mac / Linux**

    ```bash
    export LT_USERNAME="your_username"
    export LT_ACCESS_KEY="your_access_key"
    ```

    **Windows (PowerShell)**

    ```powershell
    $env:LT_USERNAME="your_username"
    $env:LT_ACCESS_KEY="your_access_key"
    ```

4. Run the cloud script:

    ```bash
    python lambdatest_runner.py
    ```

`lambdatest_runner.py` uses Python threading to run both tests in parallel against LambdaTest's cloud Chromium browsers. Live videos and logs appear in your dashboard at <https://automation.lambdatest.com>.

---

## How It Works

Each test does the same five things:

1. Open `amazon.com` and dismiss the "Continue shopping" interstitial if it appears.
2. Set a US ZIP (10001) so the buybox isn't hidden by shipping restrictions.
3. Open the search results URL directly (skips the homepage search box, which the ZIP popover can interrupt).
4. Walk the first few results, click into each product page, read the title and price, and try to add the item to the cart. The helper tries `#add-to-cart-button`, then `#add-to-cart-button-ub`, then a regex role match before moving on to the next listing.
5. Verify the cart shows "Added to Cart" or that the cart counter is at least 1.

Both tests live in their own files, so `pytest-xdist` runs them in two separate Chromium instances at the same time.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `playwright: command not found` | Re-run `playwright install chromium` inside the venv |
| Amazon shows a CAPTCHA | Run with `--headed` once and solve it manually, or switch network |
| `net::ERR_ABORTED` on `page.goto` | The helper retries once; if it still fails, increase the post-ZIP wait in `conftest.py` |
| All listings skipped (no buybox) | Bump `max_attempts` in `add_first_available_to_cart` or change the search term |
| LambdaTest fails to connect | Re-check `LT_USERNAME` / `LT_ACCESS_KEY` |

---

## License

MIT — free to use and modify.
