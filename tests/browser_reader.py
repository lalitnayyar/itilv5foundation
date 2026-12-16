#!/usr/bin/env python3
"""Independent v2.0.5 Topic reader (Option 2) browser regressions.

Run ONLY after the parent has completed the UI and rebuilt dist/index.html:
    python3 tests/browser_reader.py --engine chromium --screenshots
    python3 tests/browser_reader.py --engine firefox
    python3 tests/browser_reader.py --engine webkit

This script never builds, edits source/data, invokes other tests, or changes Git.
It serves dist on an ephemeral loopback port, creates a fresh context for each
of 12 scenarios, closes every context/server, and writes results even on failure.
Expected normal runtime is under 90 seconds per engine; a hard suite budget stops
new scenarios at 82 seconds and interrupts an outstanding operation at 86 seconds.
Screenshots are actual app views, opt-in, and Chromium-only.

Selector contract (parent may adapt fallback selectors after UI integration):
  #tabs > [data-tab]: home,map,reader,outline,practice,mock,glossary,coverage
  #topic-reader, #reader-topic-list, #reader-topic-search, #reader-article
  Navigator buttons/options: [data-reader-topic="<real topic id>"]
  Section jump buttons: [data-reader-section=concept|examples|exam|questions|notes]
  Article sections: #reader-section-<section> (or section[data-reader-section])
  Chapter SELECT: #reader-chapter-picker; scope SELECT: #reader-scope (chapter/all).
  Combined chapter/all SELECT fallbacks: #reader-chapter-filter / #reader-chapter /
    #reader-chapter-select / #topic-reader #chapter-filter
  Index toggle: #reader-topic-index > summary / #reader-index-toggle /
    [data-action=reader-index-toggle] /
    [data-action=reader-topics] / [aria-controls=reader-topic-list]
  Previous/next: [data-reader-prev]/[data-reader-next], or
    [data-action=reader-prev]/[data-action=reader-next]
  Section jump: [data-reader-jump="section"] / [data-reader-section-jump] /
    [data-reader-target], or an anchor linking to that real section's id
  Existing shared controls: data-complete, data-review, data-bookmark, data-note,
    data-answer + data-option, data-reveal, data-reset-question, data-topic-quiz,
    data-read, #progress-file, data-action=export-progress.
Optional ATLAS_TEST.reader.state() hook is recorded, not required. Lexical app
bindings provide the real-data oracle, as in browser_mindmap.py. Map fixture
setup uses existing helpers; all reader interactions use normal visible controls
(no force clicks, invented topics, injected content, or scripted question answers).
Original map regression suites remain the parent's separate responsibility.
"""
import argparse
import functools
import http.server
import json
from pathlib import Path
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
SECTIONS = ['concept', 'examples', 'exam', 'questions', 'notes']
CHAPTER_SELECTORS = [
    '#reader-chapter-filter', '#reader-chapter', '#reader-chapter-select',
    '#topic-reader #chapter-filter',
]
INDEX_TOGGLES = [
    '#reader-topic-index > summary',
    '#reader-index-toggle', '#topic-reader [data-action="reader-index-toggle"]',
    '#topic-reader [data-action="reader-topics"]',
    '#topic-reader [aria-controls="reader-topic-list"]',
]

# Observe existing APIs only: no new database, request or executable hostile input.
WATCH_APIS = r"""(() => {
    window.__readerSWCalls = 0; window.__readerDBNames = [];
    try { const sw = navigator.serviceWorker;
        if (sw) { const register = sw.register.bind(sw);
            sw.register = (...args) => { window.__readerSWCalls++; return register(...args); }; }
    } catch (_) {}
    try { const db = window.indexedDB, open = db.open.bind(db);
        db.open = (...args) => { window.__readerDBNames.push(String(args[0])); return open(...args); };
    } catch (_) {}
})();"""

MAP_STATE = """() => ({focus:focusNode?.id || null, selected:selected?.id || null,
    expanded:[...expanded].sort(), zoom, panX, panY, activeChapter,
    logical:positions.map(p=>p.n.id), edges:mapEdges.length})"""
STUDY_STATE = """() => ({reviewed:[...reviewed].sort(), answers:{...answers},
    bookmarks:[...bookmarks].sort(), notes:{...notes}, activity:JSON.parse(JSON.stringify(activity))})"""
READER_STATE = """() => {
    const hook = window.ATLAS_TEST?.reader?.state;
    return typeof hook === 'function' ? hook() : {
        topicId:typeof readerTopicId === 'undefined' ? null : readerTopicId,
        chapterId:typeof readerChapterId === 'undefined' ? null : readerChapterId};
}"""
INDEX_IDS = """() => [...document.querySelectorAll('#reader-topic-list [data-reader-topic]')]
    .map(e=>e.dataset.readerTopic)"""
