from playwright.sync_api import sync_playwright


def run(dni: str):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto("https://consultaelectoral.onpe.gob.pe/inicio", wait_until="domcontentloaded")
        page.wait_for_timeout(6000)

        print("title:", page.title())
        print("url:", page.url)
        print("inputs:", page.locator("input").count())
        print("buttons:", page.locator("button").count())
        print("frames:", len(page.frames))
        for idx, frame in enumerate(page.frames):
            print("frame", idx, frame.url)
        page.screenshot(path="onpe_playwright_debug.png", full_page=True)
        print("screenshot: onpe_playwright_debug.png")
        html = page.content()
        print("html_size:", len(html))
        print(html[:1200])

        # Intenta selector por placeholder.
        if page.locator("input[placeholder*='DNI']").count() > 0:
            page.fill("input[placeholder*='DNI']", dni)
        elif page.locator("input").count() > 0:
            page.locator("input").first.fill(dni)
        else:
            print("No se encontro input en DOM principal")

        if page.locator("button:has-text('Consultar')").count() > 0:
            page.click("button:has-text('Consultar')")
        elif page.locator("button").count() > 0:
            page.locator("button").first.click()
        page.wait_for_timeout(5000)

        text = page.inner_text("body")
        print(text[:2000])
        browser.close()


if __name__ == "__main__":
    run("71026121")
