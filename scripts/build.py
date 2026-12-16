#!/usr/bin/env python3
"""Prepared for Lalit Nayyar: personal study, not an official PeopleCert publication.
Contact: lalitnayyar@gmail.com | +971508320336 | +919595353336.
"""
from pathlib import Path
import json, xml.etree.ElementTree as ET, zipfile, collections

BASE = Path(__file__).resolve().parent.parent
VERSION = (BASE / 'VERSION').read_text().strip()
OUT = BASE / 'downloads'
DIST = BASE / 'dist'
DIST.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)
DISCLAIMER = ('Prepared by Trainer for personal learning and revision. Contact: lalitnayyar@gmail.com; +971508320336; +919595353336. This independent study resource is not an official PeopleCert publication. '
              'Added examples and questions are study aids, not official exam questions. Check the current official syllabus and examination rules before booking.')
chapters = [json.loads((BASE / 'data' / 'chapters' / f'ch{i:02d}.json').read_text()) for i in range(1, 17)]
ids = set()
topics = []
errors = []


def check_topic(t, chapter):
    if t['id'] in ids:
        errors.append(f'Duplicate ID {t["id"]}')
    ids.add(t['id'])
    topics.append((chapter, t))
    if not t.get('definition'):
        errors.append(f'Missing definition: {t["id"]}')
    if not t.get('examples'):
        errors.append(f'Missing practical example: {t["id"]}')
    if not t.get('exam', {}).get('questions'):
        errors.append(f'Missing topic question: {t["id"]}')
    for q in t.get('exam', {}).get('questions', []):
        if len(q.get('options', [])) != 4 or q.get('answer') not in range(4):
            errors.append(f'Invalid MCQ: {t["id"]}: {q.get("q")}')
    for child in t.get('children', []):
        check_topic(child, chapter)


for ch in chapters:
    assert ch['number'] == int(ch['id'][2:]), ch['id']
    for section in ch['sections']:
        for t in section['topics']:
            check_topic(t, ch)
    for cov in ch.get('coverage', []):
        if len(cov['items']) != cov['expected']:
            errors.append(f'Incomplete set {ch["id"]}: {cov["set"]}: {len(cov["items"])}/{cov["expected"]}')
    if ch['number'] < 16 and len(ch.get('videoQuestions', [])) < 3:
        errors.append(f'Missing video self-checks: {ch["id"]}')

# Confirm every named practice in the source course has an individual topic in chapter 9.
practice_names = ['Architecture management', 'Continual improvement', 'Knowledge management', 'Measurement and reporting',
                  'Organizational change management', 'Portfolio management', 'Project management', 'Relationship management',
                  'Risk management', 'Strategy management', 'Supplier management', 'Workforce and talent management',
                  'Availability management', 'Business analysis', 'Capacity and performance management', 'Change enablement',
                  'Deployment management', 'Incident management', 'Information security management', 'Infrastructure and platform management',
                  'IT asset management', 'Monitoring and event management', 'Problem management', 'Release management',
                  'Service catalog management', 'Service configuration management', 'Service continuity management', 'Service design',
                  'Service desk', 'Service financial management', 'Service level management', 'Service request management',
                  'Service validation and testing', 'Software development and management']
ch9_titles = [t['title'].lower().replace('catalogue', 'catalog').replace('organisation', 'organization') for c, t in topics if c['number'] == 9]
for name in practice_names:
    if not any(name.lower() in title for title in ch9_titles):
        errors.append('Chapter 9 practice absent: ' + name)

# This separate supplied paper never enters the original topic/practice bank or mind map.
mock_exam = json.loads((BASE / 'data' / 'mock-exam.json').read_text())
mock_questions = mock_exam.get('questions', [])
if (mock_exam.get('id') != 'attached-mock-01' or mock_exam.get('revision') != 1
        or mock_exam.get('passPercent') != 80 or mock_exam.get('durationMinutes') != 60
        or len(mock_questions) != 40):
    errors.append('Mock exam must retain the supplied 40-question paper, 60-minute duration and 80% benchmark')
