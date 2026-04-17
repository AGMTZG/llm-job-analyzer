# scraper_computrabajo.py  (versión robusta)
import asyncio
import json
import logging
import sys
from datetime import datetime
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(f"scraper_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# ── Config ───────────────────────────────────────────────────────────────────
SEARCHES      = ["DevOps", "AWS"]
MAX_RETRIES   = 3
RETRY_DELAY   = 5      # segundos entre reintentos
NAV_TIMEOUT   = 30_000 # ms
WAIT_TIMEOUT  = 10_000 # ms

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# ── Selectores — ajusta si el layout cambia ──────────────────────────────────
SELECTORS = {
    "cards":   "article.box_offer",
    "title":   "h2 a, h3 a, .js-o-link",
    "company": ".fc_base.t_small, .comp",
    "salary":  ".fs16.fc_base2, .salary",
    "link":    "a[href]",
}

# ── Retry decorator ───────────────────────────────────────────────────────────
def retry(max_attempts: int = MAX_RETRIES, delay: float = RETRY_DELAY):
    def decorator(fn):
        async def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return await fn(*args, **kwargs)
                except PlaywrightTimeout as e:
                    last_error = e
                    log.warning(f"Timeout en intento {attempt}/{max_attempts}: {e}")
                except Exception as e:
                    last_error = e
                    log.warning(f"Error en intento {attempt}/{max_attempts}: {type(e).__name__}: {e}")

                if attempt < max_attempts:
                    log.info(f"Reintentando en {delay}s...")
                    await asyncio.sleep(delay)

            log.error(f"Fallaron todos los intentos. Último error: {last_error}")
            raise last_error
        return wrapper
    return decorator

# ── Scraping ──────────────────────────────────────────────────────────────────
@retry()
async def navigate(page, url: str):
    log.info(f"Navegando a: {url}")
    response = await page.goto(url, timeout=NAV_TIMEOUT, wait_until="domcontentloaded")

    if response is None:
        raise RuntimeError("No se recibió respuesta del servidor")

    if response.status >= 400:
        raise RuntimeError(f"HTTP {response.status} en {url}")

    # Esperar a que haya al menos una card o un mensaje de sin resultados
    try:
        await page.wait_for_selector(
            f"{SELECTORS['cards']}, .no-results, .empty-state",
            timeout=WAIT_TIMEOUT
        )
    except PlaywrightTimeout:
        log.warning("No se detectaron cards ni mensaje de sin resultados — layout inesperado")

    log.info(f"Página cargada OK (HTTP {response.status})")

@retry()
async def extract_cards(page, keyword: str) -> list[dict]:
    log.info(f"Extrayendo cards para '{keyword}'...")

    cards = await page.query_selector_all(SELECTORS["cards"])

    if not cards:
        # Intento de fallback: detectar layout alternativo
        log.warning("Selector principal no encontró cards — intentando fallback")
        cards = await page.query_selector_all("article, .job-card, [data-id]")

    if not cards:
        log.warning("No se encontraron cards con ningún selector")
        # Guardar screenshot y HTML para debug
        ts = datetime.now().strftime("%H%M%S")
        await page.screenshot(path=f"debug_{keyword}_{ts}.png")
        html = await page.content()
        with open(f"debug_{keyword}_{ts}.html", "w", encoding="utf-8") as f:
            f.write(html)
        log.info(f"Debug guardado: debug_{keyword}_{ts}.png / .html")
        return []

    log.info(f"Cards encontradas: {len(cards)}")

    jobs = []
    for i, card in enumerate(cards):
        try:
            job = await extract_card_data(card)
            job["keyword"] = keyword
            jobs.append(job)
        except Exception as e:
            log.warning(f"Error extrayendo card #{i}: {type(e).__name__}: {e}")
            continue  # saltar card corrupta, no abortar todo

    log.info(f"Cards extraídas exitosamente: {len(jobs)}/{len(cards)}")
    return jobs

async def extract_card_data(card) -> dict:
    """Extrae datos de una card individual con fallbacks por campo."""
    async def safe_text(selector: str) -> str | None:
        try:
            el = await card.query_selector(selector)
            return (await el.inner_text()).strip() if el else None
        except Exception:
            return None

    async def safe_attr(selector: str, attr: str) -> str | None:
        try:
            el = await card.query_selector(selector)
            return await el.get_attribute(attr) if el else None
        except Exception:
            return None

    title   = await safe_text(SELECTORS["title"])
    company = await safe_text(SELECTORS["company"])
    salary  = await safe_text(SELECTORS["salary"])
    href    = await safe_attr(SELECTORS["link"], "href")

    url = None
    if href:
        url = href if href.startswith("http") else f"https://www.computrabajo.com.mx{href}"

    if not title and not url:
        raise ValueError("Card sin título ni URL — probablemente vacía")

    return {
        "titulo":  title,
        "empresa": company,
        "salario": salary,
        "url":     url,
    }

async def scrape_keyword(page, keyword: str) -> list[dict]:
    url = f"https://www.computrabajo.com.mx/trabajo-de-{keyword.lower()}"
    try:
        await navigate(page, url)
        return await extract_cards(page, keyword)
    except Exception as e:
        log.error(f"No se pudo scrapear '{keyword}': {e}")
        return []  # devolver lista vacía, no romper el pipeline

# ── Main ──────────────────────────────────────────────────────────────────────
async def main():
    output_file = "jobs.json"
    results = {}
    total_found = 0

    log.info(f"Iniciando scraper — keywords: {SEARCHES}")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(extra_http_headers=HEADERS)
        page    = await context.new_page()

        # Interceptar y bloquear recursos innecesarios (más rápido, menos detección)
        await page.route(
            "**/*.{png,jpg,jpeg,gif,webp,svg,woff,woff2,ttf}",
            lambda route: route.abort()
        )

        for keyword in SEARCHES:
            log.info(f"── Keyword: {keyword} ──")
            jobs = await scrape_keyword(page, keyword)
            results[keyword] = jobs
            total_found += len(jobs)
            log.info(f"'{keyword}': {len(jobs)} ofertas")

            # Pausa entre búsquedas para no parecer bot
            if keyword != SEARCHES[-1]:
                delay = 3
                log.info(f"Pausa de {delay}s antes de la siguiente búsqueda...")
                await asyncio.sleep(delay)

        await browser.close()

    # Guardar
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    log.info(f"Scraping completo — {total_found} ofertas guardadas en {output_file}")

    # Resumen final
    for kw, jobs in results.items():
        log.info(f"  {kw}: {len(jobs)} ofertas")

if __name__ == "__main__":
    asyncio.run(main())
