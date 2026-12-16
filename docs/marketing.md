# Trainer — ITIL 5 Study Atlas marketing material

**Product:** Trainer — ITIL 5 Study Atlas<br>
**Edition:** Independent learning edition, version 2.0.6<br>
**Repository:** https://github.com/lalitnayyar/itilv5foundation<br>
**Owner-supplied test URL:** http://76.13.187.193:32773/

The owner-supplied address is a direct HTTP test endpoint, not production HTTPS. Its live health and release have not been independently verified for v2.0.6. Manus has not deployed to the owner's VPS or altered the VPS or existing proxy.

The copy below is prepared for a product page, repository description, or personal launch announcement. The social post is a draft; it has not been published. The repository provides a deployment package.

## Product one-liner

Trainer is a personal ITIL 5 study application that turns a 16-chapter source course into interactive maps, practical examples, original recall questions, and a manageable daily learning routine.

## Short product description

Read a topic in a spacious study view, connect it to the course map, and check your understanding in Practice. Version 2.0.6 adds a separate Mock test from the user-supplied question paper and answer sheet. Complete a timed attempt before seeing marks or rationales, then use the read-only review to plan revision. Daily goals, notes, saved topics, and a focus timer keep regular study manageable. Your data autosaves in your browser, with global export/import from every view.

The atlas covers all chapters of the supplied CertCrush video and all 34 practices presented in that course. It is an independent learning companion, not an official PeopleCert product or a claim to cover the entire current official syllabus.

## Builder introduction

Trainer is the learner-facing name of Lalit Nayyar's independent ITIL 5 Study Atlas. Source attribution and documentation contacts retain Lalit Nayyar. The project brings course material and original revision aids into one place, with a useful study route and visible progress without a student account.

The repository preserves the earlier HTML, mind-map, and ZIP artifacts alongside the current application. Existing download filenames and `lalit-itil-*` storage keys remain compatible, preserving saved progress at the same browser origin. A portable Python build and static Docker deployment let the owner run the study space locally or host it on his own VPS.

## Landing-page copy

### Hero

**One clear step today.**

Understand the ITIL 5 source course with an interactive study atlas. Explore the map, read an example, answer a question, and keep your next session easy to start.

**Primary action:** Start studying<br>
**Secondary action:** Explore the mind map<br>
**Supporting action:** Download for offline study

For a deployed product page, connect those actions to the actual application views or downloads. For a repository page, use the README's quick start and current download links instead of inventing a hosted URL.

![Actual desktop study home with daily goals and focus tools](screenshots/study-home-desktop.png)

### A course you can navigate

All 16 source-course chapters are organised into a complete logical tree. Focus on one branch, expand the map, or switch to the full outline. Search across topics, examples, questions, and abbreviations when you need a specific distinction.

**Feature detail:** 1,041 topic nodes, with all 34 source-course management practices represented.

### Practise the reasoning

Work through 1,279 original multiple-choice study questions. Check the explanation after answering and return to incorrect answers for another attempt. Filter the bank by chapter or the topic you are reading.

**Supporting copy:** The aim is understanding, not memorising an answer letter. These are learning questions, not official exam questions or a weighted mock exam.

### Take a separate timed paper

Open Mock test immediately after Practice. The supplied paper has 40 questions with four options each and a 60-minute training timer. Use flags, the question navigator, Previous/Next, and Clear answer before confirming submission. Correctness and option rationales remain hidden until confirmed submission or expiry. The timer continues when you leave or reload; an expired attempt submits on return.

Results show correct, wrong, skipped, score, time, and pass/fail against the personal 80% benchmark (32/40). There are no negative marks; unanswered questions earn zero. Read-only review compares your answers with the supplied key and provides option rationales and filters. A new attempt starts clean, while the latest ten completed attempts remain available. Practice answers and topic completion stay separate.

**Supporting copy:** This is a user-supplied training paper, not an official, predictive, or syllabus-weighted exam. Its timer is not an official exam-condition guarantee. The personal 80% target is distinct from the course's existing 65% official-reference note. Question 18 preserves paired statements; review discloses Question 28's supplied duplicate distractors and rationale inconsistency.

### Keep the next session small