for i, question in enumerate(mock_questions, 1):
    if (question.get('id') != f'mock1-q{i:02d}' or question.get('number') != i
            or not isinstance(question.get('q'), str) or not question['q'].strip()
            or type(question.get('answer')) is not int or question['answer'] not in range(4)
            or not isinstance(question.get('options'), list) or len(question['options']) != 4
            or not all(isinstance(value, str) and value.strip() for value in question['options'])
            or not isinstance(question.get('explanations'), list) or len(question['explanations']) != 4
            or not all(isinstance(value, str) and value.strip() for value in question['explanations'])):
        errors.append(f'Invalid supplied mock exam question {i}')

stats = {'chapters':len(chapters), 'topicNodes':len(topics), 'examples':sum(len(t['examples']) for _,t in topics),
         'questions':sum(len(t['exam']['questions']) for _,t in topics),
         'videoSelfChecks':sum(len(ch.get('videoQuestions', [])) for ch in chapters),
         'contextualAbbreviationCards':sum(len(t.get('abbreviations', [])) for _,t in topics),
         'uniqueAbbreviations':len(set(a['term'].lower() for _,t in topics for a in t.get('abbreviations', []))),
         'practices':34}
(DIST / 'build-check.json').write_text(json.dumps({'counts':stats,'errors':errors}, indent=2) + '\n')
print(json.dumps({'counts':stats,'errors':errors}, indent=2), flush=True)
if errors:
    raise SystemExit('Content contract failures require correction before delivery.')

mindmap = ET.Element('map', {'version':'1.0.1'})
node_number = 0
colors = ['#467a65','#4b8294','#8b8051','#8270a2','#429387','#597f9a','#bc8454','#639176',
          '#6889b7','#50927e','#777fa9','#9b895e','#6e9d63','#ac6d87','#64959a','#897c9d']


def node(parent, text, folded=True, color=None, node_id=None, link=None):
    global node_number
    node_number += 1
    attrs = {'TEXT':str(text), 'ID':node_id or f'node-{node_number}'}
    if folded:
        attrs['FOLDED'] = 'true'
    if color:
        attrs['COLOR'] = color
    if link:
        attrs['LINK'] = link
    el = ET.SubElement(parent, 'node', attrs)
    return el


r = node(mindmap, 'ITIL 5 Foundation | Complete 16-chapter study atlas | Prepared by Trainer', False, '#153d36', 'root')
ET.SubElement(r, 'font', {'NAME':'SansSerif', 'SIZE':'18', 'BOLD':'true'})
node(r, DISCLAIMER)
node(r, 'Source video: CertCrush — ITIL 5 Foundation Full Course: All 16 Chapters in 3 Hours', link='https://www.youtube.com/watch?v=aI6ce3dwimA')
node(r, f'Coverage: {stats["topicNodes"]} topic nodes; {stats["examples"]} examples; {stats["questions"]} original questions; all 34 practices')


def add_topic(parent, t, color):
    tn = node(parent, t['title'], color=color, node_id=t['id'])
    ET.SubElement(tn, 'font', {'SIZE':'12', 'BOLD':'true'})
    node(tn, 'Definition: ' + t['definition'], False)
    if t.get('sourceLines'):
        node(tn, 'Video transcript lines: ' + str(t['sourceLines']))
    if t.get('points'):
        pn = node(tn, 'Key points')
        for i, text in enumerate(t['points'],1):
            node(pn, f'{i}. {text}', False)
    en = node(tn, 'Practical examples')
    for e in t['examples']:
        ex = node(en, f'[{e.get("origin", "added").upper()}] {e["title"]}')
        node(ex, 'Scenario: ' + e['scenario'], False)
        node(ex, 'What it teaches: ' + e['lesson'], False)
    if t.get('abbreviations'):
        an = node(tn, 'Abbreviations: decode / understand / remember')
        for a in t['abbreviations']:
            ac = node(an, a['term'] + ' = ' + a['full'])
            node(ac, 'In context: ' + a['meaning'], False)
            node(ac, 'Study memory cue: ' + a['memory'], False)
    exam = t['exam']
    xn = node(tn, 'Exam alert and topic questions', color='#9a5617')
    node(xn, 'Exam alert: ' + exam.get('alert',''), False)
    node(xn, 'Common trap: ' + exam.get('trap',''), False)
    for i, q in enumerate(exam['questions'],1):
        qn = node(xn, f'Original study question {i}: ' + q['q'])
        for letter, option in zip('ABCD', q['options']):
            node(qn, f'{letter}. {option}', False)
        answer = node(qn, 'Reveal answer and reasoning')
        node(answer, f'Correct answer: {"ABCD"[q["answer"]]}. {q["options"][q["answer"]]}', False, '#146e62')
        node(answer, q['explanation'], False)
    for child in t.get('children', []):
        add_topic(tn, child, color)


