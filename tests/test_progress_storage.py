#!/usr/bin/env python3
"""Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
Independent personal-study resource; not an official PeopleCert publication.
Browser storage unit tests: Python stdlib + Node VM, no server or packages.
"""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parent.parent
MODULE = ROOT / "src" / "progress-storage.js"
NODE = shutil.which("node")

# Every test uses a fresh VM. Requests and transaction commits are separate events.
HARNESS = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const code = fs.readFileSync(process.argv[1], 'utf8');
const options = JSON.parse(process.argv[2]);
const scenario = process.argv[3];
const clone = value => value === undefined ? undefined : JSON.parse(JSON.stringify(value));
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const local = new Map(Object.entries(options.local || {}));
const records = new Map(Object.entries(options.records || {}));
const writes = [];
const events = [];
const failures = { get: !!options.getError, set: !!options.setError, put: !!options.putError };
let closes = 0;
let activeWrites = 0;
let maxActiveWrites = 0;
let opens = [];
const storage = {
  get length() { if (failures.get) throw new Error('Denied'); return local.size; },
  key(index) { if (failures.get) throw new Error('Denied'); return Array.from(local.keys())[index] || null; },
  getItem(key) { if (failures.get) throw new Error('Denied'); return local.has(key) ? local.get(key) : null; },
  setItem(key, value) { if (failures.set) throw new Error('Quota exceeded'); local.set(key, String(value)); },
  removeItem(key) { if (failures.set) throw new Error('Denied'); local.delete(key); }
};
function makeDatabase() {
  return {
    objectStoreNames: { contains: () => !options.needsUpgrade },
    createObjectStore(name, config) { assert.equal(name, 'state'); assert.equal(config.keyPath, 'key'); },
    close() { closes++; },
    transaction(name, mode) {
      assert.equal(name, 'state');
      if (options.transactionThrow) throw new Error('Transaction denied');
      const tx = {
        aborted: false,
        abort() { this.aborted = true; if (this.onabort) this.onabort(); },
        objectStore() {
          function requestFor(kind, record) {
            const req = {};
            const isWrite = kind === 'put';
            if (isWrite) {
              assert.equal(mode, 'readwrite');
              activeWrites++;
              maxActiveWrites = Math.max(maxActiveWrites, activeWrites);
              writes.push(clone(record));
            }
            if (options.hangTransaction) return req;
            setTimeout(() => {
              if (tx.aborted) { if (isWrite) activeWrites--; return; }
              const failed = isWrite ? failures.put || (options.failValue && record.value === options.failValue) : options.readError;
              if (failed) {
                if (isWrite) activeWrites--;
                if (req.onerror) req.onerror();
                if (tx.onabort) tx.onabort();
                return;
              }
              req.result = isWrite ? record.key : Array.from(records, ([key, value]) => ({ key, value: clone(value) }));
              if (req.onsuccess) req.onsuccess();
              // A request can succeed and the transaction subsequently abort.
              setTimeout(() => {
                if (isWrite) activeWrites--;
                if (tx.aborted) return;
                if (isWrite && options.abortAfterSuccess) { if (tx.onabort) tx.onabort(); return; }
                if (isWrite) records.set(record.key, clone(record.value));
                if (tx.oncomplete) tx.oncomplete();
              }, options.commitDelay || 2);
            }, isWrite ? (options.writeDelay || 2) : (options.readDelay || 2));
            return req;
          }
          return {
            getAll() { return requestFor('getAll'); },
            put(record) { return requestFor('put', clone(record)); }
          };
        }
      };
      return tx;
    }
  };
}
const idb = options.noIDB ? undefined : {
  open(name, version) {
    opens.push([name, version]);
    if (options.openThrow) throw new Error('IDB denied');
    const req = {};
    if (!options.hangOpen) setTimeout(() => {
      if (options.blocked) { if (req.onblocked) req.onblocked(); return; }
      if (options.openError) { if (req.onerror) req.onerror(); return; }
      req.result = makeDatabase();
      req.transaction = { abort() {} };
      if (options.needsUpgrade && req.onupgradeneeded) req.onupgradeneeded();
      if (req.onsuccess) req.onsuccess();
    }, options.openDelay || 2);
    return req;
  }
};
const context = {
  localStorage: storage,
  indexedDB: idb,
  Event: class Event { constructor(type) { this.type = type; } },
  setTimeout: (fn, ms) => setTimeout(fn, Math.min(ms, options.timeoutCap || 5000)),
  clearTimeout,
  console,
  dispatchEvent(event) {
    assert.equal(event.type, 'atlas-storage-status');
    if (this.ATLAS_STORAGE) events.push(this.ATLAS_STORAGE.status());
    return true;
  }
};
context.window = context;
if (options.localGetterError) Object.defineProperty(context, 'localStorage', { get() { throw new Error('SecurityError'); } });
vm.createContext(context);
vm.runInContext(code, context, { filename: 'progress-storage.js' });
const api = context.ATLAS_STORAGE;
const plain = value => clone(value);
(async () => {
  await (new Function('api', 'assert', 'local', 'records', 'writes', 'events', 'failures', 'sleep', 'plain', 'context', 'stats',
    'return (async () => {' + scenario + '\n})();'))(
      api, assert, local, records, writes, events, failures, sleep, plain, context,
      () => ({ closes, maxActiveWrites, opens }));
  console.log('PASS');
})().catch(error => { console.error(error.stack); process.exitCode = 1; });
"""


@unittest.skipUnless(NODE, "Node.js is unavailable; browser module VM tests skipped")
class ProgressStorageTests(unittest.TestCase):
    def run_js(self, scenario, **options):
        result = subprocess.run(
            [NODE, "-e", HARNESS, str(MODULE), json.dumps(options), scenario],
            capture_output=True, text=True, timeout=12,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_immediate_local_save_with_no_indexeddb(self):
        self.run_js(r"""
          assert.equal(api.set('lalit-itil-reviewed', ['topic-1']), true);
          assert.equal(local.get('lalit-itil-reviewed'), '["topic-1"]');
          assert.deepEqual(plain(api.get('lalit-itil-reviewed', [])), ['topic-1']);
          assert.equal(api.status().state, 'saved');
          assert.equal(api.status().backend, 'localStorage');
          const done = await api.flush();
          assert.equal(done.state, 'saved');
          assert.match(done.message, /IndexedDB backup unavailable/);
          assert.equal(events.at(-1).state, 'saved');
        """, noIDB=True)

    def test_malformed_json_and_wrong_basic_types(self):
        self.run_js(r"""
          assert.deepEqual(plain(api.get('bad-json', [])), []);
          assert.deepEqual(plain(api.get('object-as-array', [])), []);
          assert.deepEqual(plain(api.get('array-as-object', {})), {});
          assert.deepEqual(plain(api.get('null-as-object', {})), {});
          assert.equal(api.get('wrong-string', 'system'), 'system');
          assert.equal(api.get('number', 5), 7);
          assert.equal(api.get('last-topic', null), 'topic-1');
          await api.flush();
          assert.equal(api.status().state, 'saved');
        """, noIDB=True, local={
            "bad-json": "{broken", "object-as-array": "{}", "array-as-object": "[]",
            "null-as-object": "null", "wrong-string": "12", "number": "7", "last-topic": '"topic-1"',
        })

    def test_local_get_errors_return_fallback_and_memory_status(self):
        self.run_js(r"""
          assert.deepEqual(plain(api.get('lalit-itil-reviewed', ['default'])), ['default']);
          failures.set = true;
          api.set('lalit-itil-notes', { topic: 'memory' });
          await api.flush();
          assert.deepEqual(plain(api.get('lalit-itil-notes', {})), { topic: 'memory' });
          assert.equal(api.status().state, 'memory');
          assert.equal(api.status().backend, 'memory');
          assert.equal(api.status().message, 'Progress is only kept for this open page. Export it before closing.');
        """, noIDB=True, getError=True, setError=True)

    def test_local_property_denied_degrades_without_throwing(self):
        self.run_js(r"""
          assert.equal(api.get('missing', 'fallback'), 'fallback');
          api.set('lalit-itil-theme', 'dark');
          await api.ready;
          await api.flush();
          assert.equal(api.get('lalit-itil-theme', 'system'), 'dark');
          assert.equal(api.status().state, 'memory');
        """, noIDB=True, localGetterError=True)

    def test_indexeddb_only_save_is_pending_until_commit(self):
        self.run_js(r"""
          api.set('lalit-itil-notes', { topic: 'saved note' });
          assert.equal(api.status().state, 'saving');
          await api.ready;
          assert.equal(api.status().state, 'saving');
          await api.flush();
          assert.deepEqual(records.get('lalit-itil-notes'), { topic: 'saved note' });
          assert.equal(api.status().state, 'saved');
          assert.equal(api.status().backend, 'IndexedDB');
          assert.match(api.status().message, /localStorage unavailable/);
          assert.deepEqual(stats().opens, [['itil-atlas-progress', 1]]);
        """, setError=True, writeDelay=12, needsUpgrade=True)

    def test_snapshots_are_copied_and_writes_are_ordered(self):
        self.run_js(r"""
          const note = { text: 'first' };
          api.set('lalit-itil-notes', note);
          note.text = 'second';
          api.set('lalit-itil-notes', note);
          note.text = 'third';
          const returned = api.get('lalit-itil-notes', {});
          returned.text = 'caller mutation';
          assert.deepEqual(plain(api.get('lalit-itil-notes', {})), { text: 'second' });
          await api.flush();
          assert.deepEqual(writes.map(row => row.value.text), ['first', 'second']);
          assert.deepEqual(records.get('lalit-itil-notes'), { text: 'second' });
          assert.equal(stats().maxActiveWrites, 1);
        """, setError=True, writeDelay=8)

    def test_local_durability_never_shows_saving_for_mirror(self):
        self.run_js(r"""
          api.set('lalit-itil-reviewed', ['one']);
          api.set('lalit-itil-reviewed', ['one', 'two']);
          assert.equal(api.status().state, 'saved');
          await api.flush();
          assert(events.every(event => event.state === 'saved'));
          assert.equal(api.status().backend, 'localStorage');
        """, writeDelay=10)

    def test_hydrates_missing_and_invalid_local_values(self):
        self.run_js(r"""
          assert.deepEqual(plain(api.get('lalit-itil-reviewed', [])), []);
          assert.deepEqual(plain(api.get('lalit-itil-notes', {})), {});
          assert.deepEqual(plain(api.get('lalit-itil-bookmarks', [])), []);
          await api.flush();
          assert.deepEqual(plain(api.get('lalit-itil-reviewed', [])), ['restored']);
          assert.deepEqual(plain(api.get('lalit-itil-notes', {})), { topic: 'backup' });
          assert.deepEqual(plain(api.get('lalit-itil-bookmarks', [])), ['saved-topic']);
          assert.equal(local.get('lalit-itil-reviewed'), '["restored"]');
          assert.equal(local.get('lalit-itil-notes'), '{"topic":"backup"}');
          assert.equal(api.status().state, 'saved');
        """, local={"lalit-itil-reviewed": "{}", "lalit-itil-notes": "{broken"}, records={
            "lalit-itil-reviewed": ["restored"], "lalit-itil-notes": {"topic": "backup"},
            "lalit-itil-bookmarks": ["saved-topic"],
        })

    def test_known_types_hydrate_without_prior_get_calls(self):
        self.run_js(r"""
          await api.flush();
          assert.deepEqual(plain(api.get('lalit-itil-reviewed', [])), ['backup']);
          assert.deepEqual(plain(api.get('lalit-itil-notes', {})), { topic: 'backup' });
          assert.equal(api.get('lalit-itil-theme', 'system'), 'dark');
          assert.deepEqual(records.get('lalit-itil-reviewed'), ['backup']);
          assert.deepEqual(records.get('lalit-itil-notes'), { topic: 'backup' });
        """, local={"lalit-itil-reviewed": "{}", "lalit-itil-notes": "[]", "lalit-itil-theme": "12"},
            records={"lalit-itil-reviewed": ["backup"], "lalit-itil-notes": {"topic": "backup"}, "lalit-itil-theme": "dark"})

    def test_failed_initial_idb_read_does_not_claim_saved(self):
        self.run_js(r"""
          await api.ready;
          await api.flush();
          assert.equal(api.status().state, 'memory');
          assert.equal(api.status().backend, 'memory');
          api.set('lalit-itil-theme', 'dark');
          await api.flush();
          assert.equal(api.status().state, 'saved');
          assert.equal(api.status().backend, 'IndexedDB');
        """, setError=True, readError=True)

    def test_valid_local_values_win_and_all_legacy_keys_are_mirrored(self):
        self.run_js(r"""
          assert.deepEqual(plain(api.get('lalit-itil-reviewed', [])), ['local']);
          await api.flush();
          assert.deepEqual(records.get('lalit-itil-reviewed'), ['local']);
          assert.deepEqual(records.get('lalit-itil-custom'), { retain: true });
          assert.equal(records.get('unrelated'), undefined);
          assert.equal(local.get('unrelated'), '"untouched"');
          assert(local.has('lalit-itil-reviewed'));
          assert(!Array.from(local.keys()).some(key => key.startsWith('trainer-')));
        """, local={"lalit-itil-reviewed": '["local"]', "lalit-itil-custom": '{"retain":true}', "unrelated": '"untouched"'},
            records={"lalit-itil-reviewed": ["older backup"]})

    def test_changed_key_is_never_overwritten_by_pending_hydration(self):
        self.run_js(r"""
          api.get('lalit-itil-notes', {});
          await sleep(6);
          api.set('lalit-itil-notes', { topic: 'new edit' });
          await api.flush();
          assert.deepEqual(plain(api.get('lalit-itil-notes', {})), { topic: 'new edit' });
          assert.deepEqual(records.get('lalit-itil-notes'), { topic: 'new edit' });
          assert.deepEqual(writes.map(row => row.value), [{ topic: 'new edit' }]);
          assert.equal(api.status().backend, 'IndexedDB');
        """, setError=True, readDelay=24, records={"lalit-itil-notes": {"topic": "old backup"}})

    def test_failed_mirror_is_visible_but_local_save_remains_saved(self):
        self.run_js(r"""
          api.set('lalit-itil-theme', 'dark');
          await api.flush();
          assert.equal(api.status().state, 'saved');
          assert.equal(api.status().backend, 'localStorage');
          assert.match(api.status().message, /IndexedDB backup unavailable/);
          assert.equal(records.get('lalit-itil-theme'), undefined);
        """, putError=True)

    def test_both_writes_fail_never_claim_saved(self):
        self.run_js(r"""
          api.set('lalit-itil-notes', { text: 'temporary' });
          const start = events.length;
          await api.flush();
          assert.equal(api.status().state, 'memory');
          assert(!events.slice(start).some(event => event.state === 'saved'));
          assert.deepEqual(plain(api.get('lalit-itil-notes', {})), { text: 'temporary' });
        """, setError=True, putError=True)

    def test_request_success_is_not_saved_if_transaction_aborts(self):
        self.run_js(r"""
          api.set('lalit-itil-theme', 'dark');
          await api.flush();
          assert.equal(api.status().state, 'memory');
          assert.equal(records.get('lalit-itil-theme'), undefined);
        """, setError=True, abortAfterSuccess=True)

    def test_old_success_does_not_mark_newer_failed_write_saved(self):
        self.run_js(r"""
          api.set('lalit-itil-theme', 'first');
          api.set('lalit-itil-theme', 'second');
          await api.flush();
          assert.equal(records.get('lalit-itil-theme'), 'first');
          assert.equal(api.get('lalit-itil-theme', 'system'), 'second');
          assert.equal(api.status().state, 'memory');
          assert(!events.some(event => event.state === 'saved'));
          assert.equal(events.at(-1).state, api.status().state);
        """, setError=True, failValue="second", writeDelay=7)

    def test_recovering_later_write_updates_latest_status(self):
        self.run_js(r"""
          api.set('lalit-itil-theme', 'first');
          await api.flush();
          assert.equal(api.status().state, 'memory');
          failures.put = false;
          api.set('lalit-itil-theme', 'second');
          await api.flush();
          assert.equal(api.status().state, 'saved');
          assert.equal(api.status().backend, 'IndexedDB');
          const reported = api.status(); reported.state = 'bad external change';
          assert.equal(api.status().state, 'saved');
        """, setError=True, putError=True)

    def test_open_blocked_error_throw_and_timeout_are_bounded(self):
        for failure in ("blocked", "openError", "openThrow", "hangOpen"):
            with self.subTest(failure=failure):
                self.run_js(r"""
                  api.set('lalit-itil-reviewed', ['temporary']);
                  await api.ready;
                  await api.flush();
                  assert.equal(api.status().state, 'memory');
                  assert.equal(api.status().message, 'Progress is only kept for this open page. Export it before closing.');
                """, setError=True, timeoutCap=35, **{failure: True})

    def test_transaction_timeouts_do_not_leave_saving_forever(self):
        self.run_js(r"""
          api.set('lalit-itil-notes', { text: 'temporary' });
          await api.flush();
          assert.equal(api.status().state, 'memory');
        """, setError=True, hangTransaction=True, timeoutCap=25)

    def test_flush_also_waits_for_hydration_mirror_queue(self):
        self.run_js(r"""
          const done = await api.flush();
          assert.deepEqual(records.get('lalit-itil-goals'), { topics: 9, questions: 15 });
          assert.equal(done.state, 'saved');
          assert.equal(stats().maxActiveWrites, 1);
        """, local={"lalit-itil-goals": '{"topics":9,"questions":15}'}, writeDelay=10)

    def test_unserializable_values_fail_visibly_and_recover(self):
        self.run_js(r"""
          const cyclic = {}; cyclic.self = cyclic;
          assert.equal(api.set('lalit-itil-notes', cyclic), false);
          await api.flush();
          assert.equal(api.status().state, 'memory');
          assert.equal(api.set('lalit-itil-notes', { text: 'fixed' }), true);
          await api.flush();
          assert.equal(api.status().state, 'saved');
          assert.equal(api.set('unsupported', undefined), false);
          assert.equal(api.status().state, 'memory');
        """, noIDB=True)


if __name__ == "__main__":
    unittest.main()