Set daily topic and question goals that fit your schedule. Resume the last topic, save a difficult concept, or start a 15-, 25-, or 45-minute focus block. Your streak reflects recorded activity, and completed sessions contribute focus minutes.

**Supporting copy:** Goals guide your pace. They do not lock or limit the course content.

### Record a deliberate review

Submit all questions directly attached to a topic, or choose Complete topic in its header or at the bottom for a reading-only finish. Continue to next unreviewed topic keeps the session moving. Home, sidebar, and chapter reviewed totals update immediately while the topic stays open; course progress shows 0.1% precision.

**Supporting copy:** Wrong answers count as attempted review, not mastery. Opening, scrolling, or revealing content never completes a topic. Using the completed topic’s header undo control changes current totals but preserves historical daily activity.

### Take your study space with you

Use the responsive application on a desktop, phone, or tablet browser. Choose light or dark mode. Download the standalone HTML for offline reading or install the hosted HTTPS application where your browser supports it.

**Supporting copy:** localStorage autosave has an IndexedDB browser-database mirror/fallback and visible save status. If both stores are unavailable, a warning offers export. Study state stays in the current browser and site origin; export before moving to a new device or address. There is no account or automatic cloud synchronisation.

### See where the material comes from

The Coverage view includes chapter inventories, 477 complete enumeration sets, and source corrections. Source-video examples, questions, and reflections are distinguished from added study aids. Official reference links remain available when you need to check certification guidance.

**Supporting copy:** Coverage is measured against the provided video. Use the current PeopleCert syllabus and official materials for exam planning.

### Closing call to action

**Choose one topic. Make one distinction clearer.**

Start with chapter 1, continue where you left off, or revisit a saved topic. Export your notes when you finish so your next study session is easier to begin.

## Three feature-to-benefit messages

| Feature | Learner benefit | Suggested short copy |
| --- | --- | --- |
| Complete course map with search and full outline | Find a concept and see how it relates to the chapter without relying on a shortlist | “See the connection. Then study the detail.” |
| Original questions with explanations and incorrect-answer filtering | Turn a wrong answer into a focused revision task | “Read the reasoning. Try the distinction again.” |
| Daily goals, resume, saved topics, and focus blocks | Begin a manageable session and return with a clear next step | “A study routine you can return to.” |

## Product facts for a feature strip

| Fact | Approved wording |
| --- | --- |
| Source coverage | All 16 chapters of the provided source video |
| Practices | All 34 practices presented in that course |
| Topic nodes | 1,041 navigable topic nodes |
| Examples | 1,298 practical examples, with source and added material identified |
| Study questions | 1,279 original multiple-choice learning questions |
| Separate Mock test | 40 supplied questions; 60-minute training paper; personal 80% benchmark |
| Acronyms | 55 unique acronyms across 64 contextual expansion cards |
| Named sets | 477 complete enumeration sets |
| Source checks | 48 source-video questions and reflections |
| Privacy model | No student account, backend, cloud sync, or application telemetry; study state is browser-local |
| Offline choices | Standalone HTML download; hosted offline cache after an online visit in a supported secure context |
| Hosting | Static Docker deployment with existing-port reuse and app-scoped recreation on the owner's VPS |

## Social launch post — draft, not published

> I've put my ITIL 5 revision material into Trainer, an independent study atlas with an interactive mind map, practical examples, and original questions with explanations.
>
> It covers all 16 chapters of the supplied CertCrush course. The new study home adds daily goals, saved topics, a resume action, and short focus sessions, so I can start with one useful step rather than a long revision list.
>
> Version 2.0.6 adds a separate timed Mock test from a supplied paper and answer sheet. Marks and explanations appear only after submission or expiry; the 80% target is my personal training benchmark, not an exam prediction.
>
> It works as a responsive browser application, includes a standalone offline HTML download, and can be hosted with Docker. Notes and progress stay in your browser; export them before changing devices.
>
> Source course: CertCrush, “ITIL 5 Foundation Full Course: All 16 Chapters in 3 Hours.” This is an independent personal learning resource, not an official PeopleCert publication. The original study questions are not official exam questions.
>
> Code and setup: https://github.com/lalitnayyar/itilv5foundation
>
> #ITIL #ServiceManagement #StudyTools

## User onboarding copy

### Welcome screen

**Your next useful step starts here.**