for ch in chapters:
    color = colors[ch['number']-1]
    cn = node(r, f'{ch["number"]:02d} | {ch["title"]}', True, color, ch['id'])
    cn.set('POSITION', 'left' if ch['number'] <= 8 else 'right')
    ET.SubElement(cn, 'font', {'SIZE':'14', 'BOLD':'true'})
    node(cn, ch['summary'], False)
    for section in ch['sections']:
        sn = node(cn, section['title'], True, color, section['id'])
        for t in section['topics']:
            add_topic(sn, t, color)
    vq = node(cn, 'Video self-check questions (source-based)')
    for q in ch['videoQuestions']:
        qn = node(vq, q['q'])
        node(qn, 'Answer: ' + q['answer'], False)
        node(qn, q['explanation'], False)
    if ch.get('coverage'):
        cov = node(cn, 'Complete named sets / coverage')
        for s in ch['coverage']:
            sn = node(cov, f'{s["set"]}: {len(s["items"])}/{s["expected"]}')
            for i, item in enumerate(s['items'],1):
                node(sn, f'{i}. {item}', False)
    if ch.get('corrections'):
        corr = node(cn, 'Source clarifications and exam-advice qualifications', color='#9a5617')
        for c in ch['corrections']:
            cc = node(corr, 'Video claim: ' + c['claim'])
            node(cc, 'Study guidance: ' + c['guidance'], False)
            node(cc, 'Reference: ' + c.get('source','Study clarification'), link=c.get('source') if c.get('source','').startswith('http') else None)
    if ch.get('sources'):
        refs = node(cn, 'Sources')
        for s in ch['sources']:
            ss = node(refs, s['label'], link=s['url'])
            node(ss, s.get('supports', ''), False)

ET.indent(mindmap, space='  ')
mm = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(mindmap, encoding='unicode') + '\n'
mm_path = OUT / 'Lalit-ITIL5-Complete-Mindmap.mm'
mm_path.write_text(mm)
ET.parse(mm_path)
sources = [{'label':'Source video · CertCrush', 'url':'https://www.youtube.com/watch?v=aI6ce3dwimA',
            'supports':'All 16 chapter transcripts, source examples and source self-check questions. The course author’s exam weighting advice is not treated as an official syllabus.'},
           {'label':'PeopleCert · ITIL Foundation (Version 5)', 'url':'https://www.peoplecert.org/browse-certifications/it-governance-and-service-management/ITIL-1/itil-5-foundation-version-50-4154',
            'supports':'Official public learning areas, four dimensions, value co-creation, ITIL value system, lifecycle thinking, value stream mapping, and exam essentials: 40 questions, 60 minutes, closed book, 65% pass.'},
           {'label':'ITIL · Understanding the evolution of ITIL', 'url':'https://www.itil.com/Itil-News-and-Announcements/itil-version-5-explained',
            'supports':'Version 5 broadens the framework to digital product-centric, AI-enabled work, experience, responsible adoption and an end-to-end lifecycle; it builds on existing ITIL knowledge.'}]
data = {'title':'ITIL 5 Foundation · Complete Study Atlas','version':VERSION,'date':'16 December 2026','disclaimer':DISCLAIMER,
        'video':'https://www.youtube.com/watch?v=aI6ce3dwimA','chapters':chapters,'sources':sources,'stats':stats,'mm':mm,'mockExam':mock_exam}
