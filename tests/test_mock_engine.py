#!/usr/bin/env python3
"""Mock-test contract tests. Python stdlib + Node; no browser, server, or build.

All synthetic questions below are test fixtures, never a user-visible paper.
"""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parent.parent
MODULE = ROOT / "src" / "mock-test.js"
NODE = shutil.which("node")

HARNESS = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const M = require(process.argv[1]);
const copy = value => JSON.parse(JSON.stringify(value));
const NOW = 1800000000000;
let wall = NOW;
const RealDate = Date;
global.Date = class extends RealDate { static now() { return wall; } };
const bank = {
  id: 'fixture-only', title: 'Synthetic test fixture', revision: 1,
  durationMinutes: 60, passPercent: 80,
  source: {kind: 'user-provided', label: 'Fixture source', notes: ['Fixture editorial note']},
  questions: Array.from({length: 40}, (_, i) => ({
    id: 'fixture-q' + (i + 1), number: i + 1, q: 'Fixture prompt ' + (i + 1),
    options: ['Fixture A', 'Fixture B', 'Fixture C', 'Fixture D'], answer: i % 4,
    explanations: [0, 1, 2, 3].map(n => 'SECRET_RATIONALE_' + (i + 1) + '_' + n),
    ...(i === 0 ? {statements: ['Fixture statement <one>', 'Fixture statement two']} : {}),
    ...(i === 27 ? {sourceNote: 'SECRET_EDITORIAL_DUPLICATE_DISTRACTOR'} : {})
  }))
};
function attempt(options = {}) { return M.createAttempt(bank, {now: NOW, id: 'attempt-1', ...options}); }
function state(a = attempt()) { const s = M.emptyState(bank); s.active = a; return s; }
function answered(correct, wrong = 0) {
  const a = attempt();
  bank.questions.forEach((q, i) => { if (i < correct + wrong) a.answers[q.id] = i < correct ? q.answer : (q.answer + 1) % 4; });
  return a;
}
function completed(a = attempt(), at = NOW + 1000) { return M.submitAttempt(bank, a, at); }
function stored(value, pending) {
  let current = value === undefined ? null : copy(value);
  const writes = [];
  return {
    ready: pending || Promise.resolve(), writes,
    get(key, fallback) { assert.equal(key, 'lalit-itil-mock-tests'); return current === null ? fallback : copy(current); },
    set(key, v) { assert.equal(key, 'lalit-itil-mock-tests'); current = copy(v); writes.push(copy(v)); },
    replace(v) { current = copy(v); }, value() { return copy(current); }
  };
}
// Minimal DOM boundary for scoped event and markup tests; not a browser emulator.
function mount(controller) {
  const handlers = new Map();
  const mockRoot = {
    innerHTML: '', contains: () => true,
    addEventListener(type, fn) { handlers.set(type, fn); },
    removeEventListener(type) { handlers.delete(type); },
    querySelector() { return null; }
  };
  const container = {innerHTML: '', querySelector: () => mockRoot};
  controller.render(container);
  function click(attrs) {
    const button = {
      disabled: false, dataset: attrs, hasAttribute(name) {
        return name === 'data-mock-option' ? 'mockOption' in attrs : name === 'data-mock-jump' ? 'mockJump' in attrs : false;
      }
    };
    handlers.get('click')({target: {closest: () => button}});
  }
  return {root: mockRoot, handlers, click};
}
(async function () {
"""


@unittest.skipUnless(NODE, "Node.js is required")
class MockEngineTests(unittest.TestCase):
    def run_js(self, code):
        script = HARNESS + code + "\n})().catch(error => { console.error(error.stack); process.exit(1); });\n"
        result = subprocess.run(
            [NODE, "-e", script, str(MODULE)],
            text=True, capture_output=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_commonjs_and_browser_global_exports(self):
        self.run_js("""
const context = {window: {}};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), context);
assert.equal(typeof context.window.ATLAS_MOCK.create, 'function');
assert.equal(typeof M.transition, 'function');
assert.equal(M.STORAGE_KEY, 'lalit-itil-mock-tests');
assert.ok(!/<\\/script/i.test(fs.readFileSync(process.argv[1], 'utf8')));
""")

    def test_bank_must_have_exactly_40_valid_questions(self):
        self.run_js("""
