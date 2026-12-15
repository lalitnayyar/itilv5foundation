#!/usr/bin/env python3
"""Prepared for Lalit Nayyar: responsive browser checks and product screenshots.
Contact: lalitnayyar@gmail.com | +971508320336 | +919595353336.
Independent personal-study resource; not an official PeopleCert publication.
"""
from pathlib import Path
import os, json, argparse, time
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
parser=argparse.ArgumentParser()
parser.add_argument('--url',default=os.environ.get('ATLAS_URL','http://127.0.0.1:8765'))
parser.add_argument('--engine',choices=['chromium','firefox','webkit'],default='chromium')
parser.add_argument('--screenshots',action='store_true')
args=parser.parse_args()
shots=ROOT/'docs/screenshots';shots.mkdir(parents=True,exist_ok=True)
results={'engine':args.engine}
with sync_playwright() as p:
    engine=getattr(p,args.engine)
    options={'headless':True}
    if args.engine=='chromium' and Path('/usr/bin/chromium').exists():
        options.update(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    browser=engine.launch(**options)
    context=browser.new_context(viewport={'width':1536,'height':1050},accept_downloads=True)
    page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e.stack)))
    def load():
        page.goto(args.url,wait_until='load',timeout=90000)
        page.wait_for_function('window.ATLAS_TEST !== undefined',timeout=60000)
        page.evaluate('ATLAS_STORAGE.ready')
    def shot(name):
        if args.screenshots:
            page.screenshot(path=str(shots/name))
    load()
    assert page.locator('.home-heading h2').inner_text()=='One clear step today.'
    assert page.locator('.path-card').count()==16
    assert page.locator('.site-disclaimer').is_visible()
    results['content']=page.evaluate('({topics:ATLAS_TEST.topics,questions:ATLAS_TEST.questions,examples:ATLAS_TEST.examples,nodes:ATLAS_TEST.nodes})')
    shot('study-home-desktop.png')
    page.locator('[data-tab="map"]').first.click()
    assert page.locator('.map-node').count()==17
    shot('mind-map-desktop.png')
    page.locator('[data-chapter="ch09"]').first.click()
    page.locator('[data-tab="outline"]').first.click()
    assert page.locator('.topic-row').count()==64
    row=page.locator('.topic-row').filter(has=page.locator('button.topic-title',has_text='IT asset management')).first
    row.locator('button.topic-title').click()
    assert page.locator('.inspector .example').count()>=1
    assert page.locator('.inspector [data-question-card]').count()>=1
    shot('topic-detail-desktop.png')
    topic_id=page.locator('.inspector [data-review]').get_attribute('data-review')
    page.locator('.inspector [data-review]').click()
    page.locator('.inspector [data-bookmark]').click()
    page.locator('.inspector [data-note]').fill('Personal study note: map assets through their lifecycle.')
    assert page.evaluate('JSON.parse(localStorage.getItem("lalit-itil-reviewed"))').count(topic_id)==1
    assert topic_id in page.evaluate('JSON.parse(localStorage.getItem("lalit-itil-bookmarks"))')
    page.locator('.inspector [data-topic-quiz]').click()
    card=page.locator('#view [data-question-card]').first
    qid=card.get_attribute('data-question-card')
    answer=page.evaluate('(id)=>{let all=[];const visit=t=>{(t.exam?.questions||[]).forEach((q,i)=>all.push({id:t.id+"-q"+i,answer:q.answer}));(t.children||[]).forEach(visit)};ATLAS_TEST.DATA.chapters.forEach(c=>c.sections.forEach(s=>s.topics.forEach(visit)));return all.find(q=>q.id===id).answer}',qid)
    card.locator(f'[data-option="{(answer+1)%4}"]').click()
    assert page.locator('#view .q-feedback.bad').count()==1
    page.locator('#quiz-scope').select_option('mistakes')
    assert '1 / 1' in page.locator('.quiz-status').inner_text()
    shot('exam-practice-desktop.png')
    page.locator('[data-tab="home"]').first.click()
    assert page.locator('.saved-topics').count()==1
    assert '1 answer' in page.locator('.home-columns').inner_text()
    page.locator('#daily-goal-topics').fill('7')
    page.locator('#daily-goal-topics').dispatch_event('change')
    assert page.evaluate('JSON.parse(localStorage.getItem("lalit-itil-goals")).topics')==7
    # Test a deterministic one-second timer completion without waiting 25 minutes.
    page.evaluate('timerLength=15;timerRemaining=1')
    page.locator('[data-action="timer-start"]').click()
    page.wait_for_timeout(1300)
    assert page.evaluate('JSON.parse(localStorage.getItem("lalit-itil-activity"))[localDate()].minutes')==15
    page.locator('[data-tab="glossary"]').first.click()
    page.locator('#chapter-filter').select_option('all')
    assert page.locator('.gloss-card').count()==64
    page.locator('#gloss-search').fill('RTO')
    assert 'Recovery Time Objective' in page.locator('.gloss-card').first.inner_text()
    page.locator('[data-action="gloss-recall"]').click()
    assert not page.locator('.gloss-answer').first.is_visible()
    page.locator('[data-gloss-reveal]').first.click()
    page.locator('#gloss-search').fill('')
    shot('abbreviations-desktop.png')
    page.locator('[data-tab="coverage"]').first.click()
    assert page.locator('.coverage-table tbody tr').count()==16
    assert page.locator('.coverage-card').count()==477
    shot('coverage-desktop.png')
    page.locator('#global-search').fill('management')
    page.wait_for_timeout(350)
    assert page.locator('.result').count()==465
    page.locator('[data-action="clear-search"]').click()
    with page.expect_download() as event:
        page.locator('#download-mm').click()
    path=ROOT/'dist'/f'browser-download-check-{args.engine}.mm';event.value.save_as(str(path))
    assert path.read_bytes()==(ROOT/'downloads/Lalit-ITIL5-Complete-Mindmap.mm').read_bytes()
    # Logical coverage remains complete while large SVG trees are viewport virtualized.
    page.locator('#overview-button').click()
    start=time.time();page.locator('[data-action="expand"]').click(timeout=60000)
    assert page.evaluate('ATLAS_TEST.layoutNodes()')==page.evaluate('ATLAS_TEST.nodes')
    results['full_logical_nodes']=page.evaluate('ATLAS_TEST.layoutNodes()')
    results['painted_nodes_after_expand']=page.locator('.map-node').count()
    results['full_expand_seconds']=round(time.time()-start,2)
    page.locator('[data-action="fit"]').first.click()
    page.locator('[data-action="collapse"]').click()
    assert page.locator('.map-node').count()==17
    # Clean state for an honest dark-mode product screenshot.
    page.evaluate('''async()=>{for(const [key,value] of Object.entries({'lalit-itil-reviewed':[],'lalit-itil-notes':{},'lalit-itil-answers':{},'lalit-itil-bookmarks':[],'lalit-itil-activity':{},'lalit-itil-goals':{topics:5,questions:10},'lalit-itil-last-topic':null,'lalit-itil-theme':'system'}))ATLAS_STORAGE.set(key,value);await ATLAS_STORAGE.flush();}''');load()
    if page.evaluate('document.documentElement.dataset.theme')!='dark':page.locator('#theme-button').click()
    assert page.evaluate('document.documentElement.dataset.theme')=='dark'
    page.wait_for_timeout(250)
    shot('dark-theme-desktop.png')
    # Service worker caches the app on localhost/HTTPS; offline reload must work.
    if args.engine=='chromium':
        page.evaluate('navigator.serviceWorker.ready.then(()=>true)')
        page.wait_for_timeout(400)
        context.set_offline(True);page.reload(wait_until='load')
        page.wait_for_function('window.ATLAS_TEST !== undefined')
        assert page.locator('.home-heading').is_visible()
        context.set_offline(False)
        results['offline_reload']='passed'
    # Test narrow desktop, tablet, phone with distinct fresh contexts.
    for name,width,height in [('desktop-small',1280,720),('tablet',768,1024),('mobile',390,844)]:
        ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=width<900)
        pg=ctx.new_page();pg.goto(args.url,wait_until='load',timeout=90000);pg.wait_for_function('window.ATLAS_TEST !== undefined')
        assert pg.locator('.workspace').bounding_box()['width']>300
        assert pg.locator('.home-heading').is_visible()
        assert not pg.evaluate('document.documentElement.scrollWidth > innerWidth')
        if name=='mobile':
            if args.screenshots:pg.screenshot(path=str(shots/'study-home-mobile.png'))
            pg.locator('#menu').click();pg.locator('[data-chapter="ch05"]').first.click()
            assert pg.locator('.inspector').is_visible()
            if args.screenshots:pg.screenshot(path=str(shots/'topic-detail-mobile.png'))
            pg.locator('[data-action="close-inspector"]').click()
            pg.locator('[data-tab="practice"]').first.click()
            assert pg.locator('.q-option').first.bounding_box()['height']>=44
        ctx.close()
    results['responsive_sizes']=['1280×720','1536×1050','768×1024','390×844']
    results['runtime_errors']=errors
    assert not errors,errors
    browser.close()
(ROOT/'dist'/f'browser-{args.engine}-results.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))
