# main.py
import asyncio
import logging
import sys
import os
from datetime import datetime

from config import OUTPUT_DIR, LOGS_DIR

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(LOGS_DIR,   exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(
            f"{LOGS_DIR}/run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
            encoding="utf-8"
        ),
    ],
)
log = logging.getLogger(__name__)

async def main():
    jobs_ct_file  = f"{OUTPUT_DIR}/jobs.json"
    jobs_in_file  = f"{OUTPUT_DIR}/jobs_indeed.json"
    jobs_li_file  = f"{OUTPUT_DIR}/jobs_linkedin.json"
    merged_file   = f"{OUTPUT_DIR}/jobs_merged.json"
    analyzed_file = f"{OUTPUT_DIR}/jobs_analyzed.json"
    report_file   = f"{OUTPUT_DIR}/report.html"

    # ── Paso 1a: Computrabajo ─────────────────────────────────────────────────
    log.info("="*50)
    log.info("PASO 1a/5 — Scraping Computrabajo")
    log.info("="*50)
    from scraper_computrabajo import main as run_scraper
    await run_scraper(output_file=jobs_ct_file)

    # ── Paso 1b: Indeed ───────────────────────────────────────────────────────
    log.info("="*50)
    log.info("PASO 1b/5 — Scraping Indeed")
    log.info("="*50)
    from scraper_indeed import scrape_indeed
    await scrape_indeed(output_file=jobs_in_file)

    # ── Paso 1c: LinkedIn ─────────────────────────────────────────────────────
    log.info("="*50)
    log.info("PASO 1c/5 — Scraping LinkedIn")
    log.info("="*50)
    from scraper_linkedin import scrape_linkedin
    await scrape_linkedin(output_file=jobs_li_file)

    # ── Paso 1d: Merge + dedup ────────────────────────────────────────────────
    log.info("="*50)
    log.info("PASO 2/5 — Merge y deduplicación")
    log.info("="*50)
    from merger import merge_sources
    merge_sources(
        computrabajo_file=jobs_ct_file,
        indeed_file=jobs_in_file,
        linkedin_file=jobs_li_file,
        output_file=merged_file,
    )

    # ── Paso 2: Análisis LLM ──────────────────────────────────────────────────
    log.info("="*50)
    log.info("PASO 3/5 — Análisis con Ollama")
    log.info("="*50)
    from pipeline import run_pipeline
    run_pipeline(input_file=merged_file, output_file=analyzed_file)

    # ── Paso 3: Reporte HTML ──────────────────────────────────────────────────
    log.info("="*50)
    log.info("PASO 4/5 — Generando reporte HTML")
    log.info("="*50)
    from report import generate_report
    generate_report(input_file=analyzed_file, output_file=report_file)

    log.info("="*50)
    log.info("Pipeline completo")
    log.info("="*50)
    log.info(f"   Computrabajo: {jobs_ct_file}")
    log.info(f"   Indeed:       {jobs_in_file}")
    log.info(f"   LinkedIn:     {jobs_li_file}")
    log.info(f"   Merged:       {merged_file}")
    log.info(f"   Análisis:     {analyzed_file}")
    log.info(f"   Reporte:      {report_file}")

if __name__ == "__main__":
    asyncio.run(main())