for (const mutate of [b => b.questions.pop(), b => b.questions.push(b.questions[0]),
  b => b.questions[1].id = b.questions[0].id, b => b.questions[1].number = 1,
  b => b.questions[0].answer = true, b => b.questions[0].options.pop(),
  b => b.durationMinutes = 59, b => b.passPercent = 65]) {
  const b = copy(bank); mutate(b); assert.throws(() => M.validateBank(b), Error);
}
assert.equal(M.validateBank(bank), bank);
""")

    def test_blank_attempt_has_40_unanswered(self):
        self.run_js("""
assert.deepEqual(M.score(bank, attempt()), {total: 40, answered: 0, correct: 0, wrong: 0,
  unanswered: 40, flagged: 0, percent: 0, passPercent: 80, passed: false});
""")

    def test_exact_80_percent_passes(self):
        self.run_js("""
const result = M.score(bank, answered(32));
assert.equal(result.correct, 32); assert.equal(result.percent, 80);
assert.equal(result.unanswered, 8); assert.equal(result.passed, true);
""")

    def test_31_of_40_fails_without_rounding(self):
        self.run_js("""
const result = M.score(bank, answered(31, 9));
assert.equal(result.percent, 77.5); assert.equal(result.passed, false);
assert.equal(result.wrong, 9); assert.equal(result.unanswered, 0);
""")

    def test_no_negative_marking_and_flag_count_independent(self):
        self.run_js("""
const a = answered(1, 38); a.flags = [bank.questions[0].id, bank.questions[39].id];
const r = M.score(bank, a);
assert.equal(r.percent, 2.5); assert.equal(r.wrong, 38); assert.equal(r.unanswered, 1);
assert.equal(r.flagged, 2); assert.equal(r.answered, 39);
""")

    def test_all_correct_and_all_wrong(self):
        self.run_js("""
assert.equal(M.score(bank, answered(40)).percent, 100);
assert.equal(M.score(bank, answered(0, 40)).percent, 0);
assert.equal(M.score(bank, answered(0, 40)).wrong, 40);
""")

    def test_reject_boolean_string_null_and_out_of_range_answers(self):
        self.run_js("""
for (const value of [true, false, '0', '3', null, -1, 4, 1.5, NaN, Infinity, undefined]) {
  const a = attempt(); a.answers[bank.questions[0].id] = value;
  assert.throws(() => M.score(bank, a), Error);
  assert.throws(() => M.normalize(bank, state(a), NOW), Error);
}
""")

    def test_reject_unknown_question_ids(self):
        self.run_js("""
const a = attempt(); a.answers['unknown'] = 0;
assert.throws(() => M.normalize(bank, state(a), NOW), Error);
const b = attempt(); b.flags.push('unknown');
assert.throws(() => M.normalize(bank, state(b), NOW), Error);
""")

    def test_canonical_order_requires_all_unique_ids(self):
        self.run_js("""
for (const mutate of [a => a.order.pop(), a => a.order.push('unknown'),
  a => a.order[0] = 'unknown', a => a.order[1] = a.order[0]]) {
  const a = attempt(); mutate(a); assert.throws(() => M.normalize(bank, state(a), NOW), Error);
}
""")

    def test_default_original_order_and_empty_flags(self):
        self.run_js("""
const a = attempt(); assert.deepEqual(a.order, bank.questions.map(q => q.id));
assert.deepEqual(a.answers, {}); assert.deepEqual(a.flags, []); assert.equal(a.index, 0);
assert.equal(a.deadline - a.startedAt, 3600000); assert.equal(a.submittedAt, null);
""")

    def test_shuffle_retains_question_identity_after_reload(self):
        self.run_js("""
