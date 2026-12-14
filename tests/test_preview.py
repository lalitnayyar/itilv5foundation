"""Real temporary preview tests; no Docker, external network or permanent services.

Author: Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
Personal learning/revision resource, not an official PeopleCert publication.
"""
import importlib.util
import os
from pathlib import Path
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

PREVIEW = Path(__file__).resolve().parents[1] / 'scripts/preview.py'
spec = importlib.util.spec_from_file_location('preview_under_test', PREVIEW)
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='itil-preview-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.directory = self.root / 'dist with spaces'
        self.directory.mkdir()
        (self.directory / 'index.html').write_text('temporary preview test')
        self.status = self.root / '.runtime/development-status.txt'

    def launch(self, port='auto'):
        process = subprocess.Popen([sys.executable, str(PREVIEW), '--port', port,
                                    '--bind', '127.0.0.1', '--directory', str(self.directory),
                                    '--status-file', str(self.status)],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        def stop():
            if process.poll() is None:
                process.terminate()
                try:
                    process.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
        self.addCleanup(stop)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if self.status.exists():
                return process
            if process.poll() is not None:
                out, err = process.communicate()
                self.fail(out + err)
            time.sleep(0.02)
        self.fail('Preview status was not recorded')

    def test_auto_binds_actual_port_and_cached_stopped_record(self):
        process = self.launch()
        text = self.status.read_text()
        url = text.splitlines()[0].split(': ', 1)[1]
        self.assertRegex(url, r'^http://127\.0\.0\.1:[1-9][0-9]*/$')
        self.assertNotIn(':0/', url)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=3) as response:
            self.assertEqual(response.read().decode(), 'temporary preview test')
        self.assertEqual(stat.S_IMODE(self.status.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.status.parent.stat().st_mode), 0o700)
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=5)
        self.assertEqual(process.returncode, 130, out + err)
        self.assertIn(url, out)
        self.assertIn('stopped (cached; not current health)', self.status.read_text())

    def test_explicit_occupied_port_is_not_silently_replaced(self):
        with socket.socket() as occupied:
            occupied.bind(('127.0.0.1', 0))
            occupied.listen(1)
            port = occupied.getsockname()[1]
            result = subprocess.run([sys.executable, str(PREVIEW), '--port', str(port),
                                     '--directory', str(self.directory), '--status-file', str(self.status)],
                                    capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('ERROR:', result.stderr)
        self.assertFalse(self.status.exists())

    def test_zero_is_auto_and_invalid_ports_rejected(self):
        self.assertEqual(preview.port_value('auto'), 0)
        self.assertEqual(preview.port_value('0'), 0)
        self.assertEqual(preview.port_value('9001'), 9001)
        for value in ('65536', '-1', 'bad', '１２３'):
            with self.assertRaises(Exception):
                preview.port_value(value)

    @unittest.skipUnless(hasattr(os, 'symlink'), 'Symlink support required')
    def test_status_symlink_is_refused_without_writing_target(self):
        outside = self.root / 'outside'
        outside.mkdir()
        os.symlink(outside, self.status.parent)
        with self.assertRaisesRegex(ValueError, 'Symbolic links refused'):
            preview.record(self.status, 'http://127.0.0.1:9001/', 'serving')
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
