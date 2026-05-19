from playwright.async_api import Page
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.run_step import RunStep
from app.metrics import healing_attempts_total
from app.llm import get_provider

MAX_HEAL_RETRIES = 2


async def try_heal_selector(page: Page, original_selector: str, intent: str, step: RunStep, db: AsyncSession) -> str | None:
    step.original_selector = original_selector

    # Phase 1: Heuristics
    healed = await _heuristic_heal(page, original_selector)
    if healed:
        step.healed = True
        step.healed_selector = healed
        await db.commit()
        healing_attempts_total.labels(strategy="heuristic", success="true").inc()
        return healed

    healing_attempts_total.labels(strategy="heuristic", success="false").inc()

    # Phase 2: LLM
    dom_snippet = await _get_dom_snippet(page, original_selector)
    provider = get_provider()

    try:
        result = await provider.heal_selector(dom_snippet, intent, original_selector)
        new_selector = result.get("selector", "")
        confidence = result.get("confidence", 0.0)

        if new_selector and confidence >= 0.7:
            try:
                await page.locator(new_selector).count()
                step.healed = True
                step.healed_selector = new_selector
                await db.commit()
                healing_attempts_total.labels(strategy="llm", success="true").inc()
                return new_selector
            except Exception:
                pass
    except Exception:
        pass

    healing_attempts_total.labels(strategy="llm", success="false").inc()
    return None


async def _heuristic_heal(page: Page, selector: str) -> str | None:
    strategies = [
        lambda s: f"text={s}" if not s.startswith(("#", ".", "[", "/")) else None,
        lambda s: s.replace(".", "[class*=\"").replace("[class*=\"", ".") if "." in s else None,
    ]

    for strategy in strategies:
        candidate = strategy(selector)
        if candidate and candidate != selector:
            try:
                count = await page.locator(candidate).count()
                if count > 0:
                    return candidate
            except Exception:
                continue

    return None


async def _get_dom_snippet(page: Page, selector: str) -> str:
    try:
        html = await page.content()
        return html[:5000]
    except Exception:
        return "<html></html>"
