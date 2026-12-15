#!/usr/bin/env python3
"""Prepared for Lalit Nayyar: automatic progress and browser-storage regressions.
Contact: lalitnayyar@gmail.com | +971508320336 | +919595353336.
Independent study resource; not an official PeopleCert publication.
"""
import argparse
import functools
import http.server
import json
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser()
parser.add_argument('--engine', choices=['chromium', 'firefox', 'webkit'], default='chromium')
args = parser.parse_args()

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(QuietHandler, directory=str(ROOT/'dist')))
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
url = f'http://127.0.0.1:{server.server_port}'
results = {'engine': args.engine, 'checks': [], 'errors': []}
BLOCK_LOCAL = "Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Blocked by test','SecurityError')}});"
BLOCK_BOTH = BLOCK_LOCAL + "Object.defineProperty(window,'indexedDB',{get(){throw new DOMException('Blocked by test','SecurityError')}});"

try:
    with sync_playwright() as p:
        options = {'headless': True}
        if args.engine == 'chromium' and Path('/usr/bin/chromium').exists():
            options.update(executable_path='/usr/bin/chromium', args=['--no-sandbox', '--disable-dev-shm-usage'])
        browser = getattr(p, args.engine).launch(**options)
        contexts = []
        def new_page(init=None):
            ctx = browser.new_context(viewport={'width': 1536, 'height': 1050}, accept_downloads=True)
            contexts.append(ctx)
            if init:
                ctx.add_init_script(init)
            pg = ctx.new_page()
            pg.on('pageerror', lambda e: results['errors'].append(str(e)))
            load(pg)
            return pg
        def load(pg):
            pg.goto(url, wait_until='load', timeout=90000)
            pg.wait_for_function('window.ATLAS_TEST !== undefined')
            pg.evaluate('ATLAS_STORAGE.ready')
        def first_id(pg):
            return pg.evaluate('allTopics[0].topic.id')
        def open_topic(pg, topic_id):
            pg.evaluate('(id)=>showInspector(nodeMap.get(id))', topic_id)
        def reviewed_ids(pg):
            return pg.evaluate('[...reviewed]')
        def flush(pg):
            pg.evaluate('ATLAS_STORAGE.flush()')
        def import_state(pg, state):
            pg.locator('.toast').evaluate_all('(els)=>els.forEach(el=>el.remove())')
            pg.locator('#progress-file').set_input_files({'name': 'study.json', 'mimeType': 'application/json', 'buffer': json.dumps(state).encode()})
            pg.wait_for_function('document.querySelector(".toast") !== null')
        def pass_check(name):
            results['checks'].append(name)
            print('PASS:', args.engine, name, flush=True)

        pg = new_page()
        assert 'Trainer' in pg.title()
        visible = pg.locator('body').inner_text()
        assert 'Lalit Nayyar' not in visible and "LALIT'S" not in visible and "Lalit's" not in visible
        assert 'Trainer' in pg.locator('.site-disclaimer').inner_text()
        assert pg.evaluate('DATA.mm.includes("Prepared by Trainer")')
        assert pg.evaluate('DATA.disclaimer.includes("Trainer")')
        tid = first_id(pg)
        open_topic(pg, tid)
        pg.locator('[data-note]').fill('A persisted reading note.')
        pg.locator('[data-bookmark]').click()
        pg.locator('.topic-completion [data-complete]').click()
        assert reviewed_ids(pg) == [tid]
        assert pg.locator('#inspector').is_visible()
        assert '1 / 1041' in pg.locator('.home-progress-note').inner_text()
        assert '0.1' in pg.locator('.home-metrics article').first.inner_text()
        assert '1 /' in pg.locator('.path-card').first.inner_text()
        assert pg.evaluate('todayActivity().topics') == [tid]
        flush(pg)
        load(pg)
        assert reviewed_ids(pg) == [tid]
        open_topic(pg, tid)
        assert pg.locator('[data-note]').input_value() == 'A persisted reading note.'
        assert pg.evaluate('[...bookmarks]') == [tid]
        with pg.expect_download() as event:
            pg.locator('[data-action="export-progress"]').first.click()
        path = ROOT/'dist'/f'progress-export-{args.engine}.json'
        event.value.save_as(str(path))
        exported = json.loads(path.read_text())
        assert exported['reviewed'] == [tid] and exported['notes'][tid] == 'A persisted reading note.'
        assert exported['resource'].startswith('Trainer')
        pass_check('Trainer branding; manual completion refreshes home and survives reload/export')

        pg = new_page()
        tid = pg.evaluate('allTopics.find(t=>t.topic.exam.questions.length>1).topic.id')
        open_topic(pg, tid)
        count = pg.evaluate('(id)=>topicMap.get(id).topic.exam.questions.length', tid)
        for i in range(count):
            answer = pg.evaluate('([id,i])=>topicMap.get(id).topic.exam.questions[i].answer', [tid, i])
            chosen = (answer + 1) % 4 if i == 0 else answer
            pg.locator(f'#inspector [data-answer="{tid}-q{i}"][data-option="{chosen}"]').click()
            assert (tid in reviewed_ids(pg)) == (i == count - 1)
        assert pg.evaluate('todayActivity().topics') == [tid]
        assert pg.locator('#inspector').is_visible()
        assert '1 / 1041' in pg.locator('.home-progress-note').inner_text()
        # Retrying does not uncomplete or duplicate historical activity.
        pg.locator(f'[data-reset-question="{tid}-q0"]').click()
        answer = pg.evaluate('(id)=>topicMap.get(id).topic.exam.questions[0].answer', tid)
        pg.locator(f'#inspector [data-answer="{tid}-q0"][data-option="{answer}"]').click()
        assert reviewed_ids(pg) == [tid]
        assert pg.evaluate('todayActivity().topics') == [tid]
        flush(pg); load(pg)
        assert reviewed_ids(pg) == [tid]
        assert pg.evaluate('Object.keys(answers).length') == count
        pass_check('All direct questions auto-complete once; wrong attempts count as review, not mastery')

        pg = new_page()
        info = pg.evaluate('(()=>{const t=allTopics.find(t=>t.node.parent?.type==="topic");return {id:t.topic.id,parent:t.node.parent.id,count:t.topic.exam.questions.length}})()')
        open_topic(pg, info['id'])
        for i in range(info['count']):
            pg.locator(f'#inspector [data-answer="{info["id"]}-q{i}"][data-option="0"]').click()
        assert info['id'] in reviewed_ids(pg) and info['parent'] not in reviewed_ids(pg)
        pass_check('Completing a child does not complete the parent or an entire subtree')

        pg = new_page()
        tid = first_id(pg); open_topic(pg, tid)
        pg.locator('[data-reveal]').first.click()
        pg.locator('#inspector').evaluate('(el)=>el.scrollTop=el.scrollHeight')
        assert reviewed_ids(pg) == []
        pg.locator('[data-next-topic]').click()
        assert reviewed_ids(pg) == []
        pass_check('Opening, scrolling, revealing and continuing alone never invent completion')

        pg = new_page(BLOCK_LOCAL)
        tid = first_id(pg); open_topic(pg, tid)
        pg.locator('[data-note]').fill('IndexedDB backup note')
        pg.locator('.topic-completion [data-complete]').click()
        flush(pg)
        assert pg.evaluate('ATLAS_STORAGE.status().backend') == 'IndexedDB'
        assert pg.evaluate('ATLAS_STORAGE.status().state') == 'saved'
        load(pg)
        assert reviewed_ids(pg) == [tid]
        open_topic(pg, tid)
        assert pg.locator('[data-note]').input_value() == 'IndexedDB backup note'
        assert not pg.locator('#storage-warning').is_visible()
        pass_check('Blocked localStorage falls back to real IndexedDB and restores after reload')

        pg = new_page(BLOCK_BOTH)
        assert pg.locator('#storage-warning').is_visible()
        tid = first_id(pg); open_topic(pg, tid)
        pg.locator('.topic-completion [data-complete]').click()
        flush(pg)
        assert pg.evaluate('ATLAS_STORAGE.status().state') == 'memory'
        assert 'open page' in pg.locator('#storage-warning').inner_text()
        assert 'Saved' not in pg.locator('#save-status').inner_text()
        assert 'Export' in pg.locator('#storage-warning').inner_text()
        pass_check('Both storage systems blocked: visible warning and no false saved claim')

        pg = new_page("localStorage.setItem('lalit-itil-reviewed','{\"wrong\":true}');localStorage.setItem('lalit-itil-notes','null');localStorage.setItem('lalit-itil-answers','[]');localStorage.setItem('lalit-itil-goals','[]');")
        assert reviewed_ids(pg) == []
        assert pg.evaluate('goals.topics') == 5
        assert pg.locator('.home-heading').is_visible()
        pass_check('Malformed stored shapes do not crash or inflate progress')

        pg = new_page(); tid = first_id(pg); open_topic(pg, tid)
        pg.locator('.topic-completion [data-complete]').click()
        import_state(pg, {'reviewed': [], 'notes': [], 'answers': {}})
        assert reviewed_ids(pg) == [tid]
        pg.locator('.toast').evaluate('(el)=>el.remove()')
        imported = {'resource': 'Lalit ITIL 5 Study Atlas', 'reviewed': [tid, tid, 'unknown'], 'notes': {tid: 'Imported legacy note', 'unknown': 'ignored'}, 'answers': {tid+'-q0': 1, 'unknown': 12}, 'goals': {'topics': 0, 'questions': 10}}
        import_state(pg, imported)
        assert reviewed_ids(pg) == [tid]
        assert pg.evaluate('notes', ) == {tid: 'Imported legacy note'}
        assert pg.evaluate('goals.topics') == 5
        assert pg.evaluate('Object.keys(answers)') == [tid+'-q0']
        flush(pg); load(pg)
        assert reviewed_ids(pg) == [tid]
        pass_check('Global import validates atomically and preserves legacy progress-file compatibility')

        pg = new_page()
        all_ids = pg.evaluate('allTopics.map(t=>t.topic.id)')
        import_state(pg, {'reviewed': all_ids, 'notes': {}, 'answers': {}})
        button = pg.locator('.next-card button').filter(has_text='Every topic completed')
        assert button.is_disabled()
        assert '1041 / 1041' in pg.locator('.home-progress-note').inner_text()
        pass_check('An all-completed course has an honest next-step state')

        assert not results['errors'], results['errors']
        for ctx in contexts:
            ctx.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)

(ROOT/'dist'/f'progress-{args.engine}-results.json').write_text(json.dumps(results, indent=2)+'\n')
print(json.dumps(results, indent=2), flush=True)
