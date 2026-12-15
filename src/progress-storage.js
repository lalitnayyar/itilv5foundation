/* Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
 * Independent personal-study resource; not an official PeopleCert publication.
 * Browser-only autosave: existing lalit-itil-* keys are not renamed or migrated.
 */
(function (window) {
  'use strict';

  const DATABASE = 'itil-atlas-progress';
  const STORE = 'state';
  const OPEN_TIMEOUT = 1500;
  const TRANSACTION_TIMEOUT = 3000;
  const MEMORY_MESSAGE = 'Progress is only kept for this open page. Export it before closing.';
  const entries = new Map();
  const expectedTypes = new Map([
    ['lalit-itil-reviewed', 'array'], ['lalit-itil-bookmarks', 'array'],
    ['lalit-itil-notes', 'object'], ['lalit-itil-answers', 'object'],
    ['lalit-itil-activity', 'object'], ['lalit-itil-goals', 'object'],
    ['lalit-itil-theme', 'string'], ['lalit-itil-last-topic', 'any']
  ]);
  const changed = new Set();
  const rejected = new Set();
  let revision = 0;
  let database = null;
  let idbState = 'opening';
  let idbUsable = false;
  let localAvailable = false;
  let localError = '';
  let idbError = '';
  let initialized = false;
  let queue = Promise.resolve();
  let currentStatus = null;

  function typeOf(value) {
    if (value === null || value === undefined) return 'any';
    if (Array.isArray(value)) return 'array';
    return typeof value;
  }

  function valid(value, type) {
    if (type === 'any') return value !== undefined;
    if (type === 'array') return Array.isArray(value);
    if (type === 'object') return value !== null && typeof value === 'object' && !Array.isArray(value);
    return typeof value === type && (type !== 'number' || Number.isFinite(value));
  }

  function snapshot(value) {
    const json = JSON.stringify(value);
    if (json === undefined) throw new TypeError('Progress must be JSON-serializable.');
    return { json: json, value: JSON.parse(json) };
  }

  function copy(value) {
    if (value === undefined) return value;
    try { return snapshot(value).value; } catch (_) { return value; }
  }

  function readLocal(key) {
    try {
      const raw = window.localStorage.getItem(key);
      if (raw === null) return null;
      const value = JSON.parse(raw);
      if (!valid(value, expectedTypes.get(key) || 'any')) return null;
      return snapshot(value);
    } catch (error) {
      // Malformed JSON is recoverable; denied storage access is a durability failure.
      if (!(error instanceof SyntaxError) && error.name !== 'SyntaxError') {
        localAvailable = false;
        localError = 'localStorage could not be read.';
      }
      return null;
    }
  }

  function writeLocal(key, entry) {
    try {
      window.localStorage.setItem(key, entry.json);
      entry.local = true;
      localAvailable = true;
      localError = '';
    } catch (_) {
      entry.local = false;
      localAvailable = false;
      localError = 'localStorage could not save progress.';
    }
  }

  function deriveStatus() {
    const values = Array.from(entries.values());
    const unsaved = values.filter(entry => !entry.local && !entry.idb);
    if (rejected.size) return { state: 'memory', backend: 'memory', message: MEMORY_MESSAGE };
    if (unsaved.length) {
      if (unsaved.every(entry => entry.pending) && idbState !== 'unavailable') {
        return { state: 'saving', backend: 'IndexedDB', message: 'Saving progress in this browser…' };
      }
      return { state: 'memory', backend: 'memory', message: MEMORY_MESSAGE };
    }
    if (!values.length && !localAvailable && !(idbState === 'ready' && idbUsable)) {
      if (!initialized && idbState === 'opening') {
        return { state: 'saving', backend: 'IndexedDB', message: 'Opening browser progress storage…' };
      }
      return { state: 'memory', backend: 'memory', message: MEMORY_MESSAGE };
    }
    const allLocal = values.length ? values.every(entry => entry.local) : localAvailable;
    const allIDB = values.length ? values.every(entry => entry.idb) : idbState === 'ready' && idbUsable;
    const backend = allLocal ? 'localStorage' : allIDB ? 'IndexedDB' : 'localStorage + IndexedDB';
    let message = 'Progress saved in this browser (' + backend + ').';
    if (allLocal && idbError) message += ' IndexedDB backup unavailable.';
    else if (!allLocal && localError) message += ' localStorage unavailable; IndexedDB is keeping your progress.';
    return { state: 'saved', backend: backend, message: message };
  }

  function publish() {
    const next = deriveStatus();
    if (currentStatus && currentStatus.state === next.state && currentStatus.backend === next.backend && currentStatus.message === next.message) return;
    currentStatus = next;
    window.dispatchEvent(new window.Event('atlas-storage-status'));
  }

  function status() {
    return Object.assign({}, currentStatus || deriveStatus());
  }

  function unavailable(message) {
    idbState = 'unavailable';
    idbUsable = false;
    idbError = message;
    publish();
  }

  function openDatabase() {
    return new Promise(resolve => {
      let request;
      let finished = false;
      const timer = window.setTimeout(() => finish(null, 'IndexedDB opening timed out.'), OPEN_TIMEOUT);
      function finish(db, error) {
        if (finished) { if (db) db.close(); return; }
        finished = true;
        window.clearTimeout(timer);
        if (!db) unavailable(error);
        resolve(db);
      }
      try {
        if (!window.indexedDB) { finish(null, 'IndexedDB is unavailable.'); return; }
        request = window.indexedDB.open(DATABASE, 1);
        request.onupgradeneeded = () => {
          try {
            if (finished) { request.transaction.abort(); return; }
            if (!request.result.objectStoreNames.contains(STORE)) request.result.createObjectStore(STORE, { keyPath: 'key' });
          } catch (_) { finish(null, 'IndexedDB setup failed.'); }
        };
        request.onsuccess = () => finish(request.result, '');
        request.onerror = () => finish(null, 'IndexedDB could not open.');
        request.onblocked = () => finish(null, 'IndexedDB opening was blocked.');
      } catch (_) { finish(null, 'IndexedDB is unavailable.'); }
    });
  }

  // Resolve only on transaction completion, not request success: an abort is not a save.
  function transaction(mode, operation) {
    return new Promise(resolve => {
      let tx;
      let result;
      let finished = false;
      const timer = window.setTimeout(() => {
        finish(false, 'IndexedDB operation timed out.');
        try { if (tx) tx.abort(); } catch (_) { /* Failure is already reported. */ }
      }, TRANSACTION_TIMEOUT);
      function finish(ok, error) {
        if (finished) return;
        finished = true;
        window.clearTimeout(timer);
        if (!ok) idbError = error;
        resolve({ ok: ok, value: result });
      }
      try {
        if (!database || idbState !== 'ready') { finish(false, idbError || 'IndexedDB is unavailable.'); return; }
        tx = database.transaction(STORE, mode);
        tx.oncomplete = () => finish(true, '');
        tx.onabort = () => finish(false, 'IndexedDB transaction was aborted.');
        tx.onerror = () => finish(false, 'IndexedDB could not save or read progress.');
        const request = operation(tx.objectStore(STORE));
        request.onsuccess = () => { result = request.result; };
        request.onerror = () => finish(false, 'IndexedDB could not save or read progress.');
      } catch (_) { finish(false, 'IndexedDB transaction failed.'); }
    });
  }

  function mirror(key, entry) {
    entry.pending = idbState !== 'unavailable';
    queue = queue.then(() => ready).then(async () => {
      const result = await transaction('readwrite', store => store.put({ key: key, value: copy(entry.value) }));
      // Old completions cannot change durability flags on a newer snapshot.
      if (entries.get(key) === entry) {
        entry.pending = false;
        entry.idb = result.ok;
      }
      if (result.ok) { idbUsable = true; idbError = ''; }
      publish();
    }).catch(() => {
      idbError = 'IndexedDB backup failed.';
      if (entries.get(key) === entry) { entry.pending = false; entry.idb = false; }
      publish();
    });
  }

  function get(key, fallback) {
    key = String(key);
    expectedTypes.set(key, typeOf(fallback));
    const cached = entries.get(key);
    if (changed.has(key)) return cached && valid(cached.value, typeOf(fallback)) ? copy(cached.value) : copy(fallback);
    const local = readLocal(key);
    if (local) {
      if (!cached || cached.json !== local.json) entries.set(key, Object.assign(local, { revision: 0, local: true, idb: false, pending: false }));
      else cached.local = true;
      publish();
      return copy(local.value);
    }
    publish();
    return cached && valid(cached.value, typeOf(fallback)) ? copy(cached.value) : copy(fallback);
  }

  function set(key, value) {
    key = String(key);
    changed.add(key);
    let entry;
    try {
      entry = Object.assign(snapshot(value), { revision: ++revision, local: false, idb: false, pending: false });
    } catch (_) {
      rejected.add(key);
      publish();
      return false;
    }
    rejected.delete(key);
    entries.set(key, entry);
    writeLocal(key, entry);
    mirror(key, entry);
    publish();
    return true;
  }

  async function initialize() {
    database = await openDatabase();
    if (database) {
      idbState = 'ready';
      database.onversionchange = () => {
        database.close();
        database = null;
        unavailable('IndexedDB was closed for a database upgrade.');
      };
      const result = await transaction('readonly', store => store.getAll());
      idbUsable = result.ok;
      const stored = new Map();
      if (result.ok && Array.isArray(result.value)) {
        for (const row of result.value) {
          if (row && typeof row.key === 'string') stored.set(row.key, row.value);
        }
      }
      const keys = new Set([...stored.keys(), ...expectedTypes.keys(), ...entries.keys()]);
      try {
        const local = window.localStorage;
        for (let index = 0; index < local.length; index++) {
          const key = local.key(index);
          if (key && key.startsWith('lalit-itil-')) keys.add(key);
        }
      } catch (_) {
        localAvailable = false;
        localError = 'localStorage could not be read.';
      }
      for (const key of keys) {
        // The app can set progress while the database is opening or being read.
        if (changed.has(key)) continue;
        const local = readLocal(key);
        let backup = null;
        if (stored.has(key) && valid(stored.get(key), expectedTypes.get(key) || 'any')) {
          try { backup = snapshot(stored.get(key)); } catch (_) { idbError = 'An IndexedDB progress record was invalid.'; }
        }
        if (local) {
          const entry = Object.assign(local, { revision: 0, local: true, idb: !!backup && backup.json === local.json, pending: false });
          entries.set(key, entry);
          if (!entry.idb) mirror(key, entry);
        } else if (backup) {
          const entry = Object.assign(backup, { revision: 0, local: false, idb: true, pending: false });
          entries.set(key, entry);
          writeLocal(key, entry);
        }
      }
    }
    initialized = true;
    publish();
  }

  // Probe writes as well as reads: private/file modes may expose an unusable API.
  try {
    const local = window.localStorage;
    const probe = '__atlas_storage_probe__' + Date.now() + Math.random();
    local.setItem(probe, '1');
    local.removeItem(probe);
    localAvailable = true;
  } catch (_) { localError = 'localStorage is unavailable.'; }

  // Defer initialization so the API and its never-rejecting ready promise exist first.
  const ready = Promise.resolve().then(initialize).catch(() => {
    initialized = true;
    unavailable('Browser progress storage could not initialize.');
  });

  async function flush() {
    await ready;
    let observed;
    do { observed = queue; await observed; } while (observed !== queue);
    return status();
  }

  window.ATLAS_STORAGE = { get: get, set: set, ready: ready, flush: flush, status: status };
  publish();
})(window);
