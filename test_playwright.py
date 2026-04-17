# test_playwright.py
import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # headless=True para sin ventana
        page = await browser.new_page()
        
        await page.goto("https://www.computrabajo.com.mx")
        print("Título:", await page.title())
        
        await browser.close()

asyncio.run(main())
