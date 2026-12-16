#!/usr/bin/env python3
"""Independent Mock test browser regressions (write first; run after final build).

    python3 tests/browser_mock.py --engine chromium --screenshots
    python3 tests/browser_mock.py --engine firefox
    python3 tests/browser_mock.py --engine webkit

This file never builds, invokes core/unit tests, edits app/data, or changes Git.
It self-hosts dist on an ephemeral loopback port and closes each independent
scenario's context, browser, server and temporary download directory. JSON is
written to dist/mock-<engine>-results.json even on failure. The suite stops
starting scenarios after 112 seconds and interrupts operations at 120 seconds.
Screenshots are actual views of the supplied paper, opt-in and Chromium-only.

Fixture setup uses ONLY an exported real attempt and the public mock controller's
importState helper. Scoring is always triggered through the visible submit and
native confirm dialog. The answer key is a test oracle, never injected into UI.
Selectors, epoch-millisecond deadline and paginated-review contracts were checked
against src/mock-test.js before execution; this does not imply tests were run.
"""
import argparse
import copy
import functools
import http.server
import json
from pathlib import Path
import re
import signal
import tempfile
import threading
import time
import traceback

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'
DESKTOP = {'width': 1536, 'height': 1050}
NAV = ['home', 'map', 'reader', 'outline', 'practice', 'mock', 'glossary', 'coverage']
KEY = 'lalit-itil-mock-tests'
BLOCK_LOCAL = "Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Blocked by test','SecurityError')}});"
BLOCK_BOTH = BLOCK_LOCAL + "Object.defineProperty(window,'indexedDB',{get(){throw new DOMException('Blocked by test','SecurityError')}});"
STUDY_STATE = """() => ({reviewed:[...reviewed].sort(), answers:{...answers},
    bookmarks:[...bookmarks].sort(), notes:{...notes}, activity:JSON.parse(JSON.stringify(activity))})"""