Choose a daily goal, open a topic, and check what you understand. You can explore every chapter from the start; goals are a guide, not a restriction.

**Action:** Start with chapter 1<br>
**Alternative:** Browse the full outline

### First topic

**Read, explain, then answer.**

Read the definition and example. Explain the idea in your own words, then submit each direct topic question to record attempted review. For a reading-only finish, choose Complete topic in the header or at the bottom. Save the topic if you want to revisit it, then continue to the next unreviewed topic.

**Actions:** Complete topic · Continue to next unreviewed topic · Undo completion · Save topic · Practice topic

### First incorrect answer

**One distinction to revisit.**

Read the answer reasoning and return to the topic. Retry when you are ready. The incorrect-answer filter keeps your revision list focused.

**Action:** Review incorrect answers

### Focus session

**Choose a study block that fits today.**

Start a 15-, 25-, or 45-minute timer. Keep this page open. Your focus total counts completed sessions, and you can pause whenever you need to.

**Action:** Start focus

### No saved topics yet

**Keep a short revision list.**

Open a topic and choose Save topic. It will appear here when you return to Study home.

### Privacy and moving devices

**Your work stays in this browser.**

Reviewed topics, answers, notes, saved topics, daily activity, and mock state autosave locally with a visible save status. Mock test adds only `lalit-itil-mock-tests` through the unchanged localStorage/IndexedDB database. Global exports include optional `mockTests`; older backups without it do not erase mock history. Export before changing browser, device, domain, protocol, or port. There is no cross-device sync. If saving fails in both stores, use the warning's export action before leaving.

**Actions:** Export progress · Import progress

### Offline or install prompt

**Keep the course close at hand.**

Download the standalone HTML for offline study. For a hosted application, visit over HTTPS first so a supported browser can cache it. Install using the browser's supported control; Safari may offer Add to Dock or Add to Home Screen instead.

## Screenshots for a product page

