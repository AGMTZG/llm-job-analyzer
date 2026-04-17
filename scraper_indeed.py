# scraper_indeed.py
import asyncio
import json
import logging
import sys
from datetime import datetime
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from config import HEADLESS, MAX_RETRIES, RETRY_DELAY, NAV_TIMEOUT, WAIT_TIMEOUT

log = logging.getLogger(__name__)

SEARCHES = ["DevOps", "AWS"]
BASE_URL  = "https://mx.indeed.com"

def retry(max_attempts=MAX_RETRIES, delay=RETRY_DELAY):
    def decorator(fn):
        async def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return await fn(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    log.warning(f"Intento {attempt}/{max_attempts} falló: {type(e).__name__}: {e}")
                    if attempt < max_attempts:
                        await asyncio.sleep(delay)
            raise last_error
        return wrapper
    return decorator

# ── Stealth helpers ───────────────────────────────────────────────────────────
async def apply_stealth(page):
    """Parcha las propiedades que delatan a Playwright."""
    await page.add_init_script("""
        // Ocultar webdriver flag
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });

        // Simular plugins reales
        Object.defineProperty(navigator, 'plugins', {
            get: () => [
                { name: 'Chrome PDF Plugin',      filename: 'internal-pdf-viewer' },
                { name: 'Chrome PDF Viewer',       filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai' },
                { name: 'Native Client',           filename: 'internal-nacl-plugin' },
            ]
        });

        // Simular languages
        Object.defineProperty(navigator, 'languages', { get: () => ['es-MX', 'es', 'en-US', 'en'] });

        // Ocultar automation en chrome object
        window.chrome = {
            runtime: {},
            loadTimes: function() {},
            csi: function() {},
            app: {}
        };

        // Permisos — evitar que devuelva 'denied' automáticamente
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) =>
            parameters.name === 'notifications'
                ? Promise.resolve({ state: Notification.permission })
                : originalQuery(parameters);

        // WebGL vendor realista
        const getParameter = WebGLRenderingContext.prototype.getParameter;
        WebGLRenderingContext.prototype.getParameter = function(parameter) {
            if (parameter === 37445) return 'Intel Inc.';
            if (parameter === 37446) return 'Intel Iris OpenGL Engine';
            return getParameter.call(this, parameter);
        };
    """)

async def human_delay(min_ms: int = 800, max_ms: int = 2500):
    """Delay aleatorio para simular comportamiento humano."""
    import random
    ms = random.randint(min_ms, max_ms)
    await asyncio.sleep(ms / 1000)

async def human_scroll(page):
    """Scroll gradual como lo haría un humano."""
    await page.evaluate("""
        async () => {
            await new Promise(resolve => {
                let totalHeight = 0;
                const distance = 120;
                const timer = setInterval(() => {
                    window.scrollBy(0, distance);
                    totalHeight += distance;
                    if (totalHeight >= document.body.scrollHeight * 0.8) {
                        clearInterval(timer);
                        resolve();
                    }
                }, 120);
            });
        }
    """)

# ── Indeed scraper ────────────────────────────────────────────────────────────
@retry()
async def navigate_indeed(page, url: str):
    log.info(f"Navegando a: {url}")
    response = await page.goto(url, timeout=NAV_TIMEOUT, wait_until="domcontentloaded")

    if not response or response.status >= 400:
        raise RuntimeError(f"HTTP {response.status if response else 'sin respuesta'}")

    # Detectar CAPTCHA o bloqueo
    content = await page.content()
    if any(x in content.lower() for x in ["captcha", "robot", "blocked", "unusual traffic"]):
        ts = datetime.now().strftime("%H%M%S")
        await page.screenshot(path=f"logs/blocked_indeed_{ts}.png")
        raise RuntimeError("Indeed detectó bot — screenshot guardado en logs/")

    await human_delay(1000, 2000)
    await human_scroll(page)
    await human_delay(500, 1200)

@retry()
async def extract_indeed_jobs(page, keyword: str) -> list[dict]:
    log.info(f"Extrayendo jobs de Indeed para '{keyword}'...")

    # Esperar cards
    try:
        await page.wait_for_selector("div.job_seen_beacon, .jobsearch-ResultsList li", timeout=WAIT_TIMEOUT)
    except PlaywrightTimeout:
        log.warning("Timeout esperando cards de Indeed")
        ts = datetime.now().strftime("%H%M%S")
        await page.screenshot(path=f"logs/timeout_indeed_{keyword}_{ts}.png")
        return []

    jobs = await page.evaluate("""
        () => {
            const cards = document.querySelectorAll('div.job_seen_beacon');
            return Array.from(cards).map(card => {
                const titleEl   = card.querySelector('[data-testid="jobTitle"] span, h2.jobTitle span');
                const compEl    = card.querySelector('[data-testid="company-name"], .companyName');
                const salaryEl  = card.querySelector('[data-testid="attribute_snippet_testid"], .salary-snippet-container');
                const locationEl= card.querySelector('[data-testid="text-location"], .companyLocation');
                const linkEl    = card.querySelector('a[data-jk], a[id^="job_"]');

                const href = linkEl ? linkEl.getAttribute('href') : null;

                return {
                    titulo:     titleEl    ? titleEl.innerText.trim()    : null,
                    empresa:    compEl     ? compEl.innerText.trim()     : null,
                    salario:    salaryEl   ? salaryEl.innerText.trim()   : null,
                    ubicacion:  locationEl ? locationEl.innerText.trim() : null,
                    url:        href ? (href.startsWith('http') ? href : `https://mx.indeed.com${href}`) : null,
                    fuente:     'indeed',
                };
            }).filter(j => j.titulo || j.url);
        }
    """)

    log.info(f"Indeed '{keyword}': {len(jobs)} jobs extraídos")
    return jobs

async def scrape_indeed(output_file: str = "output/jobs_indeed.json"):
    results = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=HEADLESS,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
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

        # Bloquear trackers pero NO imágenes (Indeed los usa para validar)
        await context.route(
            "**/{analytics,tracking,ads,doubleclick}**",
            lambda route: route.abort()
        )

        page = await context.new_page()
        await apply_stealth(page)

        for keyword in SEARCHES:
            url = f"{BASE_URL}/jobs?q={keyword}&l=Mexico&sort=date"
            log.info(f"── Indeed: {keyword} ──")

            try:
                await navigate_indeed(page, url)
                jobs = await extract_indeed_jobs(page, keyword)
                results[keyword] = jobs
            except Exception as e:
                log.error(f"Indeed '{keyword}' falló definitivamente: {e}")
                results[keyword] = []

            if keyword != SEARCHES[-1]:
                delay = 5
                log.info(f"Pausa anti-bot: {delay}s")
                await asyncio.sleep(delay)

        await browser.close()

    import os
    os.makedirs("output", exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    total = sum(len(v) for v in results.values())
    log.info(f"Indeed completo — {total} ofertas en {output_file}")
    return results

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    asyncio.run(scrape_indeed())