WATCH_APIS = r"""(() => {
    window.__mockSWCalls=0; window.__mockDBNames=[];
    try { const sw=navigator.serviceWorker; if(sw) {
        const original=sw.register.bind(sw); sw.register=(...args)=>{
            window.__mockSWCalls++;return original(...args);}; } } catch(_) {}
    try { const db=window.indexedDB, open=db.open.bind(db);
        db.open=(...args)=>{window.__mockDBNames.push(String(args[0]));return open(...args);}; } catch(_) {}
})();"""
LAYOUT = r"""() => {
    const root=document.querySelector('#mock-test'), q=document.querySelector('#mock-question');
    const b=root.getBoundingClientRect(), r=q.getBoundingClientRect();
    if(b.left< -1||b.right>innerWidth+1||r.left< -1||r.right>innerWidth+1)
        throw Error('Mock root/question extends outside the viewport');
    if(r.width<(innerWidth<500?innerWidth*.80:innerWidth<900?innerWidth*.65:500))
        throw Error('Mock question is too narrow: '+r.width);
    for(const e of [document.documentElement,document.body,root,q])
        if(e.scrollWidth>e.clientWidth+1) throw Error('Horizontal overflow: '+(e.id||e.tagName));
    const texts=[...q.querySelectorAll('h2,li,[data-mock-option]')]
        .filter(e=>e.getClientRects().length&&e.textContent.trim());
    if(!texts.length) throw Error('No readable mock question/option text found');
    const fonts=texts.map(e=>parseFloat(getComputedStyle(e).fontSize));
    if(Math.min(...fonts)<17) throw Error('Mock question/option text below 17px: '+JSON.stringify(fonts));
    return {viewport:{width:innerWidth,height:innerHeight},rootWidth:b.width,
        questionWidth:r.width,minBodyFont:Math.min(...fonts),
        documentOverflow:document.documentElement.scrollWidth-innerWidth};
}"""
CONTRAST = r"""() => {
    const q=document.querySelector('#mock-question');
    const p=[...q.querySelectorAll('h2,[data-mock-option]')].find(e=>e.getClientRects().length);
    if(!p) throw Error('No mock text for contrast check');
    const rgb=s=>{const m=s.match(/[\d.]+/g);return m?m.map(Number):null;};
    const over=(fg,bg)=>{const a=fg[3]===undefined?1:fg[3];return fg.slice(0,3).map((c,i)=>c*a+bg[i]*(1-a));};
    let bg=[255,255,255], chain=[]; for(let e=p;e;e=e.parentElement)chain.push(e);
    chain.reverse().forEach(e=>{const c=rgb(getComputedStyle(e).backgroundColor);if(c)bg=over(c,bg);});
    const fg=over(rgb(getComputedStyle(p).color),bg);
    const lum=c=>c.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
        .reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
    const ratio=(Math.max(lum(fg),lum(bg))+.05)/(Math.min(lum(fg),lum(bg))+.05);
    if(ratio<4.5)throw Error('Mock text contrast below 4.5:1: '+ratio);
    return {foreground:fg,background:bg,ratio};
}"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def compact(value):
    return ' '.join(str(value or '').split())


def contains_text(haystack, needle, description):
    assert compact(needle) in compact(haystack), description + ': ' + str(needle)[:160]


def mock_payload(value):
    """Find the actual mock envelope without assuming the app export field name."""
    if isinstance(value, dict):
        if value.get('bankId') == 'attached-mock-01' and 'history' in value and 'active' in value:
            return value
        for child in value.values():
            found = mock_payload(child)
            if found is not None:
                return found
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--engine', choices=['chromium', 'firefox', 'webkit'], default='chromium')
    parser.add_argument('--screenshots', action='store_true', help='Capture five real Mock test screenshots (Chromium only)')
    args = parser.parse_args()
    if args.screenshots and args.engine != 'chromium':
        parser.error('--screenshots is reserved for Chromium')
    results = {'engine': args.engine, 'checks': [], 'errors': [], 'measurements': {}}
    began = time.monotonic()
    deadline = began + 112
    server = thread = browser = None
    interrupted = False
    downloads = tempfile.TemporaryDirectory(prefix='atlas-mock-')

    def interrupt(_signum, _frame):
        nonlocal interrupted
        interrupted = True
        raise TimeoutError('Mock browser suite exceeded its 120-second hard budget')

    old_alarm = signal.signal(signal.SIGALRM, interrupt)
    signal.setitimer(signal.ITIMER_REAL, 120)
    try:
        entry = DIST / 'index.html'
        if not entry.is_file():
            raise RuntimeError('Missing dist/index.html: wait for the parent final build before running')
        built = entry.read_text()
        if not all(token in built for token in ['ATLAS_MOCK', 'mock-test', 'mock-question', 'attached-mock-01']):
            raise RuntimeError('Stale/incomplete dist/index.html: parent must build the final Mock module first')
        del built
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(QuietHandler, directory=str(DIST)))
        server.daemon_threads = True
        thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .1}, daemon=True)
        thread.start()
        url = f'http://127.0.0.1:{server.server_port}/index.html'
        with sync_playwright() as p:
            options = {'headless': True, 'timeout': 10000}
            if args.engine == 'chromium' and Path('/usr/bin/chromium').exists():
                options.update(executable_path='/usr/bin/chromium', args=['--no-sandbox', '--disable-dev-shm-usage'])
            browser = getattr(p, args.engine).launch(**options)

            def budget():
                if interrupted or time.monotonic() >= deadline:
                    raise TimeoutError('Suite budget exhausted; remaining scenario was not run')

            def settle(pg):
                budget()
                pg.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')

            def ready(pg):
                pg.wait_for_function('window.ATLAS_TEST?.mock && window.ATLAS_STORAGE')
                pg.evaluate('async () => {await ATLAS_STORAGE.ready;await ATLAS_TEST.mock.ready;await ATLAS_STORAGE.flush();}')
                settle(pg)

            def flush(pg):
                pg.evaluate('async () => {await ATLAS_TEST.mock.ready;await ATLAS_STORAGE.flush();}')
                settle(pg)

            def state(pg):
                return pg.evaluate('() => ATLAS_TEST.mock.state()')

            def exported(pg):
                return pg.evaluate('''async () => {const s=await ATLAS_TEST.mock.exportState();
                    return typeof s==='string'?JSON.parse(s):s;}''')

            def bank(pg):
                return pg.evaluate('DATA.mockExam')

            def tab(pg, name):
                button = pg.locator(f'#tabs [data-tab="{name}"]')
                button.scroll_into_view_if_needed()
                button.click()
                pg.wait_for_function('(name)=>activeTab===name', arg=name)
                settle(pg)

            def action(pg, name):
                control = pg.locator(f'#mock-test [data-mock-action="{name}"]:visible, #mock-submit-dialog [data-mock-action="{name}"]:visible').first
                control.scroll_into_view_if_needed()
                control.click()
                settle(pg)

            def start(pg, shuffle=False):
                tab(pg, 'mock')
                if shuffle:
                    pg.locator('#mock-shuffle').check()
                pg.locator('#mock-start').click()
                pg.locator('#mock-question').wait_for(state='visible')
                settle(pg)
                a = state(pg)['active']
                assert a and len(a['order']) == 40 and len(set(a['order'])) == 40
                assert a['answers'] == {} and a['flags'] == [] and a['index'] == 0, 'New attempt is not clean'
                return a

            def choose(pg, index):
                option = pg.locator(f'#mock-question [data-mock-option="{index}"]').first
                option.scroll_into_view_if_needed()
                if option.evaluate('(e)=>e.tagName==="INPUT" && e.type==="radio"'):
                    option.check()
                else:
                    option.click()
                settle(pg)

            def jump(pg, index):
                button = pg.locator(f'#mock-test [data-mock-jump="{index}"]')
                if not button.is_visible():
                    pg.locator('#mock-test .mock-navigator > summary').click()
                button.scroll_into_view_if_needed()
                button.click()
                settle(pg)
                current = state(pg)['active']
                if current:
                    assert current['index'] == index, 'Question jump did not update index'

            def no_marking(pg):
                root = pg.locator('#mock-test')
                text = compact(root.text_content())
                for q in bank(pg)['questions']:
                    for explanation in q['explanations']:
                        assert compact(explanation) not in text, 'Explanation leaked into active mock DOM: ' + q['id']
                assert not pg.locator('#mock-result:visible, #mock-review:visible').count(), 'Result/review visible before submission'
                assert not pg.locator('#mock-question [data-correct], #mock-question [data-answer], #mock-question [data-mock-correct], #mock-question .correct, #mock-question .incorrect').count(), 'Active question exposes correctness markup'
                qhtml = pg.locator('#mock-question').inner_html()
                assert not re.search(r'\b(?:data-answer-key|data-correct-answer|aria-invalid)=', qhtml), 'Active question exposes marking metadata'

            def native_submit(pg, cancel=False):
                pg.locator('#mock-submit').scroll_into_view_if_needed()
                pg.locator('#mock-submit').click()
                pg.wait_for_function('document.querySelector("#mock-submit-dialog")?.open')
                assert pg.locator('#mock-submit-dialog').evaluate('(d)=>d instanceof HTMLDialogElement && d.matches(":modal")'), 'Submit confirmation is not a native modal'
                assert pg.locator('#mock-submit-dialog').evaluate('(d)=>d.contains(document.activeElement)'), 'Submit modal does not own focus'
                if cancel:
                    action(pg, 'cancel-submit')
                    assert not pg.locator('#mock-submit-dialog').evaluate('(d)=>d.open')
                    assert pg.locator('#mock-question').is_visible()
                    return
                action(pg, 'confirm-submit')
                pg.locator('#mock-result').wait_for(state='visible')
                settle(pg)

            def submitted(pg, attempt_id):
                matches = [a for a in state(pg)['history'] if a['id'] == attempt_id]
                assert len(matches) == 1, 'Submission must appear exactly once in history'
                assert matches[0].get('submittedAt'), 'Submitted history lacks its submission timestamp'
                return matches[0]

            def fixture(pg, correct=0, wrong=0, flagged=None):
                """Modify only answer/flag values on an actual exported clean attempt."""
                payload = exported(pg)
                assert payload['active'] and payload['bankId'] == 'attached-mock-01'
                questions = {q['id']: q for q in bank(pg)['questions']}
                order = payload['active']['order']
                payload['active']['answers'] = {
                    qid: questions[qid]['answer'] if i < correct else (questions[qid]['answer'] + 1) % 4
                    for i, qid in enumerate(order[:correct + wrong])
                }
                payload['active']['flags'] = list(flagged or [])
                pg.evaluate('async s=>await ATLAS_TEST.mock.importState(s)', payload)
                settle(pg)
                tab(pg, 'mock')
                assert state(pg)['active']['answers'] == payload['active']['answers'], 'Fixture import did not restore valid real answers'
                return payload['active']

            def assert_result(pg, correct, percent, passed):
                text = compact(pg.locator('#mock-result').inner_text())
                assert re.search(r'(?<![\d.])' + re.escape(str(percent)) + r'\s*%', text), 'Wrong percent in results: ' + text[:600]
                assert re.search(r'\b' + str(correct) + r'\s*(?:/|out of)\s*40\b', text, re.I), 'Wrong correct/40 result: ' + text[:600]
                if passed:
                    assert 'Personal benchmark met' in text and 'Below your personal benchmark' not in text, '80% must meet benchmark: ' + text[:600]
                else:
                    assert 'Below your personal benchmark' in text, 'Below 80% must not meet benchmark: ' + text[:600]
                return text

            def review(pg):
                action(pg, 'review')
                pg.locator('#mock-review').wait_for(state='visible')
                settle(pg)

            def review_ids(pg, paper):
                # Review intentionally renders one full question at a time. The
                # grid is its complete filtered index, including collapsed DOM.
                order = state(pg)['history'][0]['order']
                indexes = pg.locator('#mock-review [data-mock-jump]').evaluate_all('(els)=>els.map(e=>Number(e.dataset.mockJump))')
                return [order[index] for index in indexes]

            def filter_review(pg, value, expected, paper):
                pg.locator('#mock-review-filter').select_option(value)
                settle(pg)
                actual = review_ids(pg, paper)
                assert set(actual) == set(expected), f'Review {value} filter mismatch: {actual}; expected={expected}'

            def screenshot(pg, name):
                if args.screenshots:
                    folder = ROOT / 'docs' / 'screenshots'
                    folder.mkdir(parents=True, exist_ok=True)
                    pg.screenshot(path=str(folder / name), animations='disabled', timeout=3000)

            def reload(pg):
                flush(pg)
                pg.reload(wait_until='load')
                ready(pg)
                tab(pg, 'mock')

            def global_export(pg):
                # Use the real app download, not an invented export wrapper.
                tab(pg, 'home')
                with pg.expect_download(timeout=3000) as event:
                    pg.locator('[data-action="export-progress"]').first.click()
                path = Path(downloads.name) / ('export-' + str(time.monotonic_ns()) + '.json')
                event.value.save_as(str(path))
                return json.loads(path.read_text())

            def global_import(pg, payload):
                pg.locator('.toast').evaluate_all('(els)=>els.forEach(e=>e.remove())')
                pg.locator('#progress-file').set_input_files({
                    'name': 'mock-study-backup.json', 'mimeType': 'application/json',
                    'buffer': json.dumps(payload).encode()})
                pg.wait_for_function('document.querySelector(".toast") !== null')
                settle(pg)
                return pg.locator('.toast').last.inner_text()

            def reachable_targets(pg, include_options=True):
                selectors = ['#tabs [data-tab]']
                if include_options:
                    selectors += ['#mock-question [data-mock-option]', '#mock-test [data-mock-jump]',
                                  '#mock-submit', '#mock-test [data-mock-action="next"]',
                                  '#mock-test [data-mock-action="flag"]', '#mock-test [data-mock-action="clear"]']
                dimensions = []
                nav_summary = pg.locator('#mock-test .mock-navigator > summary')
                if include_options and nav_summary.is_visible() and not pg.locator('#mock-test .mock-navigator').evaluate('(e)=>e.open'):
                    nav_summary.click()
                for selector in selectors:
                    loc = pg.locator(selector)
                    for i in range(loc.count()):
                        control = loc.nth(i)
                        if not control.is_visible():
                            continue
                        control.scroll_into_view_if_needed()
                        dimensions.append(control.evaluate('''e=>{let target=e;
                            if(e.tagName==='INPUT'&&e.type==='radio')target=e.closest('label')||e.labels?.[0]||e;
                            const r=target.getBoundingClientRect(), x=r.left+r.width/2,y=r.top+r.height/2;
                            if(r.width<43.5||r.height<43.5)throw Error('Touch target below 44px: '+(e.dataset.tab||e.outerHTML.slice(0,100))+' '+r.width+'x'+r.height);
                            if(r.left< -1||r.right>innerWidth+1||r.top< -1||r.bottom>innerHeight+1)
                                throw Error('Target unreachable after scroll_into_view: '+(e.dataset.tab||e.outerHTML.slice(0,100)));
                            const hit=document.elementFromPoint(x,y);if(!hit||!target.contains(hit))throw Error('Target covered: '+e.outerHTML.slice(0,100));
                            return {name:e.dataset.tab||e.dataset.mockAction||e.dataset.mockJump||e.dataset.mockOption||e.id,width:r.width,height:r.height};}'''))
                assert len(pg.locator('#tabs [data-tab]').all()) == 8
                return dimensions

            def scenario(name, fn, viewport=None, init=None, file=False, color='light'):
                ctx = None
                errors, external = [], []
                began_scenario = time.monotonic()
                try:
                    budget()
                    size = viewport or DESKTOP
                    ctx = browser.new_context(viewport=size, has_touch=size['width'] < 900,
                                              accept_downloads=True, color_scheme=color, reduced_motion='reduce')
                    ctx.set_default_timeout(2200)
                    ctx.set_default_navigation_timeout(7000)
                    ctx.add_init_script(WATCH_APIS)
                    if init:
                        ctx.add_init_script(init)
                    pg = ctx.new_page()
                    pg.on('pageerror', lambda e: errors.append(str(e)))
                    def requests(request):
                        if request.url.startswith(('http://', 'https://', 'ws://', 'wss://')) and not request.url.startswith(f'http://127.0.0.1:{server.server_port}/'):
                            external.append(request.url)
                    pg.on('request', requests)
                    pg.goto(entry.as_uri() if file else url, wait_until='load')
                    ready(pg)
                    fn(pg)
                    assert not external, 'Unexpected backend/external request: ' + repr(external)
                    assert not errors, 'Browser runtime errors: ' + '; '.join(errors)
                    results['checks'].append(name)
                    print('PASS:', args.engine, name, flush=True)
                except Exception as exc:
                    results['errors'].append({'scenario': name, 'error': str(exc), 'runtime_errors': errors,
                                              'external_requests': external, 'traceback': traceback.format_exc(limit=6)})
                    print('FAIL:', args.engine, name, str(exc), flush=True)
                finally:
                    results['measurements'].setdefault('scenario_seconds', {})[name] = round(time.monotonic() - began_scenario, 3)
                    if ctx is not None:
                        try:
                            ctx.close()
                        except Exception:
                            pass

            def intro_and_interaction(pg):
                assert pg.locator('#tabs [data-tab]').evaluate_all('(els)=>els.map(e=>e.dataset.tab)') == NAV, 'Incorrect eight-tab order'
                paper = bank(pg)
                assert (paper['id'], paper['revision'], paper['passPercent'], paper['durationMinutes']) == ('attached-mock-01', 1, 80, 60)
                assert [q['id'] for q in paper['questions']] == [f'mock1-q{i:02}' for i in range(1, 41)]
                assert all(len(q['options']) == len(q['explanations']) == 4 and q['answer'] in range(4) for q in paper['questions'])
                assert len(paper['questions'][17]['statements']) == 4 and paper['questions'][27].get('sourceNote')
                # Seed genuinely nonempty Practice progress using an ordinary answer.
                tab(pg, 'practice')
                pg.locator('#view [data-answer][data-option]').first.click()
                before = pg.evaluate(STUDY_STATE)
                assert before['answers'], 'Practice isolation fixture must be nonempty'
                tab(pg, 'mock')
                intro = pg.locator('#mock-test').inner_text()
                assert re.search(r'40\s*(?:questions?|[-–]question)', intro, re.I), 'Intro must explain the 40-question paper'
                assert re.search(r'60\s*(?:minutes?|min)', intro, re.I), 'Intro must explain the 60-minute time limit'
                assert re.search(r'80\s*%', intro), 'Intro must state the 80% benchmark'
                a = start(pg)
                no_marking(pg)
                choose(pg, 0)
                assert state(pg)['active']['answers'][a['order'][0]] == 0
                choose(pg, 1)
                assert state(pg)['active']['answers'][a['order'][0]] == 1
                action(pg, 'flag')
                assert a['order'][0] in state(pg)['active']['flags']
                action(pg, 'flag')
                assert a['order'][0] not in state(pg)['active']['flags']
                action(pg, 'flag')
                action(pg, 'clear')
                assert a['order'][0] not in state(pg)['active']['answers']
                action(pg, 'next')
                assert state(pg)['active']['index'] == 1
                choose(pg, 3)
                action(pg, 'prev')
                assert state(pg)['active']['index'] == 0
                jump(pg, 17)
                q18 = paper['questions'][17]
                qtext = pg.locator('#mock-question').text_content()
                contains_text(qtext, q18['q'], 'Real Q18 wording omitted')
                for statement in q18['statements']:
                    contains_text(qtext, statement, 'Real Q18 statement omitted')
                no_marking(pg)
                assert pg.evaluate(STUDY_STATE) == before, 'Mock interactions modified Practice/course progress'
                results['measurements']['desktop'] = pg.evaluate(LAYOUT)
                screenshot(pg, 'mock-test-desktop.png')
                native_submit(pg, cancel=True)
                assert state(pg)['active']['id'] == a['id'] and state(pg)['history'] == []
                assert pg.evaluate(STUDY_STATE) == before
                flush(pg)
                persisted = pg.evaluate('(key)=>JSON.parse(localStorage.getItem(key))', KEY)
                assert persisted == exported(pg), 'Mock did not persist under its isolated storage key'

            scenario('01 eight tabs; real 40/60/80 intro; no active marking; change/clear/flag/next/prev/jump; Q18 four statements; cancel; Practice isolation', intro_and_interaction)

            def unanswered_submission(pg):
                before = pg.evaluate(STUDY_STATE)
                a = start(pg)
                native_submit(pg, cancel=True)
                assert state(pg)['active']['answers'] == {} and state(pg)['history'] == []
                native_submit(pg)
                assert_result(pg, 0, 0, False)
                frozen = submitted(pg, a['id'])
                # Supplement the real UI submission with the same public reducer
                # handling a duplicate submit event; no synthetic score is used.
                assert pg.evaluate('''() => {const before=ATLAS_TEST.mock.exportState();
                    return JSON.stringify(ATLAS_MOCK.transition(DATA.mockExam,before,{type:'submit'}))===JSON.stringify(before);}'''), 'Repeated submit event changed completed state'
                assert pg.evaluate('''() => {const s=ATLAS_TEST.mock.state();
                    const original=JSON.stringify(s);s.history[0].answers={};s.history.length=0;
                    return JSON.stringify(ATLAS_TEST.mock.state())===original;}'''), 'Caller could mutate live submitted state through a snapshot'
                review(pg)
                paper = bank(pg)
                assert len(review_ids(pg, paper)) == 40
                assert 'unanswered' in pg.locator('#mock-review').inner_text().lower()
                assert not pg.locator('#mock-review [data-mock-option]:enabled').count(), 'Review answers must be immutable'
                reload(pg)
                assert submitted(pg, a['id']) == frozen, 'Revisiting/reloading changed or duplicated a submitted result'
                assert pg.evaluate(STUDY_STATE) == before, 'Submission/review invented course progress'

            scenario('02 unanswered cancel/confirm gives 0/40 and fail; review; duplicate submit idempotent; snapshot/result immutable after reload; no course progress', unanswered_submission)

            def threshold_and_review(pg):
                before = pg.evaluate(STUDY_STATE)
                a = start(pg)
                paper = bank(pg)
                active = fixture(pg, correct=32, wrong=4, flagged=[a['order'][1], a['order'][38]])
                no_marking(pg)
                native_submit(pg)
                result = assert_result(pg, 32, 80, True)
                frozen = submitted(pg, active['id'])
                screenshot(pg, 'mock-test-result-desktop.png')
                review(pg)
                by_id = {q['id']: q for q in paper['questions']}
                for index, qid in enumerate(active['order']):
                    if index:
                        action(pg, 'next')
                    q = by_id[qid]
                    all_text = pg.locator('#mock-question').text_content()
                    assert pg.locator('#mock-question').get_attribute('data-mock-question-id') == qid
                    contains_text(all_text, q['q'], 'Review omitted a real question')
                    for option, explanation in zip(q['options'], q['explanations']):
                        contains_text(all_text, option, 'Review omitted an option')
                        contains_text(all_text, explanation, 'Review omitted per-option rationale')
                    for statement in q.get('statements', []):
                        contains_text(all_text, statement, 'Review omitted a real statement')
                    if q.get('sourceNote'):
                        contains_text(all_text, q['sourceNote'], 'Review omitted Q28 source caveat')
                    chosen = active['answers'].get(qid)
                    verdict = compact(pg.locator('.mock-review-verdict').inner_text())
                    contains_text(verdict, 'Your answer: ' + ('Not answered' if chosen is None else 'ABCD'[chosen]), 'Wrong user-answer label')
                    contains_text(verdict, 'Correct answer: ' + 'ABCD'[q['answer']], 'Wrong correct-answer label')
                    expected_status = 'Unanswered.' if chosen is None else 'Correct.' if chosen == q['answer'] else 'Incorrect.'
                    assert verdict.startswith(expected_status), 'Wrong review marking: ' + verdict
                    assert pg.locator('.mock-review-option.mock-is-correct').count() == 1
                filter_review(pg, 'incorrect', active['order'][32:36], paper)
                filter_review(pg, 'unanswered', active['order'][36:], paper)
                filter_review(pg, 'flagged', active['flags'], paper)
                filter_review(pg, 'all', active['order'], paper)
                assert not pg.locator('#mock-review [data-mock-option]:enabled').count()
                jump(pg, 17)
                screenshot(pg, 'mock-test-review-desktop.png')
                assert submitted(pg, active['id']) == frozen
                action(pg, 'new-attempt')
                fresh = state(pg)['active']
                assert fresh and fresh['id'] != active['id'] and fresh['answers'] == {} and fresh['flags'] == [] and fresh['index'] == 0
                assert submitted(pg, active['id']) == frozen
                assert pg.evaluate(STUDY_STATE) == before
                results['measurements']['threshold_pass'] = {'correct': 32, 'percent': 80, 'resultText': result[:700]}

            scenario('03 exactly 32/40 = 80% pass; all 40 review questions/options/rationales, selected/correct labels, Q18/Q28, four filters; fresh new attempt preserves result', threshold_and_review)

            def below_threshold(pg):
                start(pg)
                a = fixture(pg, correct=31, wrong=9)
                no_marking(pg)
                native_submit(pg)
                text = assert_result(pg, 31, 77.5, False)
                frozen = submitted(pg, a['id'])
                forged = exported(pg)
                forged['history'][0]['result'].update({'correct': 40, 'percent': 100, 'passed': True})
                pg.evaluate('async s=>await ATLAS_TEST.mock.importState(s)', forged)
                settle(pg)
                assert submitted(pg, a['id']) == frozen, 'Imported forged score was trusted instead of recomputed'
                assert_result(pg, 31, 77.5, False)
                results['measurements']['threshold_fail'] = {'correct': 31, 'percent': 77.5, 'resultText': text[:700]}

            scenario('04 exactly 31/40 = 77.5% fails 80% benchmark; imported forged 100% result is recomputed from real answers', below_threshold)

            def resume(pg):
                a = start(pg, shuffle=True)
                choose(pg, 2)
                action(pg, 'flag')
                jump(pg, 27)
                choose(pg, 1)
                before = state(pg)['active']
                timer_before = pg.locator('#mock-timer').inner_text()
                observed = pg.evaluate('Date.now()')
                tab(pg, 'reader')
                assert pg.locator('#reader-article').is_visible()
                pg.wait_for_function('(at)=>Date.now()-at>=1100', arg=observed, timeout=2200)
                tab(pg, 'mock')
                assert pg.locator('#mock-timer').inner_text() != timer_before, 'Countdown paused while away from mock tab'
                reload(pg)
                after = state(pg)['active']
                for key in ['id', 'order', 'answers', 'flags', 'index', 'startedAt', 'deadline']:
                    assert after[key] == before[key], 'Reload changed original active ' + key
                assert a['deadline'] == after['deadline'], 'Reload reset the deadline'
                real_question = next(q for q in bank(pg)['questions'] if q['id'] == after['order'][27])
                contains_text(pg.locator('#mock-question').text_content(), real_question['q'], 'Resume did not reopen current shuffled question')
                results['measurements']['resume'] = {'id': after['id'], 'index': after['index'], 'timerBefore': timer_before, 'timerAfter': pg.locator('#mock-timer').inner_text()}

            scenario('05 active answers/flags/index/original shuffled order/deadline persist; wall-clock timer continues away and across reload', resume)

            def expiration(pg):
                a = start(pg)
                choose(pg, 0)
                payload = exported(pg)
                pg.evaluate('''async s=>{const a=s.active, deadline=Date.now()+650;
                    const encode=(old,n)=>typeof old==='string'?new Date(n).toISOString():n;
                    a.startedAt=encode(a.startedAt,deadline-60*60*1000);
                    a.deadline=encode(a.deadline,deadline);
                    await ATLAS_TEST.mock.importState(s);await ATLAS_STORAGE.flush();}''', payload)
                # Reload verifies persisted near-expiry state, not just a live timer tweak.
                pg.reload(wait_until='load')
                ready(pg)
                tab(pg, 'home')
                pg.wait_for_function('(id)=>ATLAS_TEST.mock.state().history.some(a=>a.id===id)', arg=a['id'], timeout=5000)
                tab(pg, 'mock')
                pg.locator('#mock-result').wait_for(state='visible')
                frozen = submitted(pg, a['id'])
                reload(pg)
                assert submitted(pg, a['id']) == frozen, 'Expiry/reload duplicated or changed the result'
                assert not pg.locator('#mock-question [data-mock-option]:visible').count(), 'Expired attempt still accepts answers'

            scenario('06 persisted near-expiry fixture auto-submits without confirmation on reload/return; result locked and not duplicated', expiration)

            def history_limit(pg):
                start(pg)
                a = fixture(pg, correct=32, wrong=8)
                native_submit(pg)
                submitted(pg, a['id'])
                payload = exported(pg)
                normalized = pg.evaluate('''s=>{const base=s.history[0], now=Date.now();
                    const encode=(old,n)=>typeof old==='string'?new Date(n).toISOString():n;
                    s.active=null;s.history=Array.from({length:13},(_,i)=>{const a=JSON.parse(JSON.stringify(base));
                        a.id='mock-history-'+String(i).padStart(2,'0');
                        a.startedAt=encode(a.startedAt,now-(20-i)*7200000);
                        a.deadline=encode(a.deadline,now-(20-i)*7200000+3600000);
                        a.submittedAt=encode(a.submittedAt,now-(20-i)*7200000+1800000);return a;});return s;}''', payload)
                pg.evaluate('async s=>await ATLAS_TEST.mock.importState(s)', normalized)
                settle(pg)
                history = state(pg)['history']
                assert len(history) == 10 and len({h['id'] for h in history}) == 10, 'History is not bounded to ten unique attempts'
                assert {h['id'] for h in history} == {f'mock-history-{i:02}' for i in range(3, 13)}, 'History dropped recent attempts instead of oldest'
                reload(pg)
                assert {h['id'] for h in state(pg)['history']} == {h['id'] for h in history}

            scenario('07 valid real-paper imported history retains exactly latest ten unique attempts after reload', history_limit)

            def idb_fallback(pg):
                a = start(pg)
                choose(pg, 2)
                action(pg, 'flag')
                jump(pg, 9)
                before = state(pg)['active']
                flush(pg)
                assert pg.evaluate('ATLAS_STORAGE.status().backend') == 'IndexedDB'
                assert pg.evaluate('ATLAS_STORAGE.status().state') == 'saved'
                reload(pg)
                after = state(pg)['active']
                for field in ['id', 'order', 'answers', 'flags', 'index', 'startedAt', 'deadline']:
                    assert after[field] == before[field], 'IndexedDB failed to restore mock ' + field
                assert after['id'] == a['id'] and not pg.locator('#storage-warning').is_visible()
                results['measurements']['idb'] = pg.evaluate('ATLAS_STORAGE.status()')

            scenario('08 denied localStorage uses real IndexedDB; mock answers/flags/order/index/deadline restore on reload', idb_fallback, init=BLOCK_LOCAL)

            def memory_export(pg):
                a = start(pg)
                choose(pg, 1)
                action(pg, 'flag')
                flush(pg)
                assert pg.locator('#storage-warning').is_visible()
                warning = pg.locator('#storage-warning').inner_text()
                assert 'open page' in warning and 'export' in warning.lower()
                assert pg.evaluate('ATLAS_STORAGE.status().state') == 'memory'
                assert 'saved' not in pg.locator('#save-status').inner_text().lower(), 'Memory-only progress falsely claimed saved'
                current = exported(pg)
                downloaded = global_export(pg)
                included = mock_payload(downloaded)
                assert included == current, 'Actual study-progress download omitted or changed mock state'
                assert included['active']['id'] == a['id']
                results['measurements']['memory'] = pg.evaluate('ATLAS_STORAGE.status()')

            scenario('09 both stores denied: honest warning/no saved claim; actual progress-download JSON includes current mock answers and flags', memory_export, init=BLOCK_BOTH)

            def import_safety(pg):
                a = start(pg)
                payload = exported(pg)
                hostile = '<img data-mock-hostile="literal" src=x onerror="window.__mockInjected=1">'
                bad = copy.deepcopy(payload)
                bad['active']['answers'] = {a['order'][0]: 4, a['order'][1]: -1, a['order'][2]: hostile, 'unknown-question': 0}
                bad['active']['flags'] = ['unknown-question', a['order'][0], a['order'][0], hostile]
                bad['active']['index'] = 999999
                bad['active']['unexpectedHTML'] = hostile
                outcome = pg.evaluate('''async s=>{try{return {accepted:await ATLAS_TEST.mock.importState(s)}}
                    catch(e){return {rejected:String(e)}}}''', bad)
                tab(pg, 'mock')
                actual = state(pg)
                if actual['active']:
                    assert set(actual['active']['answers']) <= set(a['order'])
                    assert all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 3 for v in actual['active']['answers'].values())
                    assert set(actual['active']['flags']) <= set(a['order'])
                    assert len(actual['active']['flags']) == len(set(actual['active']['flags']))
                    assert 0 <= actual['active']['index'] < 40
                assert pg.evaluate('window.__mockInjected||0') == 0
                assert not pg.locator('#mock-test [data-mock-hostile], #mock-test script').count(), 'Imported markup entered active DOM'
                for label, change in [('wrong bank', {'bankId': 'unknown-bank'}), ('wrong revision', {'bankRevision': 999}), ('wrong schema', {'schema': 999})]:
                    invalid = copy.deepcopy(payload)
                    invalid.update(change)
                    pg.evaluate('async s=>{try{await ATLAS_TEST.mock.importState(s)}catch(_){}}', invalid)
                    clean = state(pg)
                    assert clean['schema'] == 1 and clean['bankId'] == 'attached-mock-01' and clean['bankRevision'] == 1, label + ' replaced validated envelope'
                    assert all(len(h['order']) == 40 and set(h['order']) == set(a['order']) for h in clean['history'])
                invalid = copy.deepcopy(payload)
                invalid['active']['order'] = [a['order'][0]] * 40
                pg.evaluate('async s=>{try{await ATLAS_TEST.mock.importState(s)}catch(_){}}', invalid)
                clean = state(pg)
                assert not clean['active'] or (len(clean['active']['order']) == len(set(clean['active']['order'])) == 40), 'Duplicate question order was accepted'
                # Also exercise application-native file upload. Invalid mock
                # data must not partially apply otherwise-valid course progress.
                backup = global_export(pg)
                study_before = pg.evaluate(STUDY_STATE)
                mock_before = exported(pg)
                hostile_backup = copy.deepcopy(backup)
                hostile_backup['mockTests']['bankRevision'] = 999
                hostile_backup['reviewed'] = pg.evaluate('[allTopics[0].topic.id]')
                contains_text(global_import(pg, hostile_backup), 'not a valid', 'Bad mock upload did not report invalid backup')
                assert pg.evaluate(STUDY_STATE) == study_before, 'Invalid mock upload partially changed course progress'
                assert exported(pg) == mock_before, 'Invalid upload changed mock state'
                contains_text(global_import(pg, backup), 'imported', 'Valid study upload did not succeed')
                assert exported(pg) == mock_before and pg.evaluate(STUDY_STATE) == study_before, 'Real file-upload round trip changed state'
                results['measurements']['sanitizer'] = {'invalidAnswerImport': outcome, 'remainingHistory': len(clean['history'])}

            scenario('10 invalid answers/flags/index/HTML/envelope/order safe; actual upload rejects bad mock atomically and valid export/upload round trip restores state', import_safety)

            def responsive(pg, size, capture=False):
                start(pg)
                jump(pg, 17)
                no_marking(pg)
                measurements = pg.evaluate(LAYOUT)
                measurements['targets'] = reachable_targets(pg)
                # Horizontal navigation overflow is allowed; every tab must be
                # reachable after normal scroll_into_view, not visible at once.
                for name in NAV:
                    control = pg.locator(f'#tabs [data-tab="{name}"]')
                    control.scroll_into_view_if_needed()
                    assert control.is_visible()
                tab(pg, 'mock')
                pg.locator('#mock-question').scroll_into_view_if_needed()
                if capture:
                    screenshot(pg, 'mock-test-mobile.png')
                native_submit(pg, cancel=True)
                results['measurements'][f'layout_{size["width"]}'] = measurements

            phone360 = {'width': 360, 'height': 800}
            phone390 = {'width': 390, 'height': 844}
            tablet = {'width': 768, 'height': 1024}
            scenario('11 mobile 360: readable Q18, no overflow, >=44px targets; all eight tabs reachable by scrolling; submit dialog usable', lambda pg: responsive(pg, phone360), viewport=phone360)
            scenario('12 mobile 390: readable question, no overflow, >=44px targets and scroll-reachable eight-tab navigation', lambda pg: responsive(pg, phone390, True), viewport=phone390)
            scenario('13 tablet 768: readable question, no overflow, >=44px targets and reachable navigation', lambda pg: responsive(pg, tablet), viewport=tablet)

            def dark(pg):
                start(pg)
                jump(pg, 17)
                if pg.evaluate('document.documentElement.dataset.theme') != 'dark':
                    pg.locator('#theme-button').click()
                settle(pg)
                assert pg.evaluate('document.documentElement.dataset.theme') == 'dark'
                results['measurements']['dark_desktop'] = pg.evaluate(LAYOUT)
                results['measurements']['dark_contrast'] = pg.evaluate(CONTRAST)
                screenshot(pg, 'mock-test-dark-desktop.png')
                reload(pg)
                assert pg.evaluate('document.documentElement.dataset.theme') == 'dark'
                assert state(pg)['active']['index'] == 17

            scenario('14 dark desktop: real Q18, >=17px body, >=4.5:1 contrast, no overflow and persisted theme/attempt', dark)

            def standalone_regression(pg):
                assert pg.evaluate('location.protocol') == 'file:'
                before = pg.evaluate(STUDY_STATE)
                a = start(pg)
                choose(pg, 0)
                action(pg, 'flag')
                tab(pg, 'home')
                assert pg.locator('.home-heading').is_visible()
                tab(pg, 'map')
                assert pg.locator('#map-svg').is_visible() and pg.locator('#map-svg').count() == 1
                assert pg.evaluate('Number.isFinite(zoom)&&zoom>0&&Number.isFinite(panX)&&Number.isFinite(panY)')
                tab(pg, 'reader')
                assert pg.locator('#reader-article').is_visible() and compact(pg.locator('#reader-article').inner_text())
                tab(pg, 'practice')
                assert pg.locator('#view [data-question-card]').count() > 0
                tab(pg, 'mock')
                assert state(pg)['active']['id'] == a['id']
                native_submit(pg)
                assert submitted(pg, a['id'])
                assert pg.evaluate(STUDY_STATE) == before, 'Standalone mock modified course/Practice state'
                assert pg.evaluate('window.__mockSWCalls') == 0, 'file:// registered a service worker'
                assert pg.evaluate('''() => {try{return !navigator.serviceWorker||!navigator.serviceWorker.controller;}catch(_){return true;}}''')
                assert set(pg.evaluate('window.__mockDBNames')) <= {'itil-atlas-progress'}, 'Mock introduced another database'
                results['measurements']['standalone_storage'] = pg.evaluate('ATLAS_STORAGE.status()')

            scenario('15 standalone file:// actual paper submission; no backend/service worker/new database; home/map/reader/Practice remain usable and unchanged', standalone_regression, file=True)
            browser.close()
            browser = None
    except Exception as exc:
        results['errors'].append({'scenario': 'startup_or_suite', 'error': str(exc), 'traceback': traceback.format_exc(limit=6)})
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_alarm)
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass
        if server is not None:
            server.shutdown()
            server.server_close()
        if thread is not None:
            thread.join(timeout=2)
        downloads.cleanup()
        results['duration_seconds'] = round(time.monotonic() - began, 2)
        results['measurements']['suiteBudgetSeconds'] = 120
        DIST.mkdir(parents=True, exist_ok=True)
        output = DIST / f'mock-{args.engine}-results.json'
        output.write_text(json.dumps(results, indent=2) + '\n')
        print(json.dumps(results, indent=2), flush=True)
    return 1 if results['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