const a = attempt({shuffle: true, random: () => 0});
assert.notDeepEqual(a.order, bank.questions.map(q => q.id));
assert.equal(new Set(a.order).size, 40);
const q = bank.questions.find(q => q.id === a.order[0]);
let s = M.transition(bank, state(a), {type: 'answer', index: q.answer}, NOW + 100);
s = M.normalize(bank, copy(s), NOW + 200);
assert.deepEqual(s.active.order, a.order);
assert.equal(s.active.answers[q.id], q.answer); assert.equal(M.score(bank, s.active).correct, 1);
""")

    def test_shuffle_rejects_invalid_rng(self):
        self.run_js("""
for (const n of [-1, 1, NaN, Infinity, '0']) assert.throws(() => attempt({shuffle: true, random: () => n}), Error);
""")

    def test_answer_change_clear_flag_and_jump_are_immutable(self):
        self.run_js("""
const original = state();
let s = M.transition(bank, original, {type: 'answer', index: 0}, NOW + 1);
s = M.transition(bank, s, {type: 'answer', index: 2}, NOW + 2);
s = M.transition(bank, s, {type: 'flag'}, NOW + 3);
assert.equal(s.active.answers['fixture-q1'], 2); assert.deepEqual(s.active.flags, ['fixture-q1']);
s = M.transition(bank, s, {type: 'clear'}, NOW + 4);
assert.deepEqual(s.active.answers, {}); assert.deepEqual(s.active.flags, ['fixture-q1']);
s = M.transition(bank, s, {type: 'flag'}, NOW + 5);
s = M.transition(bank, s, {type: 'jump', index: 39}, NOW + 6);
assert.equal(s.active.index, 39); assert.deepEqual(s.active.flags, []);
assert.deepEqual(original.active.answers, {}); assert.equal(original.active.index, 0);
""")

    def test_deadline_auto_submits_at_exact_wall_clock(self):
        self.run_js("""
const s = state(answered(32));
assert.ok(M.normalize(bank, s, NOW + 3599999).active);
const expired = M.normalize(bank, s, NOW + 3600000);
assert.equal(expired.active, null); assert.equal(expired.history.length, 1);
assert.equal(expired.history[0].reason, 'expired');
assert.equal(expired.history[0].submittedAt, NOW + 3600000);
assert.equal(expired.history[0].result.percent, 80);
""")

    def test_late_answer_cannot_change_deadline_answers(self):
        self.run_js("""
const a = attempt(); a.answers['fixture-q1'] = 1;
const s = M.transition(bank, state(a), {type: 'answer', index: 0}, NOW + 7200000);
assert.equal(s.active, null); assert.equal(s.history[0].answers['fixture-q1'], 1);
assert.equal(s.history[0].submittedAt, a.deadline);
""")

    def test_manual_submission_idempotent_and_answers_locked(self):
        self.run_js("""
let s = M.transition(bank, state(answered(32, 8)), {type: 'submit'}, NOW + 1000);
const completedSnapshot = copy(s);
for (const event of [{type:'submit'}, {type:'answer',index:0}, {type:'clear'}, {type:'flag'}, {type:'jump',index:2}])
  s = M.transition(bank, s, event, NOW + 2000);
assert.deepEqual(s, completedSnapshot);
const a = s.history[0]; assert.equal(a.reason, 'manual');
assert.deepEqual(M.submitAttempt(bank, a, NOW + 2000), a);
""")

    def test_repeated_expiry_does_not_duplicate_history(self):
        self.run_js("""
let s = M.normalize(bank, state(), NOW + 4000000);
for (let i = 0; i < 5; i++) s = M.normalize(bank, s, NOW + 5000000);
assert.equal(s.history.length, 1); assert.equal(s.active, null);
""")

    def test_history_keeps_latest_ten_and_recalculates_forged_scores(self):
        self.run_js("""
