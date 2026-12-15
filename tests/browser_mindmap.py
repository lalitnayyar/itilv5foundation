#!/usr/bin/env python3
"""Independent v2.0.4 mindmap-popup browser regressions.

Run after the parent builds dist/index.html:
    python3 tests/browser_mindmap.py --engine chromium --screenshots
    python3 tests/browser_mindmap.py --engine firefox
    python3 tests/browser_mindmap.py --engine webkit

Each scenario uses a fresh browser context. This script serves only the built
standalone application on an ephemeral loopback port; it never builds the UI.
Screenshots are opt-in and Chromium-only. Results are written even on failure.
"""
import argparse
import functools
import http.server
import json
from pathlib import Path
import threading
import time
import traceback

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'
OPEN = '[data-action="fullscreen"]'
CLOSE = '#map-popup [data-action="map-popup-close"]'
READABLE = '#map-popup [data-action="map-readable"]'
DESKTOP = {'width': 1536, 'height': 1050}
EXPECTED_NODES = 15034

# Use lexical app globals through evaluate, not window properties: let/const
# bindings are intentionally not mirrored onto window in the standalone app.
SAVE_DOM = """() => {
    const ids = ['view', 'map-svg', 'map-transform', 'inspector'];
    const content = el => { const clone = el.cloneNode(true);
        clone.querySelectorAll('[data-storage-note]').forEach(note => note.textContent = '');
        clone.querySelectorAll('[style=""]').forEach(el => el.removeAttribute('style'));
        return clone.innerHTML; };
    window.__mindmapOriginal = {
        elements: ids.map(id => { const el = document.getElementById(id);
            return {id, el, parent: el.parentNode, next: el.nextSibling}; }),
        opener: document.querySelector('[data-action="fullscreen"]'),
        camera: [zoom, panX, panY], focus: focusNode, selected,
        expanded: [...expanded].sort(), inspectorClass: document.getElementById('inspector').className,
        inspectorHTML: content(document.getElementById('inspector')),
        reviewed: [...reviewed].sort(), answers: JSON.stringify(answers)
    };
}"""
SINGLETONS = """() => {
    for (const id of ['view', 'map-svg', 'map-transform', 'inspector', 'map-popup']) {
        if (document.querySelectorAll('#' + id).length !== 1) throw Error('Duplicate/missing #' + id);
    }
    const d = document.getElementById('map-popup');
    if (!(d instanceof HTMLDialogElement) || !d.open || !d.matches(':modal'))
        throw Error('Popup must be a native showModal() dialog');
    if (!d.contains(document.getElementById('map-svg'))) throw Error('Live SVG is not in popup');
    if (!document.getElementById('map-svg').contains(document.getElementById('map-transform')))
        throw Error('Live map transform is detached');
    if (document.fullscreenElement) throw Error('Popup must not depend on native Fullscreen');
    if (window.__mindmapOriginal) for (const s of window.__mindmapOriginal.elements) {
        if (document.getElementById(s.id) !== s.el) throw Error('Recreated #' + s.id);
    }
    return true;
}"""
RESTORED = """() => {
    const s = window.__mindmapOriginal;
    if (document.getElementById('map-popup').open) throw Error('Dialog still open');
    for (const e of s.elements) {
        if (document.querySelectorAll('#' + e.id).length !== 1 || document.getElementById(e.id) !== e.el)
            throw Error('Duplicate/recreated #' + e.id);
        if (!e.el.isConnected || e.el.parentNode !== e.parent || e.el.nextSibling !== e.next)
            throw Error('Original DOM placement not restored: #' + e.id);
    }
    if (document.activeElement !== s.opener) throw Error('Focus did not return to original opener');
    const camera = mapCamera(), lastCamera = window.__mindmapCameraAtClose;
    for (const key of ['zoom', 'x', 'y']) {
        if (Math.abs(camera[key] - lastCamera[key]) > 1e-6)
            throw Error('Current world-space camera not preserved on close: ' + key);
    }
    if (focusNode !== s.focus || selected !== s.selected) throw Error('Focus/selection state changed');
    if (JSON.stringify([...expanded].sort()) !== JSON.stringify(s.expanded)) throw Error('Expansion state changed');
    const inspector = document.getElementById('inspector');
    const clone = inspector.cloneNode(true);
    clone.querySelectorAll('[data-storage-note]').forEach(note => note.textContent = '');
    clone.querySelectorAll('[style=""]').forEach(el => el.removeAttribute('style'));
    if (inspector.className !== s.inspectorClass || clone.innerHTML !== s.inspectorHTML) {
        let at = 0; const current = clone.innerHTML, original = s.inspectorHTML;
        while (at < Math.min(current.length, original.length) && current[at] === original[at]) at++;
        throw Error('Inspector state not restored: ' + JSON.stringify({
            originalClass:s.inspectorClass,currentClass:inspector.className,at,
            original:original.slice(Math.max(0,at-60),at+160),current:current.slice(Math.max(0,at-60),at+160)}));
    }
    if (JSON.stringify([...reviewed].sort()) !== JSON.stringify(s.reviewed) || JSON.stringify(answers) !== s.answers)
        throw Error('Opening/closing popup invented study progress');
    return true;
}"""
BOUNDS = """() => {
    const d = document.getElementById('map-popup'), b = d.getBoundingClientRect();
    const svg = document.getElementById('map-svg').getBoundingClientRect();
    const close = d.querySelector('[data-action="map-popup-close"]').getBoundingClientRect();
    const readable = d.querySelector('[data-action="map-readable"]').getBoundingClientRect();
    const inside = r => r.width > 0 && r.height > 0 && r.left >= -1 && r.top >= -1
        && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1;
    if (b.width < innerWidth * .95 || b.height < innerHeight * .80)
        throw Error('Popup is not near-full viewport: ' + JSON.stringify({width:b.width,height:b.height}));
    if (!inside(b) || !inside(close) || !inside(readable)) throw Error('Popup/controls exceed viewport');
    if (svg.width < 100 || svg.height < 150) throw Error('No usable map canvas');
    if (document.documentElement.scrollWidth > innerWidth + 1 || document.body.scrollWidth > innerWidth + 1)
        throw Error('Horizontal body overflow');
    if (d.scrollWidth > d.clientWidth + 1) throw Error('Horizontal popup overflow');
    return {width:b.width,height:b.height,canvasWidth:svg.width,canvasHeight:svg.height};
}"""
LABEL_BOUNDS = """id => {
    const n = nodeMap.get(id), g = [...document.querySelectorAll('.map-node')].find(g => g.dataset.node === id);
    if (!g) throw Error('Chosen long-label node not painted: ' + id);
    const texts = [...g.querySelectorAll('text')].filter(t => !t.closest('.toggle') && !t.closest('.node-meta'));
    const compact = s => s.replace(/\\s+/gu, '');
    const label = texts.map(t => t.textContent).join('');
    if (!texts.length || compact(label) !== compact(n.title))
        throw Error('Full label lost/truncated: ' + JSON.stringify({id, expected:n.title, actual:label}));
    if (/[\\u2026]/u.test(label) && !/[\\u2026]/u.test(n.title)) throw Error('Unexpected ellipsis');
    const box = g.querySelector('rect.box').getBoundingClientRect();
    let labelBottom = -Infinity, glyphLines = 0;
    for (const t of texts) {
        const r = t.getBoundingClientRect();
        if (r.left < box.left - 1 || r.right > box.right + 1 || r.top < box.top - 1 || r.bottom > box.bottom + 1)
            throw Error('Label text exceeds node rect: ' + id);
        labelBottom = Math.max(labelBottom, r.bottom);
        glyphLines += Math.max(1, t.querySelectorAll('tspan').length);
    }
    const meta = g.querySelector('.node-meta');
    if (!meta) throw Error('Node metadata missing');
    const m = meta.getBoundingClientRect();
    if (m.top < labelBottom - .5 || m.bottom > box.bottom + 1)
        throw Error('Metadata overlaps label/exceeds rect: ' + id);
    return {id, title:n.title, height:box.height, width:box.width, lines:glyphLines};
}"""
ADJACENCY = """() => {
    const logical = new Map(positions.map(p => [p.n.id, p]));
    const columns = new Map();
    for (const g of document.querySelectorAll('.map-node')) {
        const p = logical.get(g.dataset.node), rect = g.querySelector('rect.box');
        if (!p || !rect) continue;
        const key = Math.round(p.x * 100) / 100;
        if (!columns.has(key)) columns.set(key, []);
        columns.get(key).push({id:p.n.id, b:rect.getBoundingClientRect()});
    }
    let pairs = 0;
    for (const col of columns.values()) {
        col.sort((a,b) => a.b.top - b.b.top);
        for (let i = 1; i < col.length; i++) {
            pairs++;
            if (col[i-1].b.bottom > col[i].b.top + .5)
                throw Error('Adjacent subtree node rectangles overlap: ' + col[i-1].id + ' / ' + col[i].id);
        }
    }
    if (!pairs) throw Error('Fixture has no adjacent subtree nodes to measure');
    return pairs;
}"""
BLOCK_FULLSCREEN = """(() => {
    for (const key of ['requestFullscreen', 'webkitRequestFullscreen', 'mozRequestFullScreen']) {
        try { Object.defineProperty(Element.prototype, key, {value:undefined, configurable:true}); } catch (_) {}
    }
    try { Object.defineProperty(document, 'fullscreenEnabled', {value:false, configurable:true}); } catch (_) {}
    try { Object.defineProperty(document, 'exitFullscreen', {value:undefined, configurable:true}); } catch (_) {}
})();"""
FILE_SW_WATCH = """(() => {
    window.__mindmapSWCalls = 0;
    try {
        const sw = navigator.serviceWorker;
        if (sw) { const original = sw.register.bind(sw);
            sw.register = (...args) => { window.__mindmapSWCalls++; return original(...args); }; }
    } catch (_) {}
})();"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--engine', choices=['chromium', 'firefox', 'webkit'], default='chromium')
    parser.add_argument('--screenshots', action='store_true', help='Capture the three requested docs screenshots (Chromium only)')
    args = parser.parse_args()
    if args.screenshots and args.engine != 'chromium':
        parser.error('--screenshots is reserved for the parent Chromium run')

    results = {'engine': args.engine, 'checks': [], 'errors': [], 'measurements': {}}
    started = time.monotonic()
    server = thread = browser = None
    try:
        entry = DIST / 'index.html'
        if not entry.is_file():
            raise RuntimeError('Missing dist/index.html: parent must build the completed v2.0.4 UI first')
        built = entry.read_text()
        if 'map-popup' not in built or 'map-readable' not in built:
            raise RuntimeError('Stale/incomplete dist/index.html: build the completed popup UI before running this script')
        del built
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(QuietHandler, directory=str(DIST)))
        server.daemon_threads = True
        thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .1}, daemon=True)
        thread.start()
        url = f'http://127.0.0.1:{server.server_port}/index.html'
        with sync_playwright() as p:
            options = {'headless': True, 'timeout': 20000}
            if args.engine == 'chromium' and Path('/usr/bin/chromium').exists():
                options.update(executable_path='/usr/bin/chromium', args=['--no-sandbox', '--disable-dev-shm-usage'])
            browser = getattr(p, args.engine).launch(**options)

            def settle(pg):
                pg.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')

            def shot(pg, name):
                if args.screenshots:
                    folder = ROOT / 'docs' / 'screenshots'
                    folder.mkdir(parents=True, exist_ok=True)
                    pg.screenshot(path=str(folder / name), animations='disabled')

            def scenario(name, fn, viewport=None, init=None, file=False):
                ctx = browser.new_context(viewport=viewport or DESKTOP, has_touch=bool(viewport and viewport['width'] < 900))
                ctx.set_default_timeout(5000)
                ctx.set_default_navigation_timeout(15000)
                runtime_errors = []
                try:
                    if init:
                        ctx.add_init_script(init)
                    pg = ctx.new_page()
                    pg.on('pageerror', lambda e: runtime_errors.append(str(e)))
                    pg.goto(entry.as_uri() if file else url, wait_until='load')
                    pg.wait_for_function('window.ATLAS_TEST !== undefined')
                    pg.evaluate('ATLAS_STORAGE.ready')
                    fn(pg)
                    if runtime_errors:
                        raise AssertionError('Browser runtime errors: ' + '; '.join(runtime_errors))
                    results['checks'].append(name)
                    print('PASS:', args.engine, name, flush=True)
                except Exception as exc:
                    results['errors'].append({'scenario': name, 'error': str(exc), 'runtime_errors': runtime_errors,
                                              'traceback': traceback.format_exc(limit=4)})
                    print('FAIL:', args.engine, name, str(exc), flush=True)
                finally:
                    ctx.close()

            def map_tab(pg):
                pg.locator('[data-tab="map"]').first.click()
                pg.wait_for_selector('#map-svg')
                settle(pg)
                assert not pg.locator('#map-popup').evaluate('(d) => d.open'), 'Map tab must remain inline'
                assert pg.evaluate('!document.querySelector("#map-popup").contains(document.querySelector("#map-svg"))')
                assert pg.locator(OPEN).first.inner_text().strip() == 'Open large mind map'

            def open_popup(pg, save=False):
                if save:
                    pg.evaluate('ATLAS_STORAGE.flush()')
                    settle(pg)
                    pg.evaluate(SAVE_DOM)
                pg.locator(OPEN).first.click()
                pg.wait_for_function('document.querySelector("#map-popup")?.open')
                settle(pg)
                pg.evaluate(SINGLETONS)
                assert pg.locator(READABLE).inner_text().strip() == 'Readable size'
                assert pg.evaluate('document.querySelector("#map-popup").contains(document.activeElement)'), 'Initial modal focus escaped'
                return pg.evaluate(BOUNDS)

            def close_popup(pg, escape=False, restored=False):
                if restored:
                    pg.evaluate('() => { window.__mindmapCameraAtClose = mapCamera(); }')
                if escape:
                    pg.keyboard.press('Escape')
                else:
                    pg.locator(CLOSE).click()
                pg.wait_for_function('!document.querySelector("#map-popup").open')
                settle(pg)
                if restored:
                    pg.evaluate(RESTORED)

            def readable(pg):
                pg.locator(READABLE).click()
                settle(pg)
                assert abs(pg.evaluate('zoom') - 1) < 1e-8, 'Readable size must set zoom=1'
                assert pg.locator('#zoom-label').inner_text().strip() == '100%'

            def focus_topic(pg, tid):
                pg.evaluate('(id) => focusBranch(nodeMap.get(id))', tid)
                settle(pg)

            def full_subtree(pg, tid, selected_id=None):
                pg.evaluate('''({tid,id}) => {
                    const visit = n => { expanded.add(n.id); n.children.forEach(visit); };
                    visit(nodeMap.get(tid)); selected = nodeMap.get(id || tid); layoutMap();
                }''', {'tid': tid, 'id': selected_id})
                settle(pg)

            def lifecycle(pg):
                map_tab(pg)
                # Preserve a visible real inspector and a non-default camera.
                tid = pg.evaluate('allTopics[0].topic.id')
                pg.evaluate('(id) => showInspector(nodeMap.get(id))', tid)
                settle(pg)
                pg.evaluate('() => { zoom=.73; panX=41; panY=-27; applyTransform(); }')
                original = pg.evaluate('({reviewed:[...reviewed],answers:Object.keys(answers)})')
                assert original == {'reviewed': [], 'answers': []}
                results['measurements']['desktop_popup'] = open_popup(pg, save=True)
                assert pg.evaluate('document.querySelector("#map-popup").contains(document.querySelector("#inspector"))'), 'Reader must remain usable inside modal'
                shot(pg, 'mind-map-popup-desktop.png')
                # Tab enough times to cross both ends of the modal's focus ring.
                focusables = pg.locator('#map-popup').evaluate('''d => [...d.querySelectorAll('button,a[href],input,select,textarea,[tabindex]')]
                    .filter(e => !e.disabled && e.tabIndex >= 0 && e.getClientRects().length).length''')
                assert focusables > 1
                for key in ['Tab', 'Shift+Tab']:
                    for _ in range(focusables + 2):
                        pg.keyboard.press(key)
                        assert pg.evaluate('document.querySelector("#map-popup").contains(document.activeElement)'), 'Native modal focus escaped on ' + key
                close_popup(pg, restored=True)
                for escape in (True, False, True):
                    open_popup(pg, save=True)
                    close_popup(pg, escape=escape, restored=True)

            scenario('inline map; near-full native modal; single live DOM; focus trap; close/Escape camera continuity and inspector restoration; repeated cycles', lifecycle)

            def full_labels(pg):
                map_tab(pg)
                fixtures = pg.evaluate('''() => {
                    const topics = allTopics.map(t => t.node).sort((a,b) => b.title.length-a.title.length);
                    // Prefer a full-title definition if supplied by the UI; current
                    // data calls definitions simply "Definition", so use the longest
                    // genuine detail title in that topic's real subtree otherwise.
                    const owner = n => { let t=n; while(t && t.type!=='topic') t=t.parent; return t; };
                    const defs = [...nodeMap.values()].filter(n => n.type === 'definition' && n.title.length > 80);
                    const details = (defs.length ? defs : [...nodeMap.values()].filter(n =>
                        !['root','chapter','section','topic','group'].includes(n.type) && owner(n)))
                        .sort((a,b) => b.title.length-a.title.length);
                    return [topics[0], details[0]].map(n => {
                        let t=n; while(t && t.type!=='topic') t=t.parent;
                        return {id:n.id,tid:t.id,title:n.title};
                    });
                }''')
                heights = []
                for index, fixture in enumerate(fixtures):
                    assert len(fixture['title']) > 66, 'Need a genuine title longer than the former two-line limit'
                    focus_topic(pg, fixture['tid'])
                    full_subtree(pg, fixture['tid'], fixture['id'])
                    open_popup(pg)
                    readable(pg)
                    metrics = pg.evaluate(LABEL_BOUNDS, fixture['id'])
                    assert metrics['lines'] > 2, 'Long title must visibly wrap beyond the old two-line cap'
                    pairs = pg.evaluate(ADJACENCY)
                    heights.append({**metrics, 'adjacent_pairs': pairs})
                    if index == 1:
                        shot(pg, 'mind-map-full-text-desktop.png')
                    close_popup(pg)
                # A temporary leaf exercises hard breaking of long single tokens.
                tid = fixtures[0]['tid']
                focus_topic(pg, tid)
                synthetic_id = '__mindmap_long_token__'
                pg.evaluate('''({tid,id}) => {
                    const parent=nodeMap.get(tid), title='LongToken' + 'W'.repeat(180);
                    const n={id,title,type:'definition',obj:{text:title},parent,chapter:parent.chapter,
                        children:[],color:parent.color};
                    parent.children.push(n); nodeMap.set(id,n); expanded.add(parent.id); selected=n; layoutMap();
                }''', {'tid': tid, 'id': synthetic_id})
                try:
                    open_popup(pg)
                    readable(pg)
                    metrics = pg.evaluate(LABEL_BOUNDS, synthetic_id)
                    assert metrics['lines'] > 2, 'Long token was not split onto multiple lines'
                    pg.evaluate(ADJACENCY)
                    heights.append(metrics)
                    close_popup(pg)
                finally:
                    pg.evaluate('''id => { const n=nodeMap.get(id); if(n) {
                        n.parent.children=n.parent.children.filter(c=>c!==n); nodeMap.delete(id); expanded.delete(id);
                        if(selected===n) selected=n.parent; layoutMap();
                    }}''', synthetic_id)
                assert max(item['height'] for item in heights) > min(item['height'] for item in heights) + 1, 'Node heights must adapt to full label length'
                results['measurements']['full_labels'] = heights

            scenario('genuine long topic/detail labels and synthetic unbroken token: exact text, dynamic rectangles, metadata below, no adjacent overlap', full_labels)

            def camera(pg):
                map_tab(pg)
                open_popup(pg)
                readable(pg)
                center = pg.evaluate('''() => {
                    const id=(selected || focusNode).id;
                    const node=[...document.querySelectorAll('.map-node')].find(g=>g.dataset.node===id);
                    const r=node.querySelector('rect.box').getBoundingClientRect(), s=document.querySelector('#map-svg').getBoundingClientRect();
                    return {dx:Math.abs((r.left+r.right-s.left-s.right)/2),dy:Math.abs((r.top+r.bottom-s.top-s.bottom)/2)};
                }''')
                assert center['dx'] < 25 and center['dy'] < 25, f'Readable size did not center focus: {center}'
                pg.locator('#map-popup [data-action="zoom-in"]').click()
                assert pg.evaluate('zoom') > 1
                pg.locator('#map-popup [data-action="zoom-out"]').click()
                assert abs(pg.evaluate('zoom') - 1) < 1e-7
                # Find actual empty SVG space; never drag through a node/toggle.
                spot = pg.evaluate('''() => { const s=document.querySelector('#map-svg'),r=s.getBoundingClientRect();
                    for(const fy of [.7,.8,.5,.3]) for(const fx of [.35,.65,.5,.2]) {
                        const x=r.left+r.width*fx,y=r.top+r.height*fy,t=document.elementFromPoint(x,y);
                        if(t && s.contains(t) && !t.closest('.map-node')) return {x,y};
                    } return null; }''')
                assert spot, 'No empty canvas available for pan gesture'
                before = pg.evaluate('[panX,panY]')
                pg.mouse.move(spot['x'], spot['y'])
                pg.mouse.down()
                pg.mouse.move(spot['x'] + 37, spot['y'] + 29, steps=4)
                pg.mouse.up()
                after = pg.evaluate('[panX,panY]')
                assert abs(after[0] - before[0] - 37) < 2 and abs(after[1] - before[1] - 29) < 2, 'Canvas pan failed'
                z = pg.evaluate('zoom')
                pg.mouse.wheel(0, -100)
                pg.wait_for_function('(z) => zoom > z', arg=z)
                pg.locator('#map-popup [data-action="fit"]').first.click()
                settle(pg)
                assert pg.evaluate('Number.isFinite(zoom) && Number.isFinite(panX) && Number.isFinite(panY) && zoom>0')
                pg.evaluate('''() => { const s=document.querySelector('#map-svg').getBoundingClientRect();
                    for(const rect of document.querySelectorAll('.map-node rect.box')) {
                        const b=rect.getBoundingClientRect(); if(b.left<s.left-1 || b.right>s.right+1 || b.top<s.top-1 || b.bottom>s.bottom+1)
                            throw Error('Fit left a small-tree node outside the canvas');
                    }}''')
                readable(pg)
                close_popup(pg)

            scenario('Readable size zoom=1 centers focus; toolbar zoom, pointer pan, wheel zoom and fit remain functional', camera)

            def virtualization(pg):
                map_tab(pg)
                assert pg.evaluate('nodeMap.size') == EXPECTED_NODES
                open_popup(pg)
                readable(pg)
                # Force every logical branch while already in the popup, without a
                # global Fit that would intentionally make the entire tree tiny.
                pg.evaluate('() => { expanded=new Set(nodeMap.keys()); layoutMap(); }')
                readable(pg)
                state = pg.evaluate('''({logical:positions.length, unique:new Set(positions.map(p=>p.n.id)).size,
                    expanded:expanded.size,painted:document.querySelectorAll('.map-node').length})''')
                assert state['logical'] == state['unique'] == state['expanded'] == EXPECTED_NODES, state
                assert 0 < state['painted'] <= 1200 and state['painted'] < EXPECTED_NODES / 10, state
                pg.locator('#map-popup [data-action="zoom-in"]').click()
                assert pg.evaluate('positions.length') == EXPECTED_NODES
                readable(pg)
                assert pg.locator('.map-node').count() <= 1200
                results['measurements']['full_expansion'] = state
                pg.locator('#map-popup [data-action="fit"]').first.click()
                settle(pg)
                overview = pg.evaluate('''() => ({...ATLAS_TEST.map.state(),
                    logical:positions.length,edges:mapEdges.length,
                    painted:document.querySelectorAll('.map-node').length,
                    hint:document.querySelector('.map-hint').textContent,
                    types:[...document.querySelectorAll('.map-node')].map(g=>nodeMap.get(g.dataset.node).type)})''')
                assert overview['overview'] and overview['logical'] == EXPECTED_NODES
                assert overview['edges'] == EXPECTED_NODES - 1
                assert 0 < overview['painted'] <= 1200
                assert set(overview['types']) <= {'root','chapter','section'}
                assert 'Overview scale' in overview['hint']
                results['measurements']['structural_overview'] = overview
                readable(pg)
                assert not pg.evaluate('ATLAS_TEST.map.state().overview')
                assert pg.evaluate('positions.length') == EXPECTED_NODES
                close_popup(pg)
                assert pg.evaluate('positions.length') == EXPECTED_NODES, 'Closing discarded logical expansion'

            scenario('all 15034 logical nodes preserved through readable/zoom and fast structural Fit overview with bounded SVG painting', virtualization)

            def reader_progress(pg):
                map_tab(pg)
                ids = pg.evaluate('''() => {
                    const automatic=allTopics.find(t=>t.topic.exam.questions.length>1);
                    const manual=allTopics.find(t=>t.topic.id!==automatic.topic.id);
                    return {manual:manual.topic.id, automatic:automatic.topic.id};
                }''')
                tid = ids['manual']
                focus_topic(pg, tid)
                open_popup(pg)
                readable(pg)
                pg.locator(f'.map-node[data-node={json.dumps(tid)}] rect.box').click()
                definition = pg.evaluate('(id) => nodeMap.get(id).obj.definition', tid)
                text = pg.locator('#map-popup #inspector').inner_text()
                assert ''.join(definition.split()) in ''.join(text.split()), 'Reader omitted full topic definition'
                assert pg.locator('#map-popup #inspector [data-question-card]').count() == pg.evaluate('(id) => nodeMap.get(id).obj.exam.questions.length', tid)
                assert pg.evaluate('[...reviewed]') == [] and pg.evaluate('Object.keys(answers)') == [], 'Opening/selection completed a topic'
                pg.locator('#inspector [data-note]').fill('Popup reader regression note')
                pg.locator('#inspector .topic-completion [data-complete]').click()
                assert pg.evaluate('[...reviewed]') == [tid]
                assert pg.evaluate('(id) => notes[id]', tid) == 'Popup reader regression note'
                close_popup(pg)
                assert pg.evaluate('(id) => reviewed.has(id)', tid)
                open_popup(pg)
                assert pg.locator('#inspector [data-note]').input_value() == 'Popup reader regression note'
                assert pg.evaluate('[...reviewed]') == [tid], 'Reopening altered completion'
                close_popup(pg)
                tid = ids['automatic']
                focus_topic(pg, tid)
                open_popup(pg)
                count = pg.evaluate('(id) => nodeMap.get(id).obj.exam.questions.length', tid)
                for i in range(count):
                    answer = pg.evaluate('([id,i]) => nodeMap.get(id).obj.exam.questions[i].answer', [tid, i])
                    pg.locator(f'#inspector [data-answer="{tid}-q{i}"][data-option="{answer}"]').click()
                    assert pg.evaluate('(id) => reviewed.has(id)', tid) == (i == count - 1), 'Incorrect auto-completion timing'
                assert sorted(pg.evaluate('[...reviewed]')) == sorted(ids.values())
                assert pg.evaluate('Object.keys(answers).length') == count
                pg.evaluate('ATLAS_STORAGE.flush()')
                close_popup(pg)
                assert sorted(pg.evaluate('[...reviewed]')) == sorted(ids.values()), 'Popup and app do not share progress state'
                pg.locator('[data-tab="home"]').first.click()
                assert '2 / 1041' in pg.locator('.home-progress-note').inner_text()

            scenario('live topic selection shows full reader; opening never completes; manual and direct-question completion update shared browser state/home', reader_progress)

            def practice_exit(pg):
                map_tab(pg)
                tid = pg.evaluate('allTopics[0].topic.id')
                focus_topic(pg, tid)
                open_popup(pg)
                pg.locator(f'#map-popup [data-topic-quiz={json.dumps(tid)}]').click()
                pg.wait_for_function('!document.querySelector("#map-popup").open && activeTab==="practice"')
                assert pg.locator('#view [data-question-card]').count() >= 1
                assert pg.locator('[data-tab="practice"]').first.evaluate('(b)=>b.classList.contains("active")')
                assert pg.evaluate('selected.id') == tid
                assert pg.evaluate('[...reviewed]') == []
                pg.locator('[data-tab="map"]').first.click()
                assert not pg.locator('#map-popup').evaluate('(d)=>d.open')
                assert pg.locator('#map-svg').count() == 1
                open_popup(pg)
                close_popup(pg)

            scenario('Practice topic exits modal and returns to the shared app; map can reopen cleanly without invented completion', practice_exit)

            def responsive(pg, size, capture=False):
                map_tab(pg)
                fixture = pg.evaluate('allTopics.map(t=>t.node).sort((a,b)=>b.title.length-a.title.length)[0].id')
                focus_topic(pg, fixture)
                full_subtree(pg, fixture)
                # The inline reader is a full-width overlay on phones. Close it
                # through the same visible control a learner uses, without force.
                inline_close = pg.locator('#inspector [data-action="close-inspector"]')
                if inline_close.is_visible():
                    inline_close.click()
                    settle(pg)
                open_popup(pg)
                # On touch layouts the live reader deliberately overlays the map.
                # Dismiss it via its real control before operating the map toolbar.
                reader_close = pg.locator('#map-popup #inspector [data-action="close-inspector"]')
                if reader_close.is_visible():
                    reader_close.click()
                    settle(pg)
                readable(pg)
                pg.evaluate(LABEL_BOUNDS, fixture)
                pg.evaluate(BOUNDS)
                if capture:
                    shot(pg, 'mind-map-popup-mobile.png')
                # Resize while the modal is open, then restore the target viewport.
                pg.set_viewport_size({'width': size['width'] - 30, 'height': size['height'] - 80})
                pg.wait_for_timeout(180)  # App's documented 120 ms resize debounce.
                readable(pg)
                pg.evaluate(BOUNDS)
                pg.evaluate(LABEL_BOUNDS, fixture)
                pg.set_viewport_size(size)
                pg.wait_for_timeout(180)
                pg.evaluate(BOUNDS)
                close_popup(pg, escape=True)
                assert not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1')
                open_popup(pg)
                close_popup(pg)
                assert not pg.evaluate('document.body.scrollWidth > innerWidth + 1')

            mobile = {'width': 390, 'height': 844}
            tablet = {'width': 768, 'height': 1024}
            scenario('mobile 390x844: full long labels, usable popup/controls, resize and Escape/close without overflow',
                     lambda pg: responsive(pg, mobile, capture=True), viewport=mobile)
            scenario('tablet 768x1024: full long labels, usable popup/controls, resize and Escape/close without overflow',
                     lambda pg: responsive(pg, tablet), viewport=tablet)

            def no_fullscreen(pg):
                assert pg.evaluate('typeof Element.prototype.requestFullscreen') == 'undefined'
                map_tab(pg)
                open_popup(pg, save=True)
                close_popup(pg, escape=True, restored=True)

            scenario('native Fullscreen unavailable: toolbar still opens a fully functional native modal', no_fullscreen, init=BLOCK_FULLSCREEN)

            def standalone(pg):
                assert pg.evaluate('location.protocol') == 'file:'
                map_tab(pg)
                open_popup(pg, save=True)
                close_popup(pg, restored=True)
                assert pg.evaluate('window.__mindmapSWCalls') == 0, 'file:// attempted service-worker registration'
                assert pg.evaluate('''() => { try { return !navigator.serviceWorker || !navigator.serviceWorker.controller; }
                    catch (_) { return true; } }'''), 'file:// popup depends on a service-worker controller'

            scenario('file:// standalone HTML opens/closes the popup without service-worker registration or controller', standalone, init=FILE_SW_WATCH, file=True)
            browser.close()
            browser = None
    except Exception as exc:
        results['errors'].append({'scenario': 'startup', 'error': str(exc), 'traceback': traceback.format_exc(limit=4)})
    finally:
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
        DIST.mkdir(parents=True, exist_ok=True)
        output = DIST / f'mindmap-{args.engine}-results.json'
        output.write_text(json.dumps(results, indent=2) + '\n')
        print(json.dumps(results, indent=2), flush=True)
    return 1 if results['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
