"""Exercise the public compilation ledger, tier routing and local brief delivery."""
from pathlib import Path
import functools, http.server, json, os, re, threading
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / 'seven-eighty-three-website'
PREVIEWS = Path(os.environ.get('PREVIEW_DIR', '/tmp/lab783-compilation-previews'))
PREVIEWS.mkdir(parents=True, exist_ok=True)
ROUTE = '/foundry/compilation/'

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{server.server_port}'

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for width in [390, 899, 900, 1200, 1440, 2048]:
        context = browser.new_context(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
        page = context.new_page(); errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(BASE + ROUTE); page.evaluate('document.fonts.ready')
        assert page.locator('h1').count() == 1
        assert page.locator('#engagements article').count() == 4
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        assert page.locator('[data-export-brief]').is_visible()
        assert page.locator('#compilation-tier').input_value() == '01'
        if width >= 1200:
            assert page.locator('#outputs .p-cells').evaluate('(e)=>getComputedStyle(e).gridTemplateColumns.split(" ").length') == 3
        if width in [390, 1440, 2048]:
            page.screenshot(path=str(PREVIEWS / f'compilation-{width}.png'))
            page.locator('#engagements').evaluate('(e)=>e.scrollIntoView({block:"start"})')
            page.screenshot(path=str(PREVIEWS / f'engagements-{width}.png'))
            page.locator('#scope').evaluate('(e)=>e.scrollIntoView({block:"start"})')
            page.screenshot(path=str(PREVIEWS / f'intake-{width}.png'))
        assert not errors, errors
        context.close()
    page = browser.new_page(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
    page.add_init_script('window.drafts=[];window.open=(...args)=>{window.drafts.push(args);return null}')
    for tier in ['01', '02', '03', '04']:
        page.goto(BASE + ROUTE + '?tier=' + tier)
        assert page.locator('#compilation-tier').input_value() == tier
    page.goto(BASE + ROUTE + '?tier=unexpected')
    assert page.locator('#compilation-tier').input_value() == '01'
    page.goto(BASE + ROUTE + '?tier=04')
    page.locator('[data-compilation-tier="02"]').click()
    assert page.locator('#compilation-tier').input_value() == '02'
    assert page.evaluate('location.hash') == '#compilation-intake'
    page.go_back()
    assert page.url == BASE + ROUTE + '?tier=04'
    page.locator('.skip-link').focus(); page.keyboard.press('Enter')
    assert page.evaluate('document.activeElement.id') == 'main-content'
    form = page.locator('#compilation-intake')
    form.locator('button[type="submit"]').click()
    assert page.evaluate('window.drafts.length') == 0
    values = {
        '#compilation-name': 'Alex Principal & Architect',
        '#compilation-organization': 'Example Entity',
        '#compilation-email': 'alex@example.com',
        '#compilation-timeline': 'March, after scope approval',
        '#compilation-summary': 'A company thesis with pricing & workflow requirements.\nCustomer pipeline: confirmed.',
    }
    for selector, value in values.items(): page.locator(selector).fill(value)
    page.locator('#compilation-tier').select_option('03')
    page.locator('#compilation-email').fill('invalid-email')
    form.locator('button[type="submit"]').click()
    assert page.evaluate('window.drafts.length') == 0
    page.locator('#compilation-email').fill('alex@example.com')
    page.locator('#compilation-name').fill('   ')
    form.locator('button[type="submit"]').click()
    assert page.evaluate('window.drafts.length') == 0
    page.locator('#compilation-name').fill(values['#compilation-name'])
    form.locator('button[type="submit"]').click()
    drafts = page.evaluate('window.drafts'); assert len(drafts) == 1
    uri, target, features = drafts[0]
    u = urlsplit(uri); query = parse_qs(u.query)
    assert u.scheme == 'mailto' and u.path == 'hello@seveneightythree.com'
    assert '783-TCC-2026 | Tier 03 | Example Entity' == query['subject'][0]
    assert values['#compilation-summary'] in query['body'][0]
    assert 'Work Email:\nalex@example.com' in query['body'][0]
    assert target == '_blank' and features == 'noopener'
    with page.expect_download() as downloaded:
        page.locator('[data-export-brief]').click()
    download = downloaded.value
    assert download.suggested_filename == '783-TCC-2026-brief.json'
    record = json.loads(Path(download.path()).read_text())
    assert record['document_id'] == '783-TCC-2026'
    assert record['parameters']['Selected Tier'] == '03'
    assert record['parameters']['Work Email'] == 'alex@example.com'
    assert record['parameters']['Core Problem / Thesis Summary'] == values['#compilation-summary']
    assert page.evaluate('window.drafts.length') == 1
    assert page.locator('#compilation-email').input_value() == 'alex@example.com'
    assert 'exported' in form.locator('[role="status"]').inner_text()
    page.emulate_media(reduced_motion='no-preference')
    page.emulate_media(reduced_motion='reduce')
    assert form.is_visible()
    for width in [390, 1440, 2048]:
        context = browser.new_context(java_script_enabled=False, viewport={'width': width, 'height': 900})
        page = context.new_page(); page.goto(BASE + ROUTE)
        form = page.locator('#compilation-intake')
        assert form.get_attribute('action').startswith('mailto:hello@seveneightythree.com?subject=783-TCC-2026')
        assert form.locator('input[required],select[required],textarea[required]').count() == 6
        assert not page.locator('[data-export-brief]').is_visible()
        assert page.locator('h1').is_visible()
        page.locator('a[data-compilation-tier="01"]').first.click()
        assert page.evaluate('location.hash') == '#compilation-intake'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        context.close()
    browser.close()
server.shutdown()
print('PASS compilation: six viewport widths, four tier routes, native history, keyboard access, validation, mail draft, JSON download, reduced motion and no-JavaScript delivery.')