const s = M.emptyState(bank);
for (let i = 0; i < 13; i++) {
  const a = attempt({id:'attempt-' + i});
  const done = completed(a, NOW + i + 1);
  done.result = {percent:100, correct:40, passed:true};
  s.history.unshift(done);
}
const n = M.normalize(bank, s, NOW + 1000);
assert.equal(n.history.length, 10); assert.equal(n.history[0].id, 'attempt-12');
assert.equal(n.history[9].id, 'attempt-3');
assert.equal(n.history[0].result.percent, 0); assert.equal(n.history[0].result.passed, false);
""")

    def test_new_attempt_preserves_readonly_history_and_starts_empty(self):
        self.run_js("""
let s = M.transition(bank, state(answered(40)), {type:'submit'}, NOW + 1000);
s = M.transition(bank, s, {type:'start', options:{id:'attempt-2'}}, NOW + 2000);
assert.deepEqual(s.active.answers, {}); assert.deepEqual(s.active.flags, []);
assert.equal(s.active.index, 0); assert.equal(s.history[0].result.percent, 100);
assert.equal(s.history[0].id, 'attempt-1');
assert.throws(() => M.transition(bank, s, {type:'start'}, NOW + 3000), Error);
""")

    def test_reject_mismatched_bank_and_schema(self):
        self.run_js("""
for (const mutate of [s => s.schema = 2, s => s.bankId = 'other', s => s.bankRevision = 2,
  s => delete s.active, s => s.history = {}, s => s.active = undefined]) {
  const s = state(); mutate(s); assert.throws(() => M.normalize(bank, s, NOW), Error);
}
for (const v of [undefined, null, false, '', [], 0]) assert.throws(() => M.normalize(bank, v, NOW), Error);
""")

    def test_reject_unsafe_time_and_deadline_values(self):
        self.run_js("""
for (const mutate of [a => a.startedAt = '1800000000000', a => a.startedAt = 0,
  a => a.startedAt = NaN, a => a.deadline = Infinity, a => a.deadline++,
  a => a.deadline = Number.MAX_SAFE_INTEGER,
  a => { a.startedAt = NOW + 300001; a.deadline = a.startedAt + 3600000; }]) {
  const a = attempt(); mutate(a); assert.throws(() => M.normalize(bank, state(a), NOW), Error);
}
for (const now of [0, '1800000000000', true, Infinity, -1, 8640000000000000])
  assert.throws(() => M.createAttempt(bank, {now}), Error);
assert.throws(() => completed(attempt(), NOW - 1), Error);
""")

    def test_reject_bad_flags_indices_and_submission_metadata(self):
        self.run_js("""
for (const mutate of [a => a.flags = ['fixture-q1','fixture-q1'], a => a.flags = {},
  a => a.index = -1, a => a.index = 40, a => a.index = '1', a => a.index = true,
  a => a.submittedAt = NOW + 1, a => a.reason = 'manual']) {
  const a = attempt(); mutate(a); assert.throws(() => M.normalize(bank, state(a), NOW), Error);
}
for (const mutate of [a => a.submittedAt = null, a => a.submittedAt = a.deadline + 1,
  a => a.submittedAt = NOW - 1, a => a.reason = 'expired', a => a.reason = 'other']) {
  const s = M.emptyState(bank); const a = completed(); mutate(a); s.history = [a];
  assert.throws(() => M.normalize(bank, s, NOW + 1000), Error);
}
""")

    def test_reject_duplicate_attempt_identity(self):
        self.run_js("""
const s = state(); s.history = [completed()];
assert.throws(() => M.normalize(bank, s, NOW + 1000), Error);
s.active = null; s.history.push(copy(s.history[0]));
assert.throws(() => M.normalize(bank, s, NOW + 1000), Error);
""")

    def test_controller_rehydrates_after_storage_ready(self):
        self.run_js("""
let release; const pending = new Promise(r => release = r);
const storage = stored(null, pending); let notices = 0;
const c = M.create({bank, storage, onStatus: () => notices++});
assert.equal(c.state().active, null);
storage.replace(state(answered(17))); release(); await c.ready;
assert.equal(Object.keys(c.state().active.answers).length, 17);
assert.ok(notices > 0); assert.equal(storage.value().bankId, bank.id);
""")

    def test_user_import_during_hydration_is_not_overwritten(self):
        self.run_js("""
