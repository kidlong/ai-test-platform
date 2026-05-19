from playwright.async_api import Page
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.run_step import RunStep
from runner.self_heal import try_heal_selector


async def execute_action(page: Page, step_data: dict, step: RunStep, db: AsyncSession) -> None:
    action = step_data["action"]
    target = step_data.get("target", {})
    params = step_data.get("params", {})
    timeout = step_data.get("timeout", 30000)

    selector = target.get("value", "") if target.get("type") == "selector" else None

    if action == "navigate":
        url = target.get("value", "") if target.get("type") == "url" else params.get("url", "")
        await page.goto(url, timeout=timeout)
    elif action == "click":
        await _click(page, selector, step, db, timeout)
    elif action == "type":
        await _type(page, selector, params.get("value", ""), step, db, timeout)
    elif action == "select":
        await _select(page, selector, params.get("value", ""), step, db, timeout)
    elif action == "wait_for":
        await page.wait_for_selector(selector, timeout=timeout)
    elif action == "assert_visible":
        locator = page.locator(selector)
        await locator.wait_for(state="visible", timeout=timeout)
    elif action == "assert_text":
        locator = page.locator(selector)
        await locator.wait_for(timeout=timeout)
        text = await locator.inner_text()
        expected = params.get("value", "")
        if expected not in text:
            raise AssertionError(f"Expected text '{expected}' not found in '{text}'")
    elif action == "assert_url":
        expected = params.get("value", "")
        current = page.url
        if expected not in current:
            raise AssertionError(f"Expected URL '{expected}' but got '{current}'")
    elif action == "screenshot":
        await page.screenshot(path=params.get("path", "screenshot.png"))
    elif action == "extract":
        locator = page.locator(selector)
        attr = params.get("attribute")
        if attr:
            await locator.get_attribute(attr)
        else:
            await locator.inner_text()
    elif action == "custom_js":
        await page.evaluate(params.get("script", ""))
    else:
        raise ValueError(f"Unknown action: {action}")


async def _click(page: Page, selector: str, step: RunStep, db: AsyncSession, timeout: int) -> None:
    try:
        await page.locator(selector).click(timeout=timeout)
    except Exception:
        healed = await try_heal_selector(page, selector, "click", step, db)
        if healed:
            await page.locator(healed).click(timeout=timeout)
        else:
            raise


async def _type(page: Page, selector: str, value: str, step: RunStep, db: AsyncSession, timeout: int) -> None:
    try:
        await page.locator(selector).fill(value, timeout=timeout)
    except Exception:
        healed = await try_heal_selector(page, selector, f"type '{value}'", step, db)
        if healed:
            await page.locator(healed).fill(value, timeout=timeout)
        else:
            raise


async def _select(page: Page, selector: str, value: str, step: RunStep, db: AsyncSession, timeout: int) -> None:
    try:
        await page.locator(selector).select_option(value, timeout=timeout)
    except Exception:
        healed = await try_heal_selector(page, selector, f"select '{value}'", step, db)
        if healed:
            await page.locator(healed).select_option(value, timeout=timeout)
        else:
            raise
