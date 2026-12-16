/* Independent user-supplied practice paper. No connection to course/practice progress.
 * UMD: window.ATLAS_MOCK or require('./mock-test.js'). No dependencies.
 * State schema 1; all times are integer epoch milliseconds. Answers are keyed by
 * canonical question ID, never by shuffled position. Pure APIs accept explicit now.
 */
(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.ATLAS_MOCK = api;
}(typeof window !== 'undefined' ? window : null, function () {
  'use strict';
  const KEY = 'lalit-itil-mock-tests';
  const TOTAL = 40;
  const LIMIT = 10;
  const MAX_TIME = 8640000000000000;
  const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const object = o => o !== null && typeof o === 'object' && !Array.isArray(o);
  const clone = o => JSON.parse(JSON.stringify(o));
  const fail = message => { throw new Error('Mock test: ' + message); };
  const time = n => Number.isSafeInteger(n) && n > 0 && n <= MAX_TIME;
  const option = n => Number.isInteger(n) && n >= 0 && n < 4;
  const escape = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));

  function validateBank(bank) {
    if (!object(bank) || typeof bank.id !== 'string' || !bank.id || !Number.isInteger(bank.revision) || bank.revision < 1 ||
        typeof bank.title !== 'string' || bank.durationMinutes !== 60 || bank.passPercent !== 80 ||
        !Array.isArray(bank.questions) || bank.questions.length !== TOTAL) fail('a valid 40-question, 60-minute, 80% bank is required.');
    const ids = new Set();
    const numbers = new Set();
    bank.questions.forEach(q => {
      if (!object(q) || typeof q.id !== 'string' || !q.id || ids.has(q.id) ||
          !Number.isInteger(q.number) || q.number < 1 || q.number > TOTAL || numbers.has(q.number) ||
          typeof q.q !== 'string' || !q.q.trim() || !Array.isArray(q.options) || q.options.length !== 4 ||
          q.options.some(s => typeof s !== 'string' || !s.trim()) || !option(q.answer) ||
          !Array.isArray(q.explanations) || q.explanations.length !== 4 || q.explanations.some(s => typeof s !== 'string') ||
          (q.statements !== undefined && (!Array.isArray(q.statements) || q.statements.some(s => typeof s !== 'string'))) ||
          (q.sourceNote !== undefined && typeof q.sourceNote !== 'string')) fail('invalid question bank.');
      ids.add(q.id);
      numbers.add(q.number);
    });
    return bank;
  }

  function emptyState(bank) {
    validateBank(bank);
    return {schema: 1, bankId: bank.id, bankRevision: bank.revision, active: null, history: []};
  }

  function validateAnswers(bank, answers) {
    if (!object(answers)) fail('answers must be an object.');
    const ids = new Set(bank.questions.map(q => q.id));
    Object.keys(answers).forEach(id => {
      if (!ids.has(id) || !option(answers[id])) fail('unknown question or invalid answer index.');
    });
  }

  function validateFlags(bank, flags) {
    const ids = new Set(bank.questions.map(q => q.id));
    if (!Array.isArray(flags) || new Set(flags).size !== flags.length || flags.some(id => !ids.has(id))) fail('invalid flags.');
  }

  function score(bank, attempt) {
    validateBank(bank);
    if (!object(attempt)) fail('an attempt is required.');
    validateAnswers(bank, attempt.answers);
    validateFlags(bank, attempt.flags === undefined ? [] : attempt.flags);
    let correct = 0;
    let answered = 0;
    bank.questions.forEach(q => {
      if (own(attempt.answers, q.id)) {
        answered++;
        if (attempt.answers[q.id] === q.answer) correct++;
      }
    });
    return {total: TOTAL, answered: answered, correct: correct, wrong: answered - correct,
      unanswered: TOTAL - answered, flagged: (attempt.flags || []).length,
      percent: correct * 100 / TOTAL, passPercent: bank.passPercent,
      passed: correct * 100 >= bank.passPercent * TOTAL};
  }

  /* options: {now, shuffle=false, random=Math.random, id}. */
  function createAttempt(bank, options) {
    validateBank(bank);
    const opts = options || {};
    const now = opts.now === undefined ? Date.now() : opts.now;
    const duration = bank.durationMinutes * 60000;
    if (!time(now) || !time(now + duration)) fail('invalid start time.');
    const order = bank.questions.map(q => q.id);
    const random = opts.random || Math.random;
    if (opts.shuffle) {
      for (let i = order.length - 1; i > 0; i--) {
        const r = random();
        if (typeof r !== 'number' || !Number.isFinite(r) || r < 0 || r >= 1) fail('invalid shuffle random value.');
        const j = Math.floor(r * (i + 1));
        [order[i], order[j]] = [order[j], order[i]];
      }
    }
    const id = opts.id === undefined ? 'mock-' + now + '-' + Math.random().toString(36).slice(2, 11) : opts.id;
    if (typeof id !== 'string' || !id || id.length > 200) fail('invalid attempt ID.');
    return {id: id, startedAt: now, deadline: now + duration, submittedAt: null,
      reason: null, order: order, answers: {}, flags: [], index: 0};
  }

  function normalizeAttempt(bank, value, completed, now) {
    if (!object(value) || typeof value.id !== 'string' || !value.id || value.id.length > 200) fail('invalid attempt.');
    const ids = new Set(bank.questions.map(q => q.id));
    if (!Array.isArray(value.order) || value.order.length !== TOTAL || new Set(value.order).size !== TOTAL ||
        value.order.some(id => !ids.has(id))) fail('order must contain all 40 unique question IDs.');
    if (!time(value.startedAt) || !time(value.deadline) || value.deadline !== value.startedAt + bank.durationMinutes * 60000 ||
        value.startedAt > now + 300000) fail('invalid start time or deadline.');
    validateAnswers(bank, value.answers);
    validateFlags(bank, value.flags);
    if (!Number.isInteger(value.index) || value.index < 0 || value.index >= TOTAL) fail('invalid question index.');
    if (completed) {
      if (!time(value.submittedAt) || value.submittedAt < value.startedAt || value.submittedAt > value.deadline ||
          value.submittedAt > now + 300000 || !['manual', 'expired'].includes(value.reason) ||
          (value.reason === 'expired' && value.submittedAt !== value.deadline) ||
          (value.reason === 'manual' && value.submittedAt >= value.deadline)) fail('invalid submission time or reason.');
    } else if (value.submittedAt !== null || value.reason !== null) fail('active attempt must not already be submitted.');
    const result = {id: value.id, startedAt: value.startedAt, deadline: value.deadline,
      submittedAt: completed ? value.submittedAt : null, reason: completed ? value.reason : null,
      order: value.order.slice(), answers: Object.assign({}, value.answers), flags: value.flags.slice(), index: value.index};
    if (completed) result.result = score(bank, result);
    return result;
  }

  function submitAttempt(bank, attempt, now) {
    validateBank(bank);
    const at = now === undefined ? Date.now() : now;
    if (!time(at)) fail('invalid current time.');
    if (attempt && attempt.submittedAt !== null && attempt.submittedAt !== undefined) return normalizeAttempt(bank, attempt, true, at);
    const result = normalizeAttempt(bank, attempt, false, at);
    if (at < result.startedAt) fail('submission precedes start.');
    result.submittedAt = Math.min(at, result.deadline);
    result.reason = at >= result.deadline ? 'expired' : 'manual';
    result.result = score(bank, result);
    return result;
  }

  /* Strict import/reload validation; supplied result/score fields are never trusted.
   * Expired active attempts are atomically moved to history using their deadline.
   */
  function normalize(bank, value, now) {
    validateBank(bank);
    const at = now === undefined ? Date.now() : now;
    if (!time(at)) fail('invalid current time.');
    if (!object(value) || value.schema !== 1 || value.bankId !== bank.id || value.bankRevision !== bank.revision ||
        !Array.isArray(value.history) || !own(value, 'active')) fail('incompatible or malformed saved state.');
    const state = emptyState(bank);
    state.history = value.history.map(a => normalizeAttempt(bank, a, true, at));
    const attemptIds = new Set(state.history.map(a => a.id));
    if (attemptIds.size !== state.history.length) fail('duplicate history attempts.');
    if (value.active !== null) {
      state.active = normalizeAttempt(bank, value.active, false, at);
      if (attemptIds.has(state.active.id)) fail('active attempt is already in history.');
      if (at >= state.active.deadline) {
        state.history.push(submitAttempt(bank, state.active, at));
        state.active = null;
      }
    }
    state.history.sort((a, b) => b.submittedAt - a.submittedAt);
    state.history = state.history.slice(0, LIMIT);
    return state;
  }

  /* Deterministic reducer shared by the UI and tests. No browser/storage needed.
   * Events: start {options}, answer {index}, clear, flag, jump {index}, submit, tick.
   * Deadline is enforced before every action, so a late click cannot alter answers.
   */
  function transition(bank, value, event, now) {
    const at = now === undefined ? Date.now() : now;
    const state = normalize(bank, value, at);
    if (!object(event) || typeof event.type !== 'string') fail('invalid event.');
    if (event.type === 'start') {
      if (state.active) fail('an attempt is already running.');
      state.active = createAttempt(bank, Object.assign({}, event.options || {}, {now: at}));
      if (state.history.some(a => a.id === state.active.id)) fail('duplicate attempt ID.');
      return state;
    }
    if (!['answer', 'clear', 'flag', 'jump', 'submit', 'tick'].includes(event.type)) fail('unknown event.');
    if (!state.active || event.type === 'tick') return state;
    const active = state.active;
    const id = active.order[active.index];
    if (event.type === 'answer') {
      if (!option(event.index)) fail('invalid answer index.');
      active.answers[id] = event.index;
    } else if (event.type === 'clear') delete active.answers[id];
    else if (event.type === 'flag') {
      active.flags = active.flags.includes(id) ? active.flags.filter(v => v !== id) : active.flags.concat(id);
    } else if (event.type === 'jump') {
      if (!Number.isInteger(event.index) || event.index < 0 || event.index >= TOTAL) fail('invalid jump index.');
      active.index = event.index;
    } else if (event.type === 'submit') {
      state.history.unshift(submitAttempt(bank, active, at));
      state.history = state.history.slice(0, LIMIT);
      state.active = null;
    }
    return state;
  }

  function create(config) {
    if (!object(config)) fail('configuration is required.');
    const bank = clone(validateBank(config.bank));
    const storage = config.storage;
    if (!storage || typeof storage.get !== 'function' || typeof storage.set !== 'function') fail('storage.get and storage.set are required.');
    const questions = new Map(bank.questions.map(q => [q.id, q]));
    let saved = emptyState(bank);
    let root = null;
    let timer = null;
    let revision = 0;
    let mode = 'intro';
    let reviewId = null;
    let reviewIndex = 0;
    let reviewFilter = 'all';
    let dialogReturn = null;
    let navigatorOpen = null;
    let notice = '';
    let storageError = '';
    const notify = () => { if (typeof config.onStatus === 'function') config.onStatus(); };
    const snapshot = () => clone(saved);
    const latest = () => saved.history.find(a => a.id === reviewId) || saved.history[0];
    const initialMode = () => saved.active ? 'attempt' : saved.history.length ? 'result' : 'intro';
    const percent = n => Number.isInteger(n) ? String(n) : n.toFixed(1);
    const clock = ms => {
      const seconds = Math.max(0, Math.ceil(ms / 1000));
      return Math.floor(seconds / 60).toString().padStart(2, '0') + ':' + (seconds % 60).toString().padStart(2, '0');
    };
    const date = n => new Date(n).toLocaleString(undefined, {dateStyle: 'medium', timeStyle: 'short'});
    const action = (name, label, extra) => '<button type="button" data-mock-action="' + name + '"' + (extra || '') + '>' + label + '</button>';

    function persist() {
      storageError = '';
      try { storage.set(KEY, snapshot()); }
      catch (_) { storageError = 'This attempt could not be saved. Keep this page open and export your progress.'; }
      notify();
    }

    function readSaved() {
      try {
        const value = storage.get(KEY, null);
        saved = value === null || value === undefined ? emptyState(bank) : normalize(bank, value);
        notice = '';
      } catch (_) {
        saved = emptyState(bank);
        notice = 'Saved mock-test data was incompatible or invalid and was not loaded. Your course progress is unchanged.';
      }
      mode = initialMode();
    }
    readSaved();
    const openedRevision = revision;
    const ready = Promise.resolve(storage.ready).then(function () {
      if (revision === openedRevision) {
        readSaved();
        // Persist expiry/recalculated results only after hydration has completed.
        if (saved.history.length || saved.active) persist();
        if (root) draw();
      } else persist();
      notify();
    }, function () {
      storageError = 'Progress storage did not finish opening. Keep this page open and export your progress.';
      if (root) draw();
      notify();
    });

    function apply(event, focus) {
      const previousActive = saved.active && saved.active.id;
      saved = transition(bank, saved, event);
      revision++;
      if (event.type === 'start') {
        reviewId = null;
        mode = 'attempt';
      } else if (previousActive && !saved.active) {
        mode = 'result';
        reviewId = previousActive;
      }
      persist();
      draw(focus);
    }

    function enforceDeadline(redraw) {
      if (!saved.active || Date.now() < saved.active.deadline) return false;
      const id = saved.active.id;
      saved = transition(bank, saved, {type: 'tick'});
      revision++;
      reviewId = id;
      mode = 'result';
      persist();
      if (redraw && root) draw('#mock-result');
      return true;
    }

    function historyHTML() {
      if (!saved.history.length) return '';
      return '<section class="mock-history" aria-labelledby="mock-history-title"><h2 id="mock-history-title">Recent attempts</h2><p class="mock-note">Latest 10 completed attempts · read-only</p><ul>' + saved.history.map(a =>
        '<li><div><strong>' + escape(date(a.submittedAt)) + '</strong><span>' + a.result.correct + '/40 · ' + percent(a.result.percent) + '% · ' + (a.result.passed ? 'Benchmark met' : 'Below benchmark') + '</span></div>' +
        action('review-history', 'Review attempt', ' data-mock-attempt="' + escape(a.id) + '" aria-label="Review attempt from ' + escape(date(a.submittedAt)) + '"') + '</li>').join('') + '</ul></section>';
    }

    function introHTML() {
      const source = bank.source || {};
      const notes = Array.isArray(source.notes) ? source.notes : [];
      return '<header class="mock-heading"><p class="mock-kicker">Separate exam mode</p><h1>' + escape(bank.title) + '</h1><p>One focused paper. Answers stay unmarked until you submit.</p></header>' +
        '<section class="mock-card mock-start-card"><h2>Before you begin</h2><div class="mock-rules"><span><strong>40</strong> questions</span><span><strong>60</strong> minutes</span><span><strong>80%</strong> personal benchmark</span></div>' +
        '<ul><li>Choose one answer per question. You can change or clear it before submission.</li><li>Use the question grid, Previous and Next. Flag questions to revisit them.</li><li>The wall-clock timer continues if you leave this tab or reload. At the deadline, your answers are submitted automatically.</li><li>Each correct answer earns one mark. Unanswered questions earn zero; there is no negative marking.</li><li>Finish test opens a confirmation. Marking and explanations appear only after submission. Submitted answers cannot be edited.</li></ul>' +
        '<p class="mock-note">This is an independently supplied practice paper, not an official certification exam. The 80% target (32/40) is your personal benchmark, not a claim about the official certification pass mark.</p>' +
        (source.label ? '<p class="mock-note"><strong>Paper source:</strong> ' + escape(source.label) + '</p>' : '') +
        (notes.length ? '<details class="mock-source-help"><summary>Paper source and editorial notes</summary><ul>' + notes.map(n => '<li>' + escape(n) + '</li>').join('') + '</ul></details>' : '') +
        '<label class="mock-shuffle"><input type="checkbox" id="mock-shuffle"> Shuffle question order (options keep their original order)</label>' +
        '<button type="button" id="mock-start" data-mock-action="start" class="mock-primary">Start 40-question test</button></section>' + historyHTML();
    }

    function questionHTML(q, index) {
      return '<p class="mock-kicker">Question ' + (index + 1) + ' / 40 · Paper question ' + q.number + '</p><h2 id="mock-question-title">' + escape(q.q) + '</h2>' +
        (q.statements && q.statements.length ? '<ol class="mock-statements">' + q.statements.map(s => '<li>' + escape(s) + '</li>').join('') + '</ol>' : '');
    }

    function counts(attempt) {
      return {answered: Object.keys(attempt.answers).length, flags: attempt.flags.length};
    }

    function navigatorHTML(attempt, index, matching, review) {
      const count = counts(attempt);
      const viewport = root && root.ownerDocument && root.ownerDocument.defaultView;
      const expanded = navigatorOpen === null ? !!(viewport && viewport.matchMedia && viewport.matchMedia('(min-width: 1051px)').matches) : navigatorOpen;
      return '<details class="mock-navigator"' + (expanded ? ' open' : '') + '><summary>Question navigator · ' + (review ? matching.length + ' shown' : count.answered + '/40 answered') + '</summary><div class="mock-nav-body"><h2>Question navigator</h2>' +
        '<p class="mock-note">' + count.answered + ' answered · ' + (TOTAL - count.answered) + ' unanswered · ' + count.flags + ' flagged</p>' +
        '<div class="mock-grid" aria-label="Jump to question">' + matching.map(i => {
          const id = attempt.order[i];
          const hasAnswer = own(attempt.answers, id);
          const flag = attempt.flags.includes(id);
          const q = questions.get(id);
          let status = hasAnswer ? 'Answered' : 'Unanswered';
          let classes = hasAnswer ? ' mock-is-answered' : '';
          if (review) {
            status = !hasAnswer ? 'Unanswered' : attempt.answers[id] === q.answer ? 'Correct' : 'Incorrect';
            classes += !hasAnswer ? '' : attempt.answers[id] === q.answer ? ' mock-is-correct' : ' mock-is-incorrect';
          }
          return '<button type="button" data-mock-jump="' + i + '" class="mock-grid-cell' + classes + (flag ? ' mock-is-flagged' : '') + '"' +
            (i === index ? ' aria-current="step"' : '') + ' aria-label="Question ' + (i + 1) + ' · paper question ' + q.number + ' · ' + status + (flag ? ' · flagged' : '') + '">' +
            (i + 1) + (flag ? '<span class="mock-flag-dot" aria-hidden="true">⚑</span>' : '') + '</button>';
        }).join('') + '</div><p class="mock-note">Filled = answered · ⚑ = flagged. Numbers follow this attempt’s order.</p></div></details>';
    }

    function activeHTML() {
      const a = saved.active;
      const q = questions.get(a.order[a.index]);
      const count = counts(a);
      const selected = a.answers[q.id];
      return '<header class="mock-live-bar"><div><span class="mock-kicker">Mock test in progress</span><strong id="mock-timer" role="timer" aria-label="Time remaining">' + clock(a.deadline - Date.now()) + '</strong></div>' +
        '<p>' + count.answered + '/40 answered · ' + (TOTAL - count.answered) + ' unanswered · ' + count.flags + ' flagged</p>' +
        '<button type="button" id="mock-submit" data-mock-action="submit" class="mock-primary">Finish test</button></header>' +
        '<p class="mock-note">No marking until submission. Time keeps running when you leave or reload.</p><div class="mock-layout"><div class="mock-main"><article id="mock-question" class="mock-card" data-mock-question-id="' + escape(q.id) + '" aria-labelledby="mock-question-title" tabindex="-1">' +
        questionHTML(q, a.index) + '<div class="mock-options" role="radiogroup" aria-labelledby="mock-question-title">' +
        q.options.map((text, i) => '<button type="button" class="mock-option' + (selected === i ? ' mock-is-selected' : '') + '" data-mock-option="' + i + '" role="radio" aria-checked="' + (selected === i) + '" tabindex="' + (selected === i || (selected === undefined && i === 0) ? '0' : '-1') + '"><span class="mock-letter" aria-hidden="true">' + 'ABCD'[i] + '</span><span>' + escape(text) + '</span></button>').join('') + '</div>' +
        '<div class="mock-tools">' + action('flag', a.flags.includes(q.id) ? 'Unflag question' : 'Flag question', ' aria-pressed="' + a.flags.includes(q.id) + '"') +
        action('clear', 'Clear answer', selected === undefined ? ' disabled' : '') + '</div></article><nav class="mock-paging" aria-label="Test questions">' +
        action('prev', '← Previous', a.index === 0 ? ' disabled' : '') + '<span>' + (a.index + 1) + ' / 40</span>' + action('next', 'Next →', a.index === TOTAL - 1 ? ' disabled' : '') + '</nav></div>' +
        navigatorHTML(a, a.index, a.order.map((_, i) => i), false) + '</div>' +
        '<dialog id="mock-submit-dialog" aria-labelledby="mock-submit-title" aria-describedby="mock-submit-summary"><h2 id="mock-submit-title">Submit this attempt?</h2><p id="mock-submit-summary">' + count.answered + ' answered · ' + (TOTAL - count.answered) + ' unanswered. Unanswered questions receive zero marks. Your answers will be locked.</p><div class="mock-tools">' +
        action('cancel-submit', 'Keep working', ' autofocus') + action('confirm-submit', 'Submit and see results', ' class="mock-primary"') + '</div></dialog>';
    }

    function resultHTML() {
      const a = latest();
      if (!a) return introHTML();
      const r = a.result;
      const elapsed = a.submittedAt - a.startedAt;
      return '<section id="mock-result" class="mock-card mock-result-card" tabindex="-1" aria-labelledby="mock-result-title"><p class="mock-kicker">Submitted · ' + escape(date(a.submittedAt)) + '</p><h1 id="mock-result-title">' + (r.passed ? 'Pass · Personal benchmark met' : 'Not passed · Below your personal benchmark') + '</h1>' +
        (a.reason === 'expired' ? '<p class="mock-expired"><strong>Time expired.</strong> Your saved answers were submitted automatically at the deadline.</p>' : '<p>Your answers are locked. You can now review the whole paper.</p>') +
        '<div class="mock-score"><strong>' + percent(r.percent) + '%</strong><span>' + r.correct + ' / 40 correct</span></div>' +
        '<div class="mock-benchmark" role="img" aria-label="Score ' + percent(r.percent) + ' percent; personal benchmark 80 percent"><span class="mock-score-fill" style="width:' + r.percent + '%"></span><i class="mock-benchmark-marker" aria-hidden="true"></i></div><div class="mock-benchmark-label"><span>Your score: ' + percent(r.percent) + '%</span><span>80% benchmark · 32/40</span></div>' +
        '<dl class="mock-result-stats"><div><dt>Correct</dt><dd>' + r.correct + '</dd></div><div><dt>Wrong</dt><dd>' + r.wrong + '</dd></div><div><dt>Unanswered</dt><dd>' + r.unanswered + '</dd></div><div><dt>Time taken</dt><dd>' + clock(elapsed) + '</dd></div></dl>' +
        '<p class="mock-note">80% is a personal practice target, not an official certification pass-mark claim. No negative marking. This paper does not change course completion or practice answers.</p><div class="mock-tools">' +
        action('review', 'Review answers', ' class="mock-primary"') + action('new-attempt', 'New attempt') + '</div></section>' + historyHTML();
    }

    function reviewMatches(a) {
      return a.order.map((_, i) => i).filter(i => {
        const id = a.order[i];
        if (reviewFilter === 'flagged') return a.flags.includes(id);
        if (reviewFilter === 'unanswered') return !own(a.answers, id);
        if (reviewFilter === 'incorrect') return own(a.answers, id) && a.answers[id] !== questions.get(id).answer;
        return true;
      });
    }

    function reviewHTML() {
      const a = latest();
      if (!a) return introHTML();
      const matching = reviewMatches(a);
      if (!matching.includes(reviewIndex)) reviewIndex = matching.length ? matching[0] : 0;
      const position = matching.indexOf(reviewIndex);
      const id = a.order[reviewIndex];
      const q = questions.get(id);
      const selected = a.answers[id];
      const answerStatus = selected === undefined ? 'Unanswered' : selected === q.answer ? 'Correct' : 'Incorrect';
      const filter = '<label for="mock-review-filter">Review filter</label><select id="mock-review-filter">' + [['all', 'All questions'], ['incorrect', 'Incorrect answers'], ['unanswered', 'Unanswered'], ['flagged', 'Flagged']].map(pair => '<option value="' + pair[0] + '"' + (reviewFilter === pair[0] ? ' selected' : '') + '>' + pair[1] + '</option>').join('') + '</select>';
      const card = matching.length ? '<article id="mock-question" class="mock-card" data-mock-question-id="' + escape(q.id) + '" aria-labelledby="mock-question-title" tabindex="-1">' + questionHTML(q, reviewIndex) +
        '<p class="mock-review-verdict"><strong>' + answerStatus + '.</strong> Your answer: ' + (selected === undefined ? 'Not answered' : 'ABCD'[selected]) + ' · Correct answer: ' + 'ABCD'[q.answer] + (a.flags.includes(id) ? ' · Flagged during test' : '') + '</p><div class="mock-review-options">' +
        q.options.map((text, i) => '<section class="mock-review-option' + (i === q.answer ? ' mock-is-correct' : selected === i ? ' mock-is-incorrect' : '') + '"><h3><span class="mock-letter">' + 'ABCD'[i] + '</span> ' + escape(text) + '</h3><p class="mock-option-label">' + (selected === i ? 'Your answer' : 'Not selected') + (q.answer === i ? ' · Correct answer' : ' · Incorrect option') + '</p><p>' + escape(q.explanations[i]) + '</p></section>').join('') + '</div>' +
        (q.sourceNote ? '<aside class="mock-source-note"><strong>Source / editorial note:</strong> ' + escape(q.sourceNote) + '</aside>' : '') + '</article><nav class="mock-paging" aria-label="Filtered review questions">' +
        action('prev', '← Previous', position <= 0 ? ' disabled' : '') + '<span>' + (position + 1) + ' / ' + matching.length + ' shown</span>' + action('next', 'Next →', position === matching.length - 1 ? ' disabled' : '') + '</nav>' :
        '<section class="mock-card mock-empty" tabindex="-1" id="mock-question"><h2>No matching questions</h2><p>' + (reviewFilter === 'incorrect' ? 'There are no answered questions marked incorrect. Unanswered questions have their own filter.' : reviewFilter === 'flagged' ? 'You did not flag any questions in this attempt.' : 'You answered every question in this attempt.') + '</p><p>Choose “All questions” to review the complete paper and all explanations.</p></section>';
      return '<section id="mock-review"><header class="mock-heading"><p class="mock-kicker">Read-only review · ' + escape(date(a.submittedAt)) + '</p><h1>Review your answers</h1><p>' + a.result.correct + '/40 · ' + percent(a.result.percent) + '% · ' + (a.result.passed ? 'Benchmark met' : 'Below benchmark') + '</p><div class="mock-tools">' + action('results', 'Back to results') + action('new-attempt', 'New attempt') + '</div></header><div class="mock-review-controls">' + filter + '<span role="status">' + matching.length + ' matching questions</span></div><div class="mock-layout"><div class="mock-main">' + card + '</div>' + navigatorHTML(a, reviewIndex, matching, true) + '</div></section>';
    }

    function draw(focus) {
      if (!root) return;
      enforceDeadline(false);
      if (mode === 'attempt' && !saved.active) mode = initialMode();
      const navigator = root.querySelector('.mock-navigator');
      if (navigator) navigatorOpen = navigator.open;
      root.innerHTML = (notice ? '<p class="mock-notice" role="status">' + escape(notice) + '</p>' : '') +
        (storageError ? '<p class="mock-notice" role="alert">' + escape(storageError) + '</p>' : '') +
        (mode === 'attempt' ? activeHTML() : mode === 'review' ? reviewHTML() : mode === 'result' ? resultHTML() : introHTML());
      if (focus) {
        const target = root.querySelector(focus);
        if (target) target.focus({preventScroll: false});
      }
    }

    function closeDialog() {
      if (!root) return;
      const dialog = root.querySelector('#mock-submit-dialog');
      if (dialog && dialog.open) dialog.close();
      const target = dialogReturn || root.querySelector('#mock-submit');
      dialogReturn = null;
      if (target && target.isConnected) target.focus();
    }

    function handleCancel(event) {
      if (event.target.id !== 'mock-submit-dialog') return;
      event.preventDefault();
      closeDialog();
    }

    function handleClick(event) {
      const button = event.target.closest('button');
      if (!button || !root || !root.contains(button) || button.disabled) return;
      if (enforceDeadline(true)) return;
      if (button.hasAttribute('data-mock-option')) {
        if (mode === 'attempt' && saved.active) apply({type: 'answer', index: Number(button.dataset.mockOption)}, '[data-mock-option="' + button.dataset.mockOption + '"]');
        return;
      }
      if (button.hasAttribute('data-mock-jump')) {
        const index = Number(button.dataset.mockJump);
        if (mode === 'attempt' && saved.active) apply({type: 'jump', index: index}, '#mock-question');
        else if (mode === 'review' && reviewMatches(latest()).includes(index)) { reviewIndex = index; draw('#mock-question'); }
        return;
      }
      const name = button.dataset.mockAction;
      if (!name) return;
      if (name === 'start' || name === 'new-attempt') {
        const checkbox = root.querySelector('#mock-shuffle');
        apply({type: 'start', options: {shuffle: !!(checkbox && checkbox.checked)}}, '#mock-question');
      } else if (name === 'submit' && saved.active) {
        const dialog = root.querySelector('#mock-submit-dialog');
        dialogReturn = button;
        if (dialog && !dialog.open) dialog.showModal();
      } else if (name === 'cancel-submit') closeDialog();
      else if (name === 'confirm-submit' && saved.active) {
        closeDialog();
        apply({type: 'submit'}, '#mock-result');
      } else if (name === 'flag' || name === 'clear') {
        if (mode === 'attempt' && saved.active) apply({type: name}, '[data-mock-action="flag"]');
      } else if (name === 'next' || name === 'prev') {
        const delta = name === 'next' ? 1 : -1;
        if (mode === 'attempt' && saved.active) {
          const index = saved.active.index + delta;
          if (index >= 0 && index < TOTAL) apply({type: 'jump', index: index}, '#mock-question');
        } else if (mode === 'review') {
          const matching = reviewMatches(latest());
          const i = matching.indexOf(reviewIndex) + delta;
          if (i >= 0 && i < matching.length) { reviewIndex = matching[i]; draw('#mock-question'); }
        }
      } else if (name === 'review' || name === 'review-history') {
        reviewId = name === 'review-history' ? button.dataset.mockAttempt : latest().id;
        reviewFilter = 'all';
        reviewIndex = 0;
        mode = 'review';
        draw('#mock-question');
      } else if (name === 'results') { mode = 'result'; draw('#mock-result'); }
    }

    function handleChange(event) {
      if (event.target.id === 'mock-review-filter' && mode === 'review') {
        const filter = event.target.value;
        if (['all', 'incorrect', 'unanswered', 'flagged'].includes(filter)) {
          reviewFilter = filter;
          reviewIndex = 0;
          draw('#mock-review-filter');
        }
      }
    }

    function handleKey(event) {
      const target = event.target;
      if (!target.hasAttribute('data-mock-option') || mode !== 'attempt' || !saved.active) return;
      if (!['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      event.preventDefault();
      if (enforceDeadline(true)) return;
      const current = Number(target.dataset.mockOption);
      const index = event.key === 'Home' ? 0 : event.key === 'End' ? 3 : (current + (event.key === 'ArrowUp' || event.key === 'ArrowLeft' ? 3 : 1)) % 4;
      apply({type: 'answer', index: index}, '[data-mock-option="' + index + '"]');
    }

    function deactivate() {
      if (timer !== null) { clearInterval(timer); timer = null; }
      if (root) {
        const dialog = root.querySelector('#mock-submit-dialog');
        if (dialog && dialog.open) dialog.close();
        root.removeEventListener('click', handleClick);
        root.removeEventListener('change', handleChange);
        root.removeEventListener('keydown', handleKey);
        root.removeEventListener('cancel', handleCancel, true);
      }
      dialogReturn = null;
      root = null;
    }

    function render(container) {
      if (!container || typeof container.querySelector !== 'function') fail('a DOM container is required.');
      deactivate();
      enforceDeadline(false);
      container.innerHTML = '<section id="mock-test" aria-label="Mock test"></section>';
      root = container.querySelector('#mock-test');
      root.addEventListener('click', handleClick);
      root.addEventListener('change', handleChange);
      root.addEventListener('keydown', handleKey);
      root.addEventListener('cancel', handleCancel, true);
      draw();
      timer = setInterval(function () {
        if (!root || enforceDeadline(true) || !saved.active) return;
        const node = root.querySelector('#mock-timer');
        if (node) {
          const remaining = saved.active.deadline - Date.now();
          node.textContent = clock(remaining);
          node.classList.toggle('mock-time-low', remaining <= 300000);
        }
      }, 1000);
    }

    function exportState() { enforceDeadline(true); return snapshot(); }
    function importState(value) {
      const incoming = normalize(bank, value);
      saved = incoming;
      revision++;
      mode = initialMode();
      reviewId = null;
      reviewFilter = 'all';
      reviewIndex = 0;
      notice = '';
      persist();
      draw();
      return snapshot();
    }
    return {render: render, deactivate: deactivate, ready: ready,
      exportState: exportState, importState: importState, state: exportState};
  }

  return {STORAGE_KEY: KEY, create: create, validateBank: validateBank, emptyState: emptyState,
    createAttempt: createAttempt, score: score, normalize: normalize,
    submitAttempt: submitAttempt, transition: transition};
}));