let release; const pending = new Promise(r => release = r);
const storage = stored(null, pending); const c = M.create({bank, storage});
const user = state(answered(9)); c.importState(user);
storage.replace(state(answered(2))); release(); await c.ready;
assert.equal(Object.keys(c.state().active.answers).length, 9);
assert.equal(Object.keys(storage.value().active.answers).length, 9);
""")

    def test_user_start_during_hydration_is_not_overwritten(self):
        self.run_js("""
let release; const pending = new Promise(r => release = r);
const storage = stored(null, pending); const c = M.create({bank, storage});
const dom = mount(c);
dom.click({mockAction:'start'}); dom.click({mockOption:'2'});
const startedId = c.state().active.id;
storage.replace(state(answered(20))); release(); await c.ready;
assert.equal(c.state().active.id, startedId);
assert.deepEqual(c.state().active.answers, {'fixture-q1':2});
c.deactivate(); assert.equal(dom.handlers.size, 0);
""")

    def test_import_is_transactional_and_deep_snapshot_is_independent(self):
        self.run_js("""
const storage = stored(state(answered(5))); const c = M.create({bank, storage}); await c.ready;
const before = c.state(); const writes = storage.writes.length;
const invalid = copy(before); invalid.active.answers['fixture-q1'] = true;
assert.throws(() => c.importState(invalid), Error);
assert.deepEqual(c.state(), before); assert.equal(storage.writes.length, writes);
const exported = c.exportState(); exported.active.answers['fixture-q1'] = 3; exported.active.order.reverse();
assert.deepEqual(c.state(), before);
const incoming = state(answered(4)); c.importState(incoming); incoming.active.answers['fixture-q1'] = 3;
assert.equal(c.state().active.answers['fixture-q1'], 0);
""")

    def test_export_and_state_enforce_expiry_while_deactivated(self):
        self.run_js("""
const storage = stored(state(answered(31))); const c = M.create({bank, storage}); await c.ready;
c.deactivate(); wall = NOW + 7200000;
const s = c.exportState(); assert.equal(s.active, null);
assert.equal(s.history[0].reason, 'expired'); assert.equal(s.history[0].result.percent, 77.5);
assert.equal(c.state().history.length, 1); assert.equal(storage.value().active, null);
""")

    def test_reload_after_deadline_submits_once(self):
        self.run_js("""
wall = NOW + 7200000; const storage = stored(state(answered(32)));
const c = M.create({bank, storage}); await c.ready;
assert.equal(c.state().history.length, 1); assert.equal(c.state().active, null);
const d = M.create({bank, storage}); await d.ready;
assert.equal(d.state().history.length, 1); assert.equal(d.state().history[0].result.passed, true);
""")

    def test_invalid_reload_is_safe_but_explicit_import_throws(self):
        self.run_js("""
const storage = stored({schema:999}); const c = M.create({bank, storage}); await c.ready;
assert.equal(c.state().active, null); assert.deepEqual(c.state().history, []);
assert.throws(() => c.importState({schema:999}), Error);
const dom = mount(c); assert.match(dom.root.innerHTML, /incompatible or invalid/); c.deactivate();
""")

    def test_storage_rejection_does_not_break_in_memory_attempt(self):
        self.run_js("""
const storage = stored(null, Promise.reject(new Error('storage unavailable')));
const c = M.create({bank, storage}); await c.ready;
storage.set = () => { throw new Error('quota'); };
c.importState(state(answered(7))); assert.equal(Object.keys(c.state().active.answers).length, 7);
const dom = mount(c); assert.match(dom.root.innerHTML, /could not be saved/); c.deactivate();
""")

    def test_active_markup_never_leaks_correctness_or_rationale(self):
        self.run_js("""
const storage = stored(state(answered(4))); const c = M.create({bank, storage}); await c.ready;
const dom = mount(c); const html = dom.root.innerHTML;
for (const token of ['SECRET_RATIONALE', 'SECRET_EDITORIAL', 'mock-is-correct', 'mock-is-incorrect',
  'Correct answer', 'Your score', 'mock-result', 'mock-review-verdict']) assert.ok(!html.includes(token), token);