Use verified screenshots of the shipped application, not aspirational mockups or claims of physical-device testing. The v2.0.6 gallery contains 21 actual captures from the final build. Matching core and three-engine test results are recorded in [the README](../readme.md#development-and-tests).

| Message | Release image link |
| --- | --- |
| Take a timed paper separately from Practice | [Mock test attempt, desktop](screenshots/mock-test-desktop.png) |
| Check a completed score against a personal target | [Mock test result, desktop](screenshots/mock-test-result-desktop.png) |
| Revisit the supplied answers and rationales | [Read-only Mock test review](screenshots/mock-test-review-desktop.png) |
| Use the paper on a narrow viewport | [Mock test, phone-size layout](screenshots/mock-test-mobile.png) |
| Choose a dark study theme | [Mock test, dark theme](screenshots/mock-test-dark-desktop.png) |
| Spacious text-only topic study | [Guided Topic reader](screenshots/topic-reader-desktop.png) |
| Original questions within the reader | [Reader questions](screenshots/topic-reader-questions-desktop.png) |
| Full-width phone reading | [Mobile reader](screenshots/topic-reader-mobile.png) |
| Comfortable dark reading | [Dark reader](screenshots/topic-reader-dark-desktop.png) |
| Daily goals and a clear next step | [Desktop study home](screenshots/study-home-desktop.png) |
| Navigate the source-course tree | [Desktop mind map](screenshots/mind-map-desktop.png) |
| Make room for the map | [Full-window desktop pop-up](screenshots/mind-map-popup-desktop.png) |
| Read complete node labels | [Full text at readable size](screenshots/mind-map-full-text-desktop.png) |
| Explore the map on a phone-size screen | [Mobile pop-up](screenshots/mind-map-popup-mobile.png) |
| Read examples and keep a note | [Desktop topic detail](screenshots/topic-detail-desktop.png) |
| Original recall questions with reasoning | [Desktop practice](screenshots/exam-practice-desktop.png) |
| Contextual acronym recall | [Acronym cards](screenshots/abbreviations-desktop.png) |
| Transparent coverage and attribution | [Coverage and sources](screenshots/coverage-desktop.png) |
| A saved light/dark preference | [Dark theme](screenshots/dark-theme-desktop.png) |
| A narrow-screen study layout | [Mobile study home](screenshots/study-home-mobile.png) |
| Read a topic on a narrow screen | [Mobile topic detail](screenshots/topic-detail-mobile.png) |

## Publication guardrails

Describe Trainer as an independent personal study resource. The current learner-facing header, title, avatar, footer, course disclaimer, mind-map root, and manifest use Trainer; source attribution and documentation contacts retain Lalit Nayyar. State full coverage of the supplied video, not universal coverage of every current official learning outcome. Do not claim official approval, accreditation, exam guarantees, automatic cross-device sync, or universal app installation.

Use the real repository and downloads. Label the owner-supplied VPS link as an unverified direct HTTP test endpoint. Publish a production HTTPS link only after the owner has deployed and verified it. Responsive screenshots show layout behaviour; they do not prove certification on every Mac, Windows PC, or mobile device.

Historical version 2.0.3 passed 200 tests and all five Bash syntax checks. Chromium, Firefox, and WebKit each passed nine progress scenarios and responsive smoke checks; Chromium offline reload passed. These are Linux checks, not a new VPS deployment or physical-device certification. Trainer remains static: IndexedDB is browser-local, with no SQLite server, Node.js runtime, separate Docker database, volumes, or new infrastructure.

Credit the primary source wherever the product is introduced: **CertCrush, “ITIL 5 Foundation Full Course: All 16 Chapters in 3 Hours”**, https://www.youtube.com/watch?v=aI6ce3dwimA. Direct learners to [PeopleCert's current Foundation page](https://www.peoplecert.org/browse-certifications/it-governance-and-service-management/ITIL-1/itil-5-foundation-version-50-4154) for official certification details.

## Disclaimer

Prepared for **Lalit Nayyar** — **lalitnayyar@gmail.com** — **+971508320336** — **+919595353336**. This is a personal, independent study resource, not an official PeopleCert publication, course, or examination product. Added examples and original study questions are learning aids, not official exam questions. Coverage relates to the provided source video, not an assumed complete current official syllabus; no exam result is guaranteed. Source-video attribution: **CertCrush, “ITIL 5 Foundation Full Course: All 16 Chapters in 3 Hours”**, https://www.youtube.com/watch?v=aI6ce3dwimA. Check current official PeopleCert materials, syllabus, and exam rules before booking an examination.

### Historical version 2.0.4 evidence

The new screenshots show the shipped full-window map and complete wrapped labels. Readable size and branch focus support close reading; fitting the entire expanded course is an overview. Current test results are recorded in [the README](../readme.md#development-and-tests).

The final version 2.0.4 passed 201 core tests and all five Bash syntax checks. Each Linux browser engine passed 10 map scenarios, nine progress scenarios, and responsive smoke checks. Chromium offline reload passed; twelve screenshots were refreshed. No new VPS deployment or physical-device certification is claimed.

### Historical version 2.0.5 Guided study

The new Topic reader sits between Mind map and Outline. It makes space for full topic text, examples, original questions, and notes, using a searchable navigator and clear study sections. The existing mind-map experience is retained. Current evidence is recorded in [the README](../readme.md#development-and-tests); use actual application screenshots, not the design proposal, for release materials.

The finished version 2.0.5 passed **202 core tests** and all five Bash syntax checks. Each Linux browser engine passed **12 reader scenarios**, 10 map scenarios, nine progress scenarios, and responsive smoke checks. Chromium offline reload passed. Sixteen actual screenshots were refreshed; the map engine remains byte-identical to 2.0.4. No new owner-VPS or real-Docker deployment is claimed.

### Version 2.0.6 Mock test

The eight-tab order is Study home, Mind map, Topic reader, Outline, Practice, Mock test, Acronyms, Coverage (`home, map, reader, outline, practice, mock, glossary, coverage`). The separate bank leaves all existing course counts, the mind-map engine, and FreeMind content unchanged. Mock JavaScript, CSS, and the bank are embedded in both website and standalone builds. No backend, database service, or hosting change is added. Manager backups include the mock source and bank; deployment and port behavior are unchanged.

Version 2.0.6 passed 257 core tests and all five browser suites in Chromium, Firefox, and WebKit. All 21 screenshots were refreshed from the final build; matching evidence is in [the README](../readme.md#development-and-tests). The v2.0.5 results above remain historical. No owner-VPS deployment is claimed.
