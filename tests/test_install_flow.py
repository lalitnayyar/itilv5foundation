"""Real Git / mocked Docker regressions for the reported guided-install failure.
Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
Personal learning/revision resource, not an official PeopleCert publication.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import test_deploy

ROOT = Path(__file__).resolve().parents[1]


class InstallFlowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='itil-real-git-install-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.repo = self.base / 'app with spaces'
        self.repo.mkdir()
        (self.repo / 'scripts').mkdir()
        for name in ('manage.sh', 'deploy.sh', 'preview.py'):
            shutil.copy2(ROOT / 'scripts' / name, self.repo / 'scripts' / name)
        for name in ('compose.yaml', 'compose.traefik.yaml', 'compose.traefik-http.yaml',
                     'compose.traefik-cert.yaml', 'Dockerfile', '.env.example'):
            shutil.copy2(ROOT / name, self.repo / name)
        (self.repo / 'VERSION').write_text('2.0.2\n')
        (self.repo / 'scripts/build.py').write_text('# tracked source fixture\n')
        (self.repo / 'scripts/build.py').chmod(0o644)
        (self.repo / '.gitignore').write_text((ROOT / '.gitignore').read_text() + '\nbin/\ncalls.jsonl\n.started\n.pulled\n')
        self.git('init', '--initial-branch=main')
        self.git('config', 'user.name', 'Test operator')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'core.filemode', 'true')
        self.git('add', '.')
        self.git('commit', '-m', 'Fixture release')
        self.remote = self.base / 'remote.git'
        subprocess.run(['git', 'init', '--bare', str(self.remote)], check=True, capture_output=True)
        self.git('remote', 'add', 'origin', str(self.remote))
        self.git('push', '-u', 'origin', 'main')
        bin_dir = self.repo / 'bin'
        bin_dir.mkdir()
        docker = bin_dir / 'docker'
        docker.write_text(test_deploy.FAKE_COMMAND)
        docker.chmod(0o755)
        self.env = {key: value for key, value in os.environ.items() if not key.startswith('MOCK_')}
        self.env.update(PATH=str(bin_dir) + os.pathsep + os.environ['PATH'], MOCK_ROOT=str(self.repo))

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.repo, check=True, capture_output=True, text=True).stdout.rstrip('\n')

    def manager(self, answers):
        return subprocess.run(['bash', str(self.repo / 'scripts/manage.sh')], cwd=self.repo,
                              env=self.env, input=answers, capture_output=True, text=True, timeout=30)

    def calls(self):
        path = self.repo / 'calls.jsonl'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def test_reported_public_auto_no_cache_pull_path_with_only_filemode_change(self):
        tracked = self.repo / 'scripts/build.py'
        original = tracked.read_bytes()
        tracked.chmod(0o755)
        self.assertIn('mode change 100644 => 100755 scripts/build.py', self.git('diff', '--summary'))
        result = self.manager('5\n2\nauto\ny\ny\n\n0\n')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Already at the latest GitHub main commit; no pull is needed', result.stdout)
        self.assertIn('Deployment healthy', result.stdout)
        self.assertNotIn('Refusing pull', result.stdout + result.stderr)
        self.assertEqual(tracked.read_bytes(), original)
        self.assertTrue(tracked.stat().st_mode & 0o111)
        self.assertIn(' M scripts/build.py', self.git('status', '--porcelain'))
        self.assertIn('BIND_ADDRESS=0.0.0.0\n', (self.repo / '.env').read_text())
        build = next(c for c in self.calls() if c['tool'] == 'docker' and 'build' in c['args'])
        self.assertIn('--no-cache', build['args'])

    def test_already_current_staged_and_untracked_content_is_not_discarded(self):
        source = self.repo / 'scripts/build.py'
        source.write_text('# local staged source edit\n')
        self.git('add', 'scripts/build.py')
        notes = self.repo / 'personal notes.txt'
        notes.write_text('Keep my notes.\n')
        result = self.manager('5\n1\nauto\nn\ny\n\n0\n')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Deployment healthy', result.stdout)
        self.assertEqual(source.read_text(), '# local staged source edit\n')
        self.assertEqual(notes.read_text(), 'Keep my notes.\n')
        self.assertIn('M  scripts/build.py', self.git('status', '--porcelain'))
        self.assertIn('?? "personal notes.txt"', self.git('status', '--porcelain'))
        self.assertEqual(self.git('stash', 'list'), '')

    def test_actual_remote_update_with_dirty_checkout_leaves_mode_and_source_untouched(self):
        old_head = self.git('rev-parse', 'HEAD')
        other = self.base / 'publisher'
        subprocess.run(['git', 'clone', '--branch', 'main', str(self.remote), str(other)], check=True, capture_output=True)
        for args in (['config', 'user.name', 'Publisher'], ['config', 'user.email', 'publisher@example.invalid']):
            subprocess.run(['git', *args], cwd=other, check=True, capture_output=True)
        (other / 'VERSION').write_text('2.0.3\n')
        subprocess.run(['git', 'commit', '-am', 'Next release'], cwd=other, check=True, capture_output=True)
        subprocess.run(['git', 'push', 'origin', 'main'], cwd=other, check=True, capture_output=True)
        source = self.repo / 'scripts/build.py'
        source.write_text('# preserve local source\n')
        settings = 'DEPLOY_MODE=traefik\nPORT=9090\nBIND_ADDRESS=127.0.0.1\nTOKEN=private\n'
        (self.repo / '.env').write_text(settings)
        result = self.manager('5\n2\nauto\ny\ny\n\n0\n')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('working tree is dirty', result.stdout + result.stderr)
        self.assertIn('scripts/build.py', result.stdout + result.stderr)
        self.assertEqual(self.git('rev-parse', 'HEAD'), old_head)
        self.assertEqual(source.read_text(), '# preserve local source\n')
        self.assertEqual((self.repo / '.env').read_text(), settings)
        self.assertFalse((self.repo / '.envbackup').exists())
        self.assertFalse(any('build' in c['args'] for c in self.calls() if c['tool'] == 'docker'))


if __name__ == '__main__':
    unittest.main()
