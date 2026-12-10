"""Focused browser checks for the December 2026 seasonal layer.

Run against a local Flask server with:
    python3 tests/browser_christmas_theme.py http://127.0.0.1:5011
"""
import json
import sys
from playwright.sync_api import sync_playwright


BASE_URL = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:5011'
WIDTHS = (375, 430, 768, 1024, 1280, 1440, 1920)


def run():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 1000}, device_scale_factor=1)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        response = page.goto(BASE_URL, wait_until='networkidle')
        assert response and response.status == 200
        assert page.locator('html').get_attribute('data-christmas-active') == 'true'
        assert page.locator('.christmas-greeting').count() == 1
        assert page.locator('#christmasSnowfall').count() == 1
        assert page.locator('.christmas-mascot img').evaluate('(img) => img.complete && img.naturalWidth === 418')
        assert page.locator('.christmas-mascot source[media="(prefers-reduced-motion: no-preference)"][type="image/webp"]').get_attribute('srcset').endswith('-animated.webp')
        webp_mascot = page.locator('.christmas-mascot img')
        webp_first = webp_mascot.screenshot()
        page.wait_for_timeout(220)
        webp_second = webp_mascot.screenshot()
        animated_format = 'webp' if webp_first != webp_second else 'gif'
        if animated_format == 'gif':
            page.evaluate('''() => {
                const probe = document.createElement('img'); probe.id = 'gifAnimationProbe';
                probe.src = '/static/img/christmas-2026/mascot-christmas-animated.gif';
                probe.style.cssText = 'position:fixed;left:0;top:0;width:100px;height:150px;z-index:10000';
                document.body.append(probe);
            }''')
            gif_probe = page.locator('#gifAnimationProbe')
            gif_probe.wait_for()
            page.wait_for_function("document.querySelector('#gifAnimationProbe').complete")
            gif_first = gif_probe.screenshot()
            page.wait_for_timeout(220)
            gif_second = gif_probe.screenshot()
            assert gif_first != gif_second, 'animated WebP and GIF did not advance in the browser'
            page.evaluate("document.querySelector('#gifAnimationProbe').remove()")
        page.locator('.christmas-mascot img').evaluate('''img => {
            const canvas = document.createElement('canvas'); canvas.width = img.naturalWidth; canvas.height = img.naturalHeight;
            const context = canvas.getContext('2d'); context.drawImage(img, 0, 0);
            window.__mascotAlpha = context.getImageData(0, 0, 1, 1).data[3];
        }''')
        assert page.evaluate('window.__mascotAlpha') == 0, 'animated mascot transparency was not retained'
        assert page.locator('.dc-mascot').evaluate('(node) => getComputedStyle(node).visibility === "hidden"')
        assert page.locator('.btn-pay').get_attribute('href') == 'https://www.desertcubs-admin.app'
        assert page.locator('.dc-button-gold').first.get_attribute('href').startswith('https://www.desertcubs-admin.app/kiosk/register')
        nav_labels = [label.strip().title() for label in page.locator('.dc-nav-primary a.nav-link').all_inner_texts()]
        assert nav_labels == [
            'Home', 'Locations', 'Tours', 'Coaching & Player Pathway', 'Blog'
        ], f'navigation labels changed or reordered: {nav_labels}'

        for width in WIDTHS:
            page.set_viewport_size({'width': width, 'height': 900})
            page.wait_for_timeout(100)
            metrics = page.evaluate('''() => ({
                width: innerWidth,
                scrollWidth: document.documentElement.scrollWidth,
                nav: getComputedStyle(document.querySelector('#mainNav')).position,
                mascot: (() => { const r = document.querySelector('.christmas-mascot').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.right), Math.round(r.bottom)]; })(),
                greeting: (() => { const r = document.querySelector('.christmas-greeting').getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; })()
            })''')
            assert metrics['scrollWidth'] <= width + 1, f'horizontal overflow at {width}px: {metrics}'
            assert metrics['mascot'][0] > 0, f'mascot missing at {width}px'
            assert metrics['mascot'][1] < width, f'mascot extends past viewport at {width}px'
        page.set_viewport_size({'width': 1440, 'height': 1000})
        page.screenshot(path='/tmp/desert-cubs-christmas-desktop.png', full_page=False)
        page.set_viewport_size({'width': 375, 'height': 812})
        page.screenshot(path='/tmp/desert-cubs-christmas-mobile.png', full_page=False)

        canvas_count = page.evaluate('''async () => {
            window.__testTabHidden = false;
            Object.defineProperty(document, 'hidden', { configurable: true, get: () => window.__testTabHidden });
            for (let i = 0; i < 4; i++) {
                window.__testTabHidden = true;
                document.dispatchEvent(new Event('visibilitychange'));
                await new Promise(resolve => setTimeout(resolve, 30));
                window.__testTabHidden = false;
                document.dispatchEvent(new Event('visibilitychange'));
                await new Promise(resolve => setTimeout(resolve, 30));
            }
            return document.querySelectorAll('#christmasSnowfall').length;
        }''')
        assert canvas_count == 1, f'tab visibility changes left {canvas_count} snow canvases'

        page.emulate_media(reduced_motion='reduce')
        page.reload(wait_until='networkidle')
        current_src = page.locator('.christmas-mascot img').evaluate('(img) => img.currentSrc')
        assert current_src.endswith('/mascot-christmas-static.webp'), f'reduced motion did not select static fallback: {current_src}'
        assert page.locator('#christmasSnowfall').count() == 0

        page.route('**/api/seasonal-theme-status', lambda route: route.fulfill(
            status=200, content_type='application/json', body=json.dumps({'active': False, 'remaining_ms': 0})
        ))
        page.evaluate('document.dispatchEvent(new Event("visibilitychange"))')
        page.wait_for_function('!document.documentElement.hasAttribute("data-christmas-active")')
        page.wait_for_timeout(150)
        assert page.locator('.christmas-greeting').count() == 0
        assert page.locator('.christmas-mascot').count() == 0
        mascot_state = page.locator('[data-mascot]').evaluate('''(node) => ({
            visibility: getComputedStyle(node).visibility,
            inlineVisibility: node.style.visibility,
            root: document.documentElement.getAttribute('data-christmas-active'),
            seasonalLink: document.querySelector('#christmas2026Stylesheet')?.outerHTML || null,
            seasonalLinks: [...document.querySelectorAll('link[rel="stylesheet"]')].map(l => l.href).filter(h => h.includes('christmas')),
            matches: node.matches('html[data-christmas-active="true"] [data-mascot]'),
            ancestors: [node, node.parentElement, node.parentElement?.parentElement, document.body, document.documentElement].map(el => [el?.tagName, el?.className, getComputedStyle(el).visibility]),
            styleRules: [...document.styleSheets].flatMap(s => { try { return [...s.cssRules]; } catch (_) { return []; } }).filter(r => r.selectorText?.includes('data-mascot')).map(r => r.cssText)
        })''')
        assert mascot_state['visibility'] != 'hidden', f'original mascot not visible after expiry: {mascot_state}'
        assert page.locator('[data-mascot] video').count() == 1
        assert not errors, f'page errors: {errors}'

        print('PASS mascot animation source in browser:', animated_format)
        print('PASS seasonal hero, assets, header links, registration/payment links')
        print('PASS responsive widths:', ', '.join(map(str, WIDTHS)))
        print('PASS snowfall pauses and resumes without duplicate canvases')
        print('PASS reduced-motion static mascot and snowfall suppression')
        print('PASS server status expiry removes seasonal UI and restores original mascot')
        print('screenshots: /tmp/desert-cubs-christmas-desktop.png, /tmp/desert-cubs-christmas-mobile.png')
        browser.close()


if __name__ == '__main__':
    run()
