# scraper_linkedin.py
import asyncio
import json
import logging
import random
from datetime import datetime
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from config import HEADLESS, NAV_TIMEOUT, WAIT_TIMEOUT

log = logging.getLogger(__name__)

# LinkedIn público (sin login) — muy limitado pero sin riesgo de ban de cuenta
BASE_URL = "https://www.linkedin.com/jobs/search"
SEARCHES = ["DevOps", "AWS"]

async def apply_stealth(page):
    await page.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        Object.defineProperty(navigator, 'plugins',   { get: () => [1, 2, 3, 4, 5] });
        Object.defineProperty(navigator, 'languages', { get: () => ['es-MX', 'es', 'en'] });
        window.chrome = { runtime: {} };
    """)

async def human_delay(min_ms=1200, max_ms=3500):
    await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)

async def scrape_linkedin_public(keyword: str, page) -> list[dict]:
    """
    Scraper del endpoint público de LinkedIn (sin login).
    Devuelve ~25 resultados por búsqueda — limitación de LinkedIn.
    """
    url = (
        f"{BASE_URL}?keywords={keyword}"
        f"&location=Mexico"
        f"&f_TPR=r604800"  # última semana
        f"&sortBy=DD"      # más recientes primero
    )

    log.info(f"LinkedIn público: {url}")

    try:
        response = await page.goto(url, timeout=NAV_TIMEOUT, wait_until="domcontentloaded")
    except PlaywrightTimeout:
        log.warning(f"Timeout navegando a LinkedIn para '{keyword}'")
        return []

    if not response or response.status >= 400:
        log.warning(f"LinkedIn respondió HTTP {response.status if response else '?'}")
        return []

    # Detectar bloqueo / authwall
    content = await page.content()
    if any(x in content for x in ["authwall", "join-linkedin", "login-form"]):
        log.warning("LinkedIn redirigió a login — usando datos públicos disponibles en HTML")
        # Aún podemos extraer del HTML estático antes del redirect
    
    await human_delay(1500, 3000)

    # LinkedIn carga las cards con JS — scroll para activar lazy load
    for _ in range(3):
        await page.evaluate("window.scrollBy(0, 600)")
        await human_delay(600, 1200)

    try:
        await page.wait_for_selector(
            ".base-card, .job-search-card, article.base-card",
            timeout=WAIT_TIMEOUT
        )
    except PlaywrightTimeout:
        log.warning(f"LinkedIn: no aparecieron cards para '{keyword}'")
        ts = datetime.now().strftime("%H%M%S")
        await page.screenshot(path=f"logs/linkedin_{keyword}_{ts}.png")
        return []

    jobs = await page.evaluate("""
        () => {
            const cards = document.querySelectorAll('.base-card, .job-search-card');
            return Array.from(cards).map(card => {
                const titleEl   = card.querySelector('.base-search-card__title, h3.base-search-card__title');
                const compEl    = card.querySelector('.base-search-card__subtitle a, h4.base-search-card__subtitle');
                const locationEl= card.querySelector('.job-search-card__location, .base-search-card__metadata');
                const linkEl    = card.querySelector('a.base-card__full-link, a[href*="/jobs/view/"]');

                return {
                    titulo:    titleEl    ? titleEl.innerText.trim()    : null,
                    empresa:   compEl     ? compEl.innerText.trim()     : null,
                    salario:   null,  // LinkedIn público no muestra salario sin login
                    ubicacion: locationEl ? locationEl.innerText.trim() : null,
                    url:       linkEl     ? linkEl.href                 : null,
                    fuente:    'linkedin',
                };
            }).filter(j => j.titulo || j.url);
        }
    """)

    log.info(f"LinkedIn '{keyword}': {len(jobs)} jobs extraídos")
    return jobs

async def scrape_linkedin(output_file: str = "output/jobs_linkedin.json"):
    results = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=HEADLESS,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
                "--window-size=1366,768",
            ]
        )

        context = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            locale="es-MX",
            timezone_id="America/Mexico_City",
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )

        page = await context.new_page()
        await apply_stealth(page)

        for keyword in SEARCHES:
            log.info(f"── LinkedIn: {keyword} ──")
            jobs = await scrape_linkedin_public(keyword, page)
            results[keyword] = jobs

            if keyword != SEARCHES[-1]:
                delay = random.randint(6, 12)
                log.info(f"Pausa anti-bot: {delay}s")
                await asyncio.sleep(delay)

        await browser.close()

    import os
    os.makedirs("output", exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    total = sum(len(v) for v in results.values())
    log.info(f"LinkedIn completo — {total} ofertas en {output_file}")
    return results

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    asyncio.run(scrape_linkedin())
