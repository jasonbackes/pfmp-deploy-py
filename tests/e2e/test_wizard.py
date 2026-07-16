"""Playwright E2E test for the PFMP Deploy wizard.

Run with:

    pytest tests/e2e/test_wizard.py --headed

Make sure the app is running on http://127.0.0.1:5000 and browser binaries
are installed (playwright install chromium).
"""

import pytest
from playwright.sync_api import Page, expect


@pytest.fixture(scope="session")
def base_url():
    return "http://127.0.0.1:5000"


def test_wizard_loads(page: Page, base_url: str):
    page.goto(base_url)
    expect(page.locator("text=PowerFlex Management Platform Deployment")).to_be_visible()


def test_wizard_navigate_steps(page: Page, base_url: str):
    page.goto(base_url)
    page.click("text=2. eps project")
    expect(page.locator("text=EPS Project ID")).to_be_visible()


def test_wizard_validate_demo(page: Page, base_url: str):
    page.goto(base_url)
    # Select demo environment
    page.select_option("#environment-select", "demo")
    # Fill installer step
    page.click("text=3. installer")
    page.fill("input[placeholder='installer.example.com']", "installer.example.com")
    page.fill("input[placeholder='10.0.0.100']", "10.0.0.100")
    page.fill("input[placeholder='10.0.0.1']", "10.0.0.1")
    page.fill("input[type='password']", "Xy7$9zQw!2")
    # Click Validate
    page.click("button:has-text('Validate')")
    expect(page.locator("text=Configuration valid")).to_be_visible()