ARTICLE_ORACLE = r"""id => {
    const entry=topicMap.get(id), t=entry.topic, ch=entry.chapter;
    const text = html => { const el=document.createElement('div'); el.innerHTML=html;
        return el.textContent.replace(/\s+/gu,' ').trim(); };
    return {id,title:t.title,definition:t.definition,points:t.points||[],
        examples:(t.examples||[]).map(e=>({raw:e,text:text(exampleHTML(e))})),
        acronyms:(t.abbreviations||[]).map(a=>({raw:a,text:text(acronymHTML(a))})),
        exam:t.exam||{},sourceLines:t.sourceLines||'',
        corrections:(ch.corrections||[]).map(c=>({raw:c,text:text(correctionHTML(c))})),
        sources:ch.sources||[], children:(t.children||[]).map(c=>({id:c.id,title:c.title})),
        questions:(t.exam?.questions||[]).map((q,i)=>({qid:id+'-q'+i,raw:q,
            html:questionHTML({...q,qid:id+'-q'+i},true)}))};
}"""
GEOMETRY = r"""() => {
    const root=document.querySelector('#topic-reader'), a=document.querySelector('#reader-article');
    const r=a.getBoundingClientRect(), rr=root.getBoundingClientRect();
    const paragraphs=[...a.querySelectorAll('#reader-section-concept .reader-definition, #reader-section-concept > p:not(.reader-source-note), #reader-section-concept > ul > li, section[data-reader-section="concept"] p:not(.reader-source-note), section[data-reader-section="concept"] li')]
        .filter(e=>e.getClientRects().length && e.textContent.trim());
    if (!paragraphs.length) throw Error('No visible article definition/key-point text');
    const fonts=paragraphs.map(e=>parseFloat(getComputedStyle(e).fontSize));
    if (Math.min(...fonts)<17) throw Error('Article body font below 17px: '+JSON.stringify(fonts));
    if (r.width < (innerWidth<500 ? innerWidth*.80 : innerWidth<900 ? innerWidth*.70 : 500))
        throw Error('Article is a narrow inspector, not a usable reader: '+r.width);
    if (r.left < -1 || r.right > innerWidth+1 || rr.left < -1 || rr.right>innerWidth+1)
        throw Error('Reader/article exceeds horizontal viewport');
    for (const e of [document.documentElement,document.body,root,a])
        if(e.scrollWidth>e.clientWidth+1) throw Error('Horizontal overflow: '+(e.id||e.tagName));
    const nav=[...document.querySelectorAll('#tabs [data-tab]')];
    if(nav.length!==8) throw Error('Expected exactly eight primary navigation controls');
    for(const b of nav) { const n=b.getBoundingClientRect(), s=getComputedStyle(b);
        if(n.width<=0 || n.height<=0 || n.left< -1 || n.right>innerWidth+1 ||
           n.top< -1 || n.bottom>innerHeight+1 || s.visibility==='hidden' || s.display==='none')
            throw Error('Primary navigation inaccessible: '+b.dataset.tab);
        const hit=document.elementFromPoint(n.left+n.width/2,n.top+n.height/2);
        if(!hit || !b.contains(hit)) throw Error('Primary navigation covered: '+b.dataset.tab);
    }
    return {viewport:{width:innerWidth,height:innerHeight},articleWidth:r.width,
        articleHeight:r.height,minBodyFont:Math.min(...fonts),navCount:nav.length,
        rootWidth:rr.width,documentOverflow:document.documentElement.scrollWidth-innerWidth};
}"""
DARK_CONTRAST = r"""() => {
    const p=[...document.querySelectorAll('#reader-section-concept p, #reader-article section[data-reader-section="concept"] p')]
        .find(e=>e.getClientRects().length);
    if(!p) throw Error('No paragraph available for contrast check');
    const rgb=s => { const m=s.match(/[\d.]+/g); return m ? m.map(Number) : null; };
    const composite=(fg,bg) => { const a=fg[3]===undefined?1:fg[3];
        return fg.slice(0,3).map((c,i)=>c*a+bg[i]*(1-a)); };
    let bg=[255,255,255], chain=[];
    for(let el=p;el;el=el.parentElement)chain.push(el);
    chain.reverse().forEach(el=>{const c=rgb(getComputedStyle(el).backgroundColor);if(c)bg=composite(c,bg);});
    const fg=composite(rgb(getComputedStyle(p).color),bg);
    const lum=c=>c.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
        .reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
    const a=lum(fg),b=lum(bg), ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
    if(ratio<4.5)throw Error('Dark article text contrast below 4.5:1: '+ratio);
    return {foreground:fg,background:bg,ratio};
}"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def compact(text):
    return ' '.join(str(text or '').split())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--engine', choices=['chromium', 'firefox', 'webkit'], default='chromium')
    parser.add_argument('--screenshots', action='store_true', help='Capture four actual reader screenshots (Chromium only)')
    args = parser.parse_args()
    if args.screenshots and args.engine != 'chromium':
        parser.error('--screenshots is reserved for Chromium')
    results = {'engine': args.engine, 'checks': [], 'errors': [], 'measurements': {}}
    started = time.monotonic()
    deadline = started + 82
    server = thread = browser = None
    interrupted = False

    def interrupt(_signum, _frame):
        nonlocal interrupted
        interrupted = True
        raise TimeoutError('Topic reader suite exceeded its 86-second hard budget')

    previous_alarm = signal.signal(signal.SIGALRM, interrupt)
    signal.setitimer(signal.ITIMER_REAL, 86)
    try:
        entry = DIST / 'index.html'
        if not entry.is_file():
            raise RuntimeError('Missing dist/index.html: parent must build the completed v2.0.5 reader UI first')
        built = entry.read_text()
        if not all(token in built for token in ['topic-reader', 'reader-topic-list', 'reader-article']):
            raise RuntimeError('Stale/incomplete dist/index.html: do not run until the completed Topic reader UI is built')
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
                    raise TimeoutError('Suite budget exhausted; remaining scenarios were not run')

            def settle(pg):
                budget()
                pg.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')

            def ready(pg):
                pg.wait_for_function('window.ATLAS_TEST !== undefined')
                # Await BOTH before the first snapshot: avoids the initial save-status race.
                pg.evaluate('async () => { await ATLAS_STORAGE.ready; await ATLAS_STORAGE.flush(); }')
                settle(pg)

            def flush(pg):
                pg.evaluate('async () => { await ATLAS_STORAGE.ready; await ATLAS_STORAGE.flush(); }')
                settle(pg)

            def load(pg, file=False):
                budget()
                pg.goto(entry.as_uri() if file else url, wait_until='load', timeout=7000)
                ready(pg)

            def shot(pg, name):
                if args.screenshots:
                    folder = ROOT / 'docs' / 'screenshots'
                    folder.mkdir(parents=True, exist_ok=True)
                    pg.screenshot(path=str(folder / name), animations='disabled', timeout=3000)

            def visible(pg, selectors, required=True):
                for selector in selectors:
                    loc = pg.locator(selector).filter(visible=True)
                    if loc.count():
                        return loc.first
                if required:
                    controls = pg.locator('#topic-reader button, #topic-reader select, #topic-reader a').evaluate_all(
                        '(els)=>els.map(e=>({tag:e.tagName,id:e.id,attrs:{...e.dataset},text:e.textContent.trim().slice(0,100)}))')
                    raise AssertionError('No visible control matching ' + repr(selectors) + '; observed=' + json.dumps(controls)[:5000])
                return None

            def tab(pg, name):
                pg.locator(f'#tabs [data-tab="{name}"]').click()
                pg.wait_for_function('(name)=>activeTab===name', arg=name)
                settle(pg)

            def assert_reader(pg, tid=None):
                assert pg.locator('#topic-reader').is_visible(), 'Reader view is not visible'
                assert pg.locator('#reader-article').is_visible(), 'Reader article is not visible'
                assert pg.evaluate('activeTab') == 'reader'
                assert pg.locator('#topic-reader svg').count() == 0, 'Topic reader must not be an SVG/map view'
                assert not pg.locator('#inspector').is_visible(), 'Legacy narrow inspector is visible in reader'
                if tid:
                    title = pg.evaluate('(id)=>topicMap.get(id).topic.title', tid)
                    assert compact(title) in compact(pg.locator('#reader-article').inner_text()), 'Wrong article title: ' + tid
                    state = pg.evaluate(READER_STATE)
                    actual = state.get('topicId', state.get('readerTopicId', state.get('id')))
                    if actual is not None:
                        assert actual == tid, f'Reader topic state mismatch: {state}'

            def open_reader(pg):
                tab(pg, 'reader')
                pg.wait_for_selector('#reader-article', state='visible')
                assert_reader(pg)

            def article_section(pg, name):
                return pg.locator(f'#reader-article #reader-section-{name}, #reader-article section[data-reader-section="{name}"]')

            def index(pg):
                listing = pg.locator('#reader-topic-list')
                if not listing.is_visible():
                    visible(pg, INDEX_TOGGLES).click()
                    listing.wait_for(state='visible')
                    settle(pg)
                return listing

            def scope(pg, chapter='all', required=False):
                # Current UI separates the real chapter picker from chapter/all scope.
                # Changing either can re-render a mobile <details>, so reopen normally.
                index(pg)
                separate = pg.locator('#reader-scope')
                picker = pg.locator('#reader-chapter-picker')
                if separate.count() and picker.count():
                    if chapter == 'all':
                        separate.select_option('all')
                    else:
                        values = picker.locator('option').evaluate_all('(els)=>els.map(e=>e.value)')
                        assert chapter in values, 'Real chapter missing from reader picker: ' + chapter
                        picker.select_option(chapter)
                        index(pg)
                        separate.select_option('chapter')
                    settle(pg)
                    index(pg)
                    return True
                control = visible(pg, CHAPTER_SELECTORS, required=required)
                if control is None:
                    return False
                assert control.evaluate('(e)=>e.tagName') == 'SELECT', 'Reader chapter scope must use a selectable native control'
                values = control.locator('option').evaluate_all('(els)=>els.map(e=>({value:e.value,text:e.textContent}))')
                value = chapter
                if chapter == 'all':
                    candidates = [v['value'] for v in values if v['value'] in ('all', '') or 'all' in v['text'].lower() or 'whole course' in v['text'].lower()]
                    assert candidates, 'Reader scope has no all-chapters option'
                    value = candidates[0]
                else:
                    assert chapter in [v['value'] for v in values], 'Real chapter missing from scope: ' + chapter
                control.select_option(value)
                settle(pg)
                index(pg)
                return True

            def select_topic(pg, tid, reset=True):
                index(pg)
                if reset:
                    pg.locator('#reader-topic-search').fill('')
                    scope(pg)
                index(pg)
                button = pg.locator('#reader-topic-list ' + f'[data-reader-topic={json.dumps(tid)}]').first
                button.wait_for(state='visible')
                if button.evaluate('(e)=>e.tagName') == 'OPTION':
                    parent = button.locator('..')
                    parent.select_option(button.get_attribute('value'))
                else:
                    button.click()
                settle(pg)
                assert_reader(pg, tid)

            def source_complete(pg, tid):
                select_topic(pg, tid)
                expected = pg.evaluate(ARTICLE_ORACLE, tid)
                article = pg.locator('#reader-article')
                # text_content includes authored <details> (not just the initial viewport).
                full = compact(article.text_content())
                concept = compact(article_section(pg, 'concept').text_content())
                for text in [expected['title'], expected['definition'], *expected['points']]:
                    assert compact(text) in (full if text == expected['title'] else concept), 'Missing full concept text: ' + str(text)[:140]
                for section in SECTIONS:
                    assert article_section(pg, section).count() == 1, 'Missing/duplicate article section: ' + section
                for item in expected['examples']:
                    for field in ['title', 'scenario', 'lesson']:
                        assert compact(item['raw'][field]) in full, 'Incomplete real example: ' + field
                    assert item['text'] in full, 'Article diverges from shared exampleHTML helper'
                for item in expected['acronyms']:
                    for field in ['term', 'full', 'meaning', 'memory']:
                        if item['raw'].get(field):
                            assert compact(item['raw'][field]) in full, 'Incomplete acronym: ' + field
                    assert item['text'] in full, 'Article diverges from shared acronymHTML helper'
                for field in ['alert', 'trap']:
                    if expected['exam'].get(field):
                        assert compact(expected['exam'][field]) in full, 'Exam text truncated: ' + field
                if expected['sourceLines']:
                    assert expected['sourceLines'] in full, 'Original transcript-line attribution omitted'
                cards = article.locator('[data-question-card]')
                assert cards.count() == len(expected['questions']), 'Not every direct topic question is rendered'
                for question in expected['questions']:
                    card = article.locator(f'[data-question-card={json.dumps(question["qid"])}]')
                    assert compact(question['raw']['q']) in compact(card.text_content())
                    for option in question['raw']['options']:
                        assert compact(option) in compact(card.text_content()), 'Question option truncated'
                    equal = card.evaluate('''(e,html)=>{const t=document.createElement('template');t.innerHTML=html;
                        const clone=e.cloneNode(true);clone.removeAttribute('data-reader-answer');
                        return clone.isEqualNode(t.content.firstElementChild);}''', question['html'])
                    assert equal, 'Reader card must reuse global questionHTML with the existing qid: ' + question['qid']
                for correction in expected['corrections']:
                    for field in ['claim', 'guidance']:
                        assert compact(correction['raw'][field]) in full, 'Chapter clarification missing: ' + field
                for source in expected['sources']:
                    assert compact(source['label']) in full, 'Applicable chapter source label omitted'
                    if source.get('url'):
                        assert article.locator(f'a[href={json.dumps(source["url"])}]').count(), 'Applicable real source URL omitted'
                return {'id': tid, 'title': expected['title'], 'points': len(expected['points']),
                        'examples': len(expected['examples']), 'questions': len(expected['questions']),
                        'acronyms': len(expected['acronyms']), 'clarifications': len(expected['corrections'])}

            def scenario(name, fn, viewport=None, file=False):
                ctx = None
                runtime_errors = []
                began = time.monotonic()
                try:
                    budget()
                    size = viewport or DESKTOP
                    ctx = browser.new_context(viewport=size, has_touch=size['width'] < 900,
                                              accept_downloads=True, color_scheme='light', reduced_motion='reduce')
                    ctx.set_default_timeout(1800)
                    ctx.set_default_navigation_timeout(7000)
                    ctx.add_init_script(WATCH_APIS)
                    pg = ctx.new_page()
                    pg.on('pageerror', lambda e: runtime_errors.append(str(e)))
                    load(pg, file=file)
                    fn(pg)
                    if runtime_errors:
                        raise AssertionError('Browser runtime errors: ' + '; '.join(runtime_errors))
                    results['checks'].append(name)
                    print('PASS:', args.engine, name, flush=True)
                except Exception as exc:
                    results['errors'].append({'scenario': name, 'error': str(exc), 'runtime_errors': runtime_errors,
                                              'traceback': traceback.format_exc(limit=5)})
                    print('FAIL:', args.engine, name, str(exc), flush=True)
                finally:
                    results['measurements'].setdefault('scenario_seconds', {})[name] = round(time.monotonic() - began, 3)
                    if ctx is not None:
                        ctx.close()

            def nav_follow(pg):
                assert pg.locator('#tabs [data-tab]').evaluate_all('(els)=>els.map(e=>e.dataset.tab)') == NAV, 'Incorrect eight-tab order'
                assert pg.evaluate('allTopics.length') == 1041, 'Real dataset does not contain all 1041 topics'
                assert pg.evaluate('ATLAS_TEST.topics') == pg.evaluate('allTopics.length')
                before = pg.evaluate(STUDY_STATE)
                tab(pg, 'map')
                tid = pg.evaluate('allTopics.find(t=>t.topic.children?.length).topic.id')
                pg.evaluate('(id)=>showInspector(nodeMap.get(id))', tid)
                settle(pg)
                map_before = pg.evaluate(MAP_STATE)
                open_reader(pg)
                assert_reader(pg, tid)
                assert pg.evaluate(MAP_STATE) == map_before, 'Opening reader changed map state'
                assert pg.evaluate(STUDY_STATE) == before, 'Reading invented study progress'
                results['measurements']['desktop'] = pg.evaluate(GEOMETRY)
                shot(pg, 'topic-reader-desktop.png')
                flush(pg)
                pg.reload(wait_until='load')
                ready(pg)
                assert pg.evaluate('selected===null'), 'Reload fixture must have no selected map topic'
                assert pg.evaluate('lastTopic') == tid
                open_reader(pg)
                assert_reader(pg, tid)
                assert pg.evaluate(STUDY_STATE) == before
                results['measurements']['reader_state'] = pg.evaluate(READER_STATE)

            scenario('01 eight-tab order; real 1041-topic dataset; reader follows map selection and persisted last topic without completion', nav_follow)

            def full_article(pg):
                open_reader(pg)
                fixtures = pg.evaluate('''() => {
                    const longest=allTopics.reduce((a,b)=>a.topic.title.length>b.topic.title.length?a:b);
                    const richest=allTopics.reduce((a,b)=>{
                        const score=t=>(t.topic.points?.length||0)+(t.topic.examples?.length||0)*4+
                            (t.topic.abbreviations?.length||0)*5+(t.topic.exam?.questions?.length||0)*3;
                        return score(a)>score(b)?a:b;});
                    const corrected=allTopics.find(t=>t.chapter.corrections?.length);
                    return [...new Set([allTopics[0].topic.id,longest.topic.id,richest.topic.id,corrected.topic.id])];
                }''')
                results['measurements']['article_fixtures'] = [source_complete(pg, tid) for tid in fixtures]
                assert pg.evaluate('[...reviewed]') == []
                assert pg.evaluate('Object.keys(answers)') == []
                questions = article_section(pg, 'questions')
                questions.scroll_into_view_if_needed()
                shot(pg, 'topic-reader-questions-desktop.png')
                reveal = pg.locator('#reader-article [data-reveal]').first
                if reveal.count():
                    qid = reveal.get_attribute('data-reveal')
                    reveal.click()
                    explanation = pg.evaluate('(id)=>findQuestion(id).explanation', qid)
                    assert compact(explanation) in compact(pg.locator('#reader-article').text_content())
                assert pg.evaluate('[...reviewed]') == [] and pg.evaluate('Object.keys(answers)') == []

            scenario('02 source-complete full-text article, real examples/acronyms/clarifications/sources and every shared-helper question; reveal is not completion', full_article)

            def search_and_index(pg):
                open_reader(pg)
                index(pg)
                has_scope = scope(pg)
                all_ids = pg.evaluate('allTopics.map(t=>t.topic.id)')
                pg.wait_for_function('() => document.querySelectorAll("#reader-topic-list [data-reader-topic]").length===allTopics.length')
                ids = pg.evaluate(INDEX_IDS)
                assert len(ids) == len(set(ids)) == 1041 and set(ids) == set(all_ids), 'Navigator caps/duplicates/loses real topics'
                if has_scope:
                    chapters = pg.evaluate('DATA.chapters.map(c=>c.id)')
                    reached = set()
                    for ch in chapters:
                        budget()
                        scope(pg, ch, required=True)
                        expected = pg.evaluate('(id)=>allTopics.filter(t=>t.chapter.id===id).map(t=>t.topic.id)', ch)
                        pg.wait_for_function('(ids)=>{const a=[...document.querySelectorAll("#reader-topic-list [data-reader-topic]")].map(e=>e.dataset.readerTopic);return a.length===ids.length&&ids.every(id=>a.includes(id));}', arg=expected)
                        actual = pg.evaluate(INDEX_IDS)
                        assert set(actual) == set(expected), 'Chapter navigator does not match real topics: ' + ch
                        reached.update(actual)
                    assert reached == set(all_ids), 'Not all 1041 topics are reachable through chapter scope'
                    scope(pg)
                search = pg.locator('#reader-topic-search')
                search.fill('management')
                expected = pg.evaluate('allTopics.filter(t=>JSON.stringify(t.topic).toLowerCase().includes("management")).map(t=>t.topic.id)')
                pg.wait_for_function('(ids)=>{const a=[...document.querySelectorAll("#reader-topic-list [data-reader-topic]")].map(e=>e.dataset.readerTopic);return ids.every(id=>a.includes(id))&&a.length<allTopics.length;}', arg=expected)
                found = pg.evaluate(INDEX_IDS)
                assert set(expected) <= set(found), 'Search omitted matching full-text topics'
                if has_scope:
                    ch = pg.evaluate('allTopics.find(t=>JSON.stringify(t.topic).toLowerCase().includes("management")).chapter.id')
                    scope(pg, ch, required=True)
                    search.fill('management')
                    assert pg.evaluate('([ids,ch])=>ids.every(id=>topicMap.get(id).chapter.id===ch)', [pg.evaluate(INDEX_IDS), ch]), 'Chapter search leaks other chapters'
                    scope(pg)
                # A real example/point/question/acronym phrase must find its owner, not only titles.
                fixtures = pg.evaluate('''() => {
                    const pick=fn=>{const t=allTopics.find(t=>fn(t.topic));return {id:t.topic.id,q:fn(t.topic)};};
                    return [pick(t=>t.definition),pick(t=>t.points?.[0]),
                        pick(t=>t.examples?.[0]?.scenario),pick(t=>t.exam?.questions?.[0]?.q),
                        pick(t=>t.abbreviations?.[0]?.full)];
                }''')
                for f in fixtures:
                    budget()
                    search.fill(f['q'])
                    pg.wait_for_function('(id)=>[...document.querySelectorAll("#reader-topic-list [data-reader-topic]")].some(e=>e.dataset.readerTopic===id)', arg=f['id'])
                long_topic = pg.evaluate('allTopics.reduce((a,b)=>a.topic.title.length>b.topic.title.length?a:b).topic')
                search.fill(long_topic['title'])
                button = pg.locator(f'#reader-topic-list [data-reader-topic={json.dumps(long_topic["id"])}]')
                button.wait_for(state='visible')
                assert compact(long_topic['title']) in compact(button.text_content()), 'Navigator truncates long real title'
                select_topic(pg, long_topic['id'], reset=False)
                index(pg)
                search.fill('__reader_no_such_topic_9c784__')
                pg.wait_for_function('document.querySelectorAll("#reader-topic-list [data-reader-topic]").length===0')
                assert compact(pg.locator('#reader-topic-list').text_content()), 'Empty search must have a helpful visible state'
                fingerprint = pg.evaluate('JSON.stringify(DATA)')
                hostile = '<script>reader-literal</script><img data-reader-hostile="literal">&\"\''
                search.fill(hostile)
                assert search.input_value() == hostile
                assert pg.locator('#topic-reader script, #topic-reader [data-reader-hostile]').count() == 0, 'Literal search was interpreted as HTML'
                assert pg.evaluate('JSON.stringify(DATA)') == fingerprint, 'Search mutated real content'
                search.fill('')
                pg.wait_for_function('document.querySelectorAll("#reader-topic-list [data-reader-topic]").length===allTopics.length')
                results['measurements']['navigator'] = {'topics': len(ids), 'chapterScopes': 16 if has_scope else 0,
                                                       'managementMatches': len(found), 'longTitleLength': len(long_topic['title'])}

            scenario('03 all 1041 topics reachable, chapter/all scopes, full-text search, empty/reset, complete long title and literal hostile input escaping', search_and_index)

            def isolation_and_relations(pg):
                tab(pg, 'map')
                parent = pg.evaluate('allTopics.find(t=>t.topic.children?.length).topic.id')
                pg.evaluate('id=>focusBranch(nodeMap.get(id))', parent)
                settle(pg)
                pg.evaluate('()=>{zoom=.73;panX=41;panY=-27;applyTransform();}')
                flush(pg)
                snapshot = pg.evaluate(MAP_STATE)
                open_reader(pg)
                assert_reader(pg, parent)
                child = pg.evaluate('(id)=>topicMap.get(id).topic.children[0].id', parent)
                link = visible(pg, [f'#reader-article [data-reader-topic={json.dumps(child)}]',
                                    f'#reader-article [data-read={json.dumps(child)}]'])
                link.click()
                settle(pg)
                assert_reader(pg, child)
                assert pg.evaluate(MAP_STATE) == snapshot, 'Child link changed hidden map state'
                # Prev/next are genuine adjacent navigator topics; no invented circular semantics.
                ids = pg.evaluate('allTopics.map(t=>t.topic.id)')
                select_topic(pg, ids[1])
                for direction, target in [('next', ids[2]), ('prev', ids[1])]:
                    visible(pg, [f'#topic-reader [data-reader-{direction}]',
                                 f'#topic-reader [data-action="reader-{direction}"]']).click()
                    settle(pg)
                    assert_reader(pg, target)
                for section in SECTIONS:
                    target = article_section(pg, section)
                    target_id = target.get_attribute('id')
                    candidates = [f'#topic-reader button[data-reader-section="{section}"]',
                                  f'#topic-reader [data-reader-jump="{section}"]',
                                  f'#topic-reader [data-reader-section-jump="{section}"]',
                                  f'#topic-reader [data-reader-target="{section}"]']
                    if target_id:
                        candidates.append(f'#topic-reader a[href={json.dumps("#" + target_id)}]')
                    visible(pg, candidates).click()
                    settle(pg)
                    assert target.is_visible()
                    pg.wait_for_function('''id=>{const e=document.getElementById(id);if(!e)return false;
                        const r=e.getBoundingClientRect();return r.top<innerHeight&&r.bottom>0;}''', arg=target_id)
                    rect = target.bounding_box()
                    assert rect and rect['y'] < pg.viewport_size['height'] and rect['y'] + rect['height'] > 0, 'Section jump did not scroll to its real section: ' + section
                index(pg)
                ch = pg.evaluate('DATA.chapters[1].id')
                if not scope(pg, ch):
                    visible(pg, [f'#topic-reader [data-reader-chapter={json.dumps(ch)}]',
                                 f'#chapter-list [data-chapter={json.dumps(ch)}]']).click()
                settle(pg)
                assert_reader(pg)
                assert pg.evaluate(MAP_STATE) == snapshot, 'Reader chapter/topic/navigation mutated map focus, selection, expansion, camera or logical nodes'
                assert pg.evaluate('[...reviewed]') == []
                tab(pg, 'map')
                assert pg.locator('#map-svg').is_visible() and pg.locator('#map-svg').count() == 1
                assert pg.evaluate('Number.isFinite(zoom)&&Number.isFinite(panX)&&Number.isFinite(panY)&&zoom>0')
                # DO NOT compare the old camera after returning: renderMapViewFit intentionally resets it.

            scenario('04 real child/prev/next/section jumps and chapter selection stay in reader; hidden map state is unchanged while active; normal map return', isolation_and_relations)

            def completion(pg):
                open_reader(pg)
                manual = pg.evaluate('allTopics[0].topic.id')
                select_topic(pg, manual)
                complete = pg.locator(f'#reader-article .topic-completion [data-complete={json.dumps(manual)}]')
                if not complete.count():
                    complete = pg.locator(f'#reader-article [data-complete={json.dumps(manual)}]').first
                complete.click()
                assert pg.evaluate('(id)=>reviewed.has(id)', manual)
                assert 'Completed' in pg.locator('#reader-article').inner_text(), 'Article completion status is stale'
                visible(pg, [f'#reader-article [data-review={json.dumps(manual)}]',
                             f'#topic-reader [data-review={json.dumps(manual)}]']).click()
                assert pg.evaluate('[...reviewed]') == []
                complete = pg.locator(f'#reader-article [data-complete={json.dumps(manual)}]').first
                complete.click()
                fixture = pg.evaluate('''id=>{const t=allTopics.find(t=>t.topic.id!==id&&t.node.parent?.type==='topic'&&t.topic.exam.questions.length>1);
                    const f=t||allTopics.find(t=>t.topic.id!==id&&t.topic.exam.questions.length>1);
                    return {id:f.topic.id,parent:f.node.parent?.type==='topic'?f.node.parent.id:null,questions:f.topic.exam.questions};}''', manual)
                tid = fixture['id']
                select_topic(pg, tid)
                assert pg.evaluate('(id)=>!reviewed.has(id)', tid)
                count = len(fixture['questions'])
                for i, q in enumerate(fixture['questions']):
                    qid = tid + '-q' + str(i)
                    chosen = (q['answer'] + 1) % len(q['options']) if i == 0 else q['answer']
                    pg.locator(f'#reader-article [data-answer={json.dumps(qid)}][data-option="{chosen}"]').click()
                    assert pg.evaluate('(id)=>reviewed.has(id)', tid) == (i == count - 1), 'Auto-completion must require every DIRECT submitted question'
                    assert pg.evaluate('(qid)=>answers[qid]', qid) == chosen
                    status = compact(pg.locator('#reader-article .topic-completion').inner_text())
                    assert f'{i + 1} / {count}' in status, 'Article attempted-question count did not update immediately'
                assert pg.locator(f'#reader-article [data-question-card={json.dumps(tid + "-q0")}] .q-feedback.bad').count() == 1, 'Wrong review attempt must remain incorrect, not mastery'
                assert sorted(pg.evaluate('[...reviewed]')) == sorted([manual, tid])
                if fixture['parent'] and fixture['parent'] != manual:
                    assert pg.evaluate('(id)=>!reviewed.has(id)', fixture['parent']), 'Child completion incorrectly completed its parent'
                pg.locator(f'#reader-article [data-reset-question={json.dumps(tid + "-q0")}]').click()
                pg.locator(f'#reader-article [data-answer={json.dumps(tid + "-q0")}][data-option="{fixture["questions"][0]["answer"]}"]').click()
                assert pg.evaluate('(id)=>todayActivity().topics.filter(t=>t===id).length', tid) == 1, 'Repeated attempt duplicated completion activity'
                flush(pg)
                tab(pg, 'home')
                assert '2 / 1041' in pg.locator('.home-progress-note').inner_text()
                results['measurements']['completion'] = {'manual': manual, 'automatic': tid, 'directQuestions': count}

            scenario('05 manual complete/undo and all-direct-question automatic review, wrong attempt not mastery, immediate article counts, child isolation and shared home progress', completion)

            def notes_and_transfer(pg):
                open_reader(pg)
                tid = pg.evaluate('allTopics[0].topic.id')
                select_topic(pg, tid)
                note = pg.locator(f'#reader-article [data-note={json.dumps(tid)}]')
                note.click()
                note.evaluate('(e)=>{window.__readerOriginalNote=e;}')
                pg.keyboard.insert_text('Reader note: cursor must remain here.')
                pg.keyboard.press('Home')
                pg.keyboard.press('ArrowRight')
                cursor = note.evaluate('(e)=>({start:e.selectionStart,end:e.selectionEnd})')
                flush(pg)
                assert note.evaluate('(e)=>e===window.__readerOriginalNote&&document.activeElement===e'), 'Autosave replaced textarea or stole focus'
                assert note.evaluate('(e)=>({start:e.selectionStart,end:e.selectionEnd})') == cursor, 'Autosave moved the note cursor'
                pg.keyboard.insert_text('persisted ')
                saved_note = note.input_value()
                assert pg.evaluate('(id)=>notes[id]', tid) == saved_note
                visible(pg, [f'#reader-article [data-bookmark={json.dumps(tid)}]',
                             f'#topic-reader [data-bookmark={json.dumps(tid)}]']).click()
                assert pg.evaluate('(id)=>bookmarks.has(id)', tid)
                pg.locator(f'#reader-article [data-complete={json.dumps(tid)}]').first.click()
                q = pg.evaluate('(id)=>topicMap.get(id).topic.exam.questions[0]', tid)
                pg.locator(f'#reader-article [data-answer={json.dumps(tid + "-q0")}][data-option="{(q["answer"] + 1) % len(q["options"])}"]').click()
                flush(pg)
                pg.reload(wait_until='load')
                ready(pg)
                open_reader(pg)
                select_topic(pg, tid)
                assert pg.locator(f'#reader-article [data-note={json.dumps(tid)}]').input_value() == saved_note
                assert pg.evaluate('(id)=>bookmarks.has(id)&&reviewed.has(id)', tid)
                assert pg.evaluate('(id)=>answers[id+"-q0"]!==undefined', tid)
                tab(pg, 'home')
                with pg.expect_download(timeout=2500) as event:
                    pg.locator('[data-action="export-progress"]').filter(visible=True).first.click()
                with tempfile.TemporaryDirectory(prefix='atlas-reader-export-') as temp:
                    export_path = Path(temp) / 'study.json'
                    event.value.save_as(str(export_path))
                    exported = json.loads(export_path.read_text())
                assert exported['notes'][tid] == saved_note and tid in exported['bookmarks'] and tid in exported['reviewed']
                assert tid + '-q0' in exported['answers']
                # Import through the existing global file control, not a new reader database.
                exported['notes'][tid] = saved_note + ' Imported using the existing state format.'
                pg.locator('#progress-file').set_input_files({'name': 'reader-study.json', 'mimeType': 'application/json',
                                                            'buffer': json.dumps(exported).encode()})
                pg.wait_for_function('([id,text])=>notes[id]===text', arg=[tid, exported['notes'][tid]])
                flush(pg)
                open_reader(pg)
                select_topic(pg, tid)
                assert pg.locator(f'#reader-article [data-note={json.dumps(tid)}]').input_value() == exported['notes'][tid]
                assert pg.evaluate('(id)=>bookmarks.has(id)&&reviewed.has(id)', tid)
                db_names = pg.evaluate('window.__readerDBNames')
                assert set(db_names) <= {'itil-atlas-progress'}, 'Reader opened an extra database: ' + repr(db_names)
                assert pg.evaluate('ATLAS_STORAGE.get("lalit-itil-notes",{})')[tid] == exported['notes'][tid]
                results['measurements']['storage'] = {'databaseNames': sorted(set(db_names)), 'status': pg.evaluate('ATLAS_STORAGE.status()')}

            scenario('06 notes autosave preserves textarea/focus/cursor; bookmarks/questions/completion survive reload and existing export/import without extra database', notes_and_transfer)

            def practice(pg):
                open_reader(pg)
                tid = pg.evaluate('allTopics.find(t=>t.topic.children?.length).topic.id')
                select_topic(pg, tid)
                pg.locator(f'#reader-article [data-topic-quiz={json.dumps(tid)}]').click()
                pg.wait_for_function('activeTab==="practice"')
                assert pg.locator('#quiz-scope').input_value() == 'selected'
                expected = pg.evaluate('''id=>{const ids=new Set();walk(nodeMap.get(id),n=>{if(n.type==='topic')ids.add(n.id)});
                    return allQuestions.filter(q=>ids.has(q.topic.id)).map(q=>q.qid).sort();}''', tid)
                assert pg.evaluate('[...quizOrder].sort()') == expected, 'Practice did not use real selected topic-and-child question pool'
                qid = pg.locator('#view [data-question-card]').first.get_attribute('data-question-card')
                practice_tid = pg.evaluate('(id)=>findQuestion(id).topic.id', qid)
                pg.locator(f'#view [data-read={json.dumps(practice_tid)}]').first.click()
                pg.wait_for_function('activeTab==="reader"')
                assert_reader(pg, practice_tid)
                assert pg.evaluate('[...reviewed]') == [] and pg.evaluate('Object.keys(answers)') == []
                tab(pg, 'practice')
                assert pg.locator('#view [data-question-card]').count() == 1
                tab(pg, 'reader')
                assert_reader(pg)
                results['measurements']['practicePool'] = len(expected)

            scenario('07 Practice topic uses the genuine selected-topic/child pool; practice topic link returns to reader without progress or runtime errors', practice)

            def responsive(pg, name, capture=False):
                open_reader(pg)
                long_id = pg.evaluate('allTopics.reduce((a,b)=>a.topic.title.length>b.topic.title.length?a:b).topic.id')
                index(pg)
                select_topic(pg, long_id)
                if pg.viewport_size['width'] <= 850:
                    assert not pg.locator('#reader-topic-list').is_visible(), 'Mobile/tablet index remains open after topic selection'
                    index(pg)
                    assert pg.locator('#reader-topic-list').is_visible(), 'Mobile topic picker did not open'
                    select_topic(pg, long_id, reset=False)
                    assert not pg.locator('#reader-topic-list').is_visible(), 'Selected mobile topic did not dismiss picker'
                assert_reader(pg, long_id)
                results['measurements'][name] = pg.evaluate(GEOMETRY)
                assert compact(pg.evaluate('(id)=>topicMap.get(id).topic.title', long_id)) in compact(pg.locator('#reader-article').text_content())
                if capture:
                    shot(pg, 'topic-reader-mobile.png')
                # Every nav control is genuinely hit-testable, not only present in DOM.
                for name in NAV:
                    button = pg.locator(f'#tabs [data-tab="{name}"]')
                    assert button.is_visible() and button.is_enabled()
                assert pg.evaluate('[...reviewed]') == []

            scenario('08 compact desktop 1280x720: usable full-size article, eight accessible tabs, full long title and zero horizontal overflow',
                     lambda pg: responsive(pg, 'desktop_1280'), viewport={'width': 1280, 'height': 720})
            scenario('09 tablet 768x1024: reader index opens and dismisses on selection, readable article and all eight accessible tabs without overflow',
                     lambda pg: responsive(pg, 'tablet_768'), viewport={'width': 768, 'height': 1024})
            scenario('10 mobile 390x844: topic picker opens/selects/dismisses; usable >=17px article, full title, eight accessible tabs and no overflow',
                     lambda pg: responsive(pg, 'mobile_390', capture=True), viewport={'width': 390, 'height': 844})

            def dark(pg):
                open_reader(pg)
                tid = pg.evaluate('allTopics[0].topic.id')
                select_topic(pg, tid)
                if pg.evaluate('document.documentElement.dataset.theme') != 'dark':
                    pg.locator('#theme-button').click()
                assert pg.evaluate('document.documentElement.dataset.theme') == 'dark'
                settle(pg)
                results['measurements']['dark_desktop'] = pg.evaluate(GEOMETRY)
                results['measurements']['dark_contrast'] = pg.evaluate(DARK_CONTRAST)
                shot(pg, 'topic-reader-dark-desktop.png')
                flush(pg)
                pg.reload(wait_until='load')
                ready(pg)
                assert pg.evaluate('document.documentElement.dataset.theme') == 'dark'
                open_reader(pg)
                assert_reader(pg, tid)
                assert pg.evaluate('[...reviewed]') == []

            scenario('11 dark desktop 1536x1050: readable themed article, >=4.5:1 body contrast, geometry and persisted theme without progress', dark)

            def standalone(pg):
                assert pg.evaluate('location.protocol') == 'file:'
                open_reader(pg)
                tid = pg.evaluate('allTopics[0].topic.id')
                select_topic(pg, tid)
                assert_reader(pg, tid)
                assert pg.locator('#reader-article [data-question-card]').count() == pg.evaluate('(id)=>topicMap.get(id).topic.exam.questions.length', tid)
                pg.locator(f'#reader-article [data-note={json.dumps(tid)}]').fill('Standalone file reader note')
                flush(pg)
                tab(pg, 'map')
                assert pg.locator('#map-svg').is_visible()
                tab(pg, 'reader')
                assert_reader(pg)
                assert pg.evaluate('window.__readerSWCalls') == 0, 'file:// attempted service-worker registration'
                assert pg.evaluate('''() => {try{return !navigator.serviceWorker||!navigator.serviceWorker.controller;}catch(_){return true;}}''')
                assert set(pg.evaluate('window.__readerDBNames')) <= {'itil-atlas-progress'}
                assert pg.evaluate('[...reviewed]') == []
                results['measurements']['file_storage'] = pg.evaluate('ATLAS_STORAGE.status()')

            scenario('12 standalone file:// reader uses real content/questions/notes and map return without service-worker registration/controller or a new database', standalone, file=True)
            browser.close()
            browser = None
    except Exception as exc:
        results['errors'].append({'scenario': 'startup_or_suite', 'error': str(exc), 'traceback': traceback.format_exc(limit=5)})
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_alarm)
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
        results['duration_seconds'] = round(time.monotonic() - started, 2)
        results['measurements']['suiteBudgetSeconds'] = 86
        DIST.mkdir(parents=True, exist_ok=True)
        output = DIST / f'reader-{args.engine}-results.json'
        output.write_text(json.dumps(results, indent=2) + '\n')
        print(json.dumps(results, indent=2), flush=True)
    return 1 if results['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