for (const token of ['id="mock-question"','id="mock-timer"','id="mock-submit"','id="mock-submit-dialog"',
  'role="radiogroup"','role="radio"','aria-checked="true"','data-mock-option="0"',
  'data-mock-jump="39"','data-mock-action="flag"','Fixture statement &lt;one&gt;']) assert.ok(html.includes(token), token);
assert.ok(!/data-(action|answer)=/.test(html)); c.deactivate();
""")

    def test_review_has_all_option_explanations_and_q28_source_note(self):
        self.run_js("""
const s = M.emptyState(bank); s.history = [completed(answered(31, 8))];
const c = M.create({bank, storage:stored(s)}); await c.ready;
const dom = mount(c); assert.match(dom.root.innerHTML, /77.5%/);
dom.click({mockAction:'review'});
for (let n = 0; n < 4; n++) assert.ok(dom.root.innerHTML.includes('SECRET_RATIONALE_1_' + n));
assert.ok(dom.root.innerHTML.includes('id="mock-review-filter"'));
dom.click({mockJump:'27'}); assert.ok(dom.root.innerHTML.includes('SECRET_EDITORIAL_DUPLICATE_DISTRACTOR'));
assert.ok(!dom.root.innerHTML.includes('data-mock-option=')); c.deactivate();
""")

    def test_review_filters_and_useful_empty_state(self):
        self.run_js("""
const a = answered(31, 8); a.flags = ['fixture-q1', 'fixture-q40'];
const s = M.emptyState(bank); s.history = [completed(a)];
const c = M.create({bank, storage:stored(s)}); await c.ready; const dom = mount(c);
dom.click({mockAction:'review'});
function filter(value) { dom.handlers.get('change')({target:{id:'mock-review-filter',value}}); }
filter('incorrect'); assert.match(dom.root.innerHTML, /8 matching questions/);
assert.match(dom.root.innerHTML, /data-mock-question-id="fixture-q32"/);
filter('unanswered'); assert.match(dom.root.innerHTML, /1 matching questions/);
assert.match(dom.root.innerHTML, /data-mock-question-id="fixture-q40"/);
filter('flagged'); assert.match(dom.root.innerHTML, /2 matching questions/);
c.importState({ ...s, history:[completed(answered(40))] }); dom.click({mockAction:'review'});
filter('incorrect'); assert.match(dom.root.innerHTML, /No matching questions/);
assert.match(dom.root.innerHTML, /Unanswered questions have their own filter/); c.deactivate();
""")

    def test_radio_arrow_home_end_keyboard(self):
        self.run_js("""
const c = M.create({bank, storage:stored(state())}); await c.ready; const dom = mount(c);
function key(name, from) {
  let prevented = false;
  dom.handlers.get('keydown')({key:name, target:{hasAttribute:()=>true,dataset:{mockOption:String(from)}},
    preventDefault() { prevented = true; }});
  assert.equal(prevented, true);
}
key('ArrowRight', 0); assert.equal(c.state().active.answers['fixture-q1'], 1);
key('ArrowUp', 0); assert.equal(c.state().active.answers['fixture-q1'], 3);
key('Home', 2); assert.equal(c.state().active.answers['fixture-q1'], 0);
key('End', 0); assert.equal(c.state().active.answers['fixture-q1'], 3); c.deactivate();
""")

    def test_public_controller_contract_and_mount_cleanup(self):
        self.run_js("""
const c = M.create({bank, storage:stored()}); await c.ready;
for (const name of ['render','deactivate','exportState','importState','state']) assert.equal(typeof c[name], 'function');
assert.ok(c.ready instanceof Promise);
const first = mount(c); assert.equal(first.handlers.size, 4);
const second = mount(c); assert.equal(first.handlers.size, 0); assert.equal(second.handlers.size, 4);
c.deactivate(); c.deactivate(); assert.equal(second.handlers.size, 0);
""")


if __name__ == "__main__":
    unittest.main()