payload = json.dumps(data, ensure_ascii=False, separators=(',',':')).replace('<', '\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
template = (BASE / 'src' / 'atlas.html').read_text()
assert template.count('__ATLAS_DATA__') == 1
storage = (BASE / 'src' / 'progress-storage.js').read_text()
assert template.count('__ATLAS_STORAGE__') == 1
mock_js = (BASE / 'src' / 'mock-test.js').read_text()
mock_css = (BASE / 'src' / 'mock-test.css').read_text()
assert template.count('__ATLAS_MOCK__') == 1
assert template.count('__ATLAS_MOCK_CSS__') == 1
assert '</script' not in mock_js.lower(), 'Embedded JavaScript must not close its script element'
assert '</style' not in mock_css.lower(), 'Embedded CSS must not close its style element'
html = (template.replace('__ATLAS_DATA__', payload).replace('__APP_VERSION__', VERSION)
        .replace('__ATLAS_STORAGE__', storage).replace('__ATLAS_MOCK__', mock_js)
        .replace('__ATLAS_MOCK_CSS__', mock_css))
html_path = OUT / 'Lalit-ITIL5-Interactive-Study-Atlas.html'
html_path.write_text(html)
assert '__ATLAS_DATA__' not in html
zip_path = OUT / 'Lalit-ITIL5-Study-Atlas.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(html_path, html_path.name)
    z.write(mm_path, mm_path.name)
for p in (html_path,mm_path,zip_path):
    print(f'Created: {p} ({p.stat().st_size:,} bytes)',flush=True)
print(f'FreeMind XML nodes: {node_number}',flush=True)

# Emit a static site; no Python or content-generation runtime is needed in production.
import shutil, hashlib
(DIST / 'index.html').write_text(html)
site_downloads = DIST / 'downloads'
site_downloads.mkdir(exist_ok=True)
for artifact in OUT.iterdir():
    if artifact.is_file():
        shutil.copy2(artifact, site_downloads / artifact.name)
(DIST / 'version.json').write_text(json.dumps({'version':VERSION,'name':'ITIL 5 Study Atlas','author':'Trainer','content':stats,'mockTest':{'questions':40,'minutes':60,'passPercent':80}},indent=2)+'\n')
(DIST / 'healthz.txt').write_text('ok\n')
(DIST / 'manifest.webmanifest').write_text(json.dumps({'id':'./','name':"Trainer’s ITIL 5 Study Atlas",'short_name':'ITIL 5 Atlas','start_url':'./','scope':'./','display':'standalone','background_color':'#f4f7f6','theme_color':'#132d35','description':'All 16 source-video chapters, 34 practices and personal revision tools.','icons':[{'src':'icon.svg','sizes':'any','type':'image/svg+xml','purpose':'any maskable'}]},indent=2)+'\n')
(DIST / 'icon.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 192 192"><!-- Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336. Independent study aid. --><rect width="192" height="192" rx="40" fill="#132d35"/><g fill="none" stroke="#a5dcc5" stroke-width="9"><path d="M54 52h42v43h42M96 95v43M54 52v86"/></g><g fill="#a5dcc5"><circle cx="54" cy="52" r="12"/><circle cx="54" cy="138" r="10"/><circle cx="96" cy="95" r="12"/><circle cx="138" cy="95" r="10"/><circle cx="96" cy="138" r="10"/></g></svg>\n')
sw = """// Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
// Independent personal-study resource, not an official PeopleCert publication.
const CACHE='itil-atlas-__VERSION__';
self.addEventListener('install',event=>{event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(['./','./manifest.webmanifest','./icon.svg','./version.json'])));});
self.addEventListener('activate',event=>{event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('itil-atlas-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',event=>{if(event.request.method!=='GET'||new URL(event.request.url).origin!==self.location.origin)return;if(event.request.mode==='navigate'){event.respondWith(fetch(event.request).then(response=>{if(response.ok){const copy=response.clone();event.waitUntil(caches.open(CACHE).then(cache=>cache.put('./',copy)));}return response;}).catch(()=>caches.match('./')));return;}event.respondWith(caches.match(event.request).then(cached=>cached||fetch(event.request)));});
"""
(DIST / 'sw.js').write_text(sw.replace('__VERSION__', VERSION))
(DIST / 'robots.txt').write_text('User-agent: *\nAllow: /\n')
print(f'Static Docker site emitted: {DIST}; version {VERSION}',flush=True)
