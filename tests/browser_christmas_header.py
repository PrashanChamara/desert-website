"""Browser checks for the Christmas navigation decoration only.

Run against the local Flask server with:
    python3 tests/browser_christmas_header.py http://127.0.0.1:5011
"""
import sys
from playwright.sync_api import sync_playwright


BASE_URL = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5011'
WIDTHS = (375, 430, 768, 1280, 1920)


def run():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 1920, 'height': 950}, device_scale_factor=1)
        failed_requests = []
        page.on('requestfailed', lambda request: failed_requests.append(request.url) if '/christmas-2026/' in request.url else None)
        page.on('response', lambda response: failed_requests.append(f'{response.status} {response.url}') if 'nav-pine-garland.svg' in response.url and response.status != 200 else None)
        response = page.goto(BASE_URL, wait_until='networkidle')
        assert response and response.status == 200
        assert page.locator('.christmas-pine').count() == 1
        assert page.locator('#christmasSnowfall').count() == 1
        assert 'nav-pine-garland.svg' in page.locator('.christmas-pine').evaluate('(el) => getComputedStyle(el).backgroundImage')
        assert page.locator('.christmas-garland').evaluate('(el) => getComputedStyle(el).pointerEvents') == 'none'

        for width in WIDTHS:
            page.set_viewport_size({'width': width, 'height': 950})
            page.wait_for_timeout(120)
            decor = page.locator('.christmas-garland').evaluate('''(el) => ({
                rect: (() => { const r = el.getBoundingClientRect(); return {width: r.width, height: r.height}; })(),
                lights: [...el.querySelectorAll('.christmas-light')].filter(light => getComputedStyle(light).display !== 'none').length,
                ornaments: [...el.querySelectorAll('.christmas-ornament')].filter(item => getComputedStyle(item).display !== 'none').length,
                pointerEvents: getComputedStyle(el).pointerEvents,
                zIndex: getComputedStyle(el).zIndex,
                overflow: document.documentElement.scrollWidth > innerWidth
            })''')
            expected_lights = 7 if width <= 767 else (12 if width < 1380 else 16)
            expected_ornaments = 2 if width <= 767 else (3 if width < 1380 else 4)
            assert decor['lights'] == expected_lights, f'{width}px bulbs: {decor}'
            assert decor['ornaments'] == expected_ornaments, f'{width}px ornaments: {decor}'
            assert decor['rect']['width'] == width, f'{width}px garland width: {decor}'
            assert decor['pointerEvents'] == 'none'
            assert not decor['overflow'], f'horizontal overflow at {width}px'
            page.screenshot(path=f'/tmp/desert-cubs-christmas-nav-{width}.png')

            nav = page.locator('#mainNav')
            assert nav.evaluate('(el) => getComputedStyle(el).position') == 'sticky'
            if width < 1380:
                button = page.locator('#mobileMenuBtn')
                assert button.is_visible(), f'mobile menu toggle not visible at {width}px'
                button.click()
                assert page.locator('#mobileMenu').is_visible(), f'mobile menu did not open at {width}px'
                page.locator('#mobileMenu .dc-mobile-more > summary').click()
                mobile_more = page.locator('#mobileMenu .dc-mobile-more')
                assert mobile_more.get_attribute('open') is not None, f'mobile More failed at {width}px; menu={page.locator("#mobileMenu").get_attribute("class")}, summary={page.locator("#mobileMenu .dc-mobile-more > summary").inner_text()}, box={page.locator("#mobileMenu .dc-mobile-more > summary").bounding_box()}'
                page.locator('#mobileMenu .dc-mobile-more > summary').click()
                page.locator('#mobileMenuBtn').click()
                assert page.locator('#mobileMenu').is_hidden()
            else:
                more = page.locator('.nav-dropdown-btn')
                assert more.is_visible()
                more.click()
                assert more.get_attribute('aria-expanded') == 'true'
                page.wait_for_function("getComputedStyle(document.querySelector('#nav-more-menu')).visibility === 'visible'")
                assert page.locator('#nav-more-menu').evaluate('(el) => getComputedStyle(el).visibility') == 'visible'
                assert page.locator('#nav-more-menu').evaluate('(el) => Number(getComputedStyle(el).zIndex) > Number(getComputedStyle(document.querySelector(".christmas-garland")).zIndex)')

        page.evaluate('window.scrollTo(0, 250)')
        page.wait_for_timeout(120)
        assert page.locator('#mainNav').evaluate('(el) => Math.abs(el.getBoundingClientRect().top) < 1')
        page.emulate_media(reduced_motion='reduce')
        assert page.locator('.christmas-light').first.evaluate('(el) => getComputedStyle(el).animationName') == 'none'
        assert not failed_requests, f'failed asset requests: {failed_requests}'
        print('PASS garland density, layout and reduced-motion behavior at:', ', '.join(map(str, WIDTHS)))
        print('PASS mobile menu, More dropdown, sticky header, no overflow, no failed requests')
        print('screenshots: /tmp/desert-cubs-christmas-nav-{375,430,768,1280,1920}.png')
        browser.close()


if __name__ == '__main__':
    run()
