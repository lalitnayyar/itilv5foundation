"""Manager subprocess contract tests: no daemon, network or other agents' tests needed.

Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
Executable mocks record subprocess arguments while real Bash runs the manager.
Python file operations remain real, inside a disposable application fixture.
"""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest


MANAGER = Path(__file__).resolve().parents[1] / 'scripts' / 'manage.sh'
BASH = shutil.which('bash')


@unittest.skipUnless(BASH, 'Bash is required to test the shell manager')
class ManageTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='itil-manage-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / 'app with spaces'
        self.root.mkdir()
        self.bin = Path(self.temporary.name) / 'mock-bin'
        self.bin.mkdir()
        for folder in ('scripts', 'data/chapters', 'src', 'dist', 'artifacts'):
            (self.root / folder).mkdir(parents=True)
        shutil.copyfile(MANAGER, self.root / 'scripts/manage.sh')
        shutil.copyfile(MANAGER.with_name('preview.py'), self.root / 'scripts/preview.py')
        (self.root / 'VERSION').write_text('2.0.0\n')
        (self.root / 'compose.yaml').write_text('services:\n  atlas:\n    image: atlas\n')
        (self.root / 'Dockerfile').write_text('FROM scratch\n')
        (self.root / '.env.example').write_text('PORT=8080\nBIND_ADDRESS=127.0.0.1\n')
        (self.root / 'src/atlas.html').write_text('<html>__ATLAS_DATA__</html>\n')
        (self.root / 'data/chapters/ch01.json').write_text(
            json.dumps({'id': 'ch01', 'number': 1, 'sections': []}) + '\n')
        (self.root / 'dist/index.html').write_text('<html>original</html>\n')
        (self.root / 'artifacts/atlas.mm').write_text('<map/>\n')
        (self.root / 'scripts/build.py').write_text('# mocked by python3 executable\n')
        self.calls = Path(self.temporary.name) / 'calls.jsonl'
        self.env = dict(os.environ, PATH=str(self.bin), MANAGE_CALLS=str(self.calls))
        self.env.pop('EDITOR', None)
        # Only explicitly mocked tools exist in PATH; Docker really is absent initially.
        os.symlink(BASH, self.bin / 'bash')
        os.symlink(shutil.which('dirname'), self.bin / 'dirname')
        os.symlink(shutil.which('cat'), self.bin / 'cat')
        self.executable('python3', r'''
import json, os, pathlib, sys
with open(os.environ['MANAGE_CALLS'], 'a') as stream:
    stream.write(json.dumps(['python3'] + sys.argv[1:]) + '\n')
if len(sys.argv) > 1 and sys.argv[1].endswith('/scripts/build.py'):
    output = pathlib.Path(sys.argv[1]).parents[1] / 'dist'
    output.mkdir(exist_ok=True)
    (output / 'index.html').write_text('<html>built</html>\n')
    print('Mock source build succeeded')
    sys.exit(int(os.environ.get('MOCK_BUILD_EXIT', '0')))
if len(sys.argv) > 1 and sys.argv[1].endswith('/scripts/preview.py'):
    args = sys.argv[2:]
    port = args[args.index('--port') + 1]
    port = '43123' if port in ('0', 'auto') else port
    host = args[args.index('--bind') + 1]
    if ':' in host:
        host = '[' + host + ']'
    url = 'http://' + host + ':' + port + '/'
    target = pathlib.Path(args[args.index('--status-file') + 1])
    target.parent.mkdir(mode=0o700, exist_ok=True)
    target.write_text('Development URL: ' + url + '\nRecorded state: stopped (cached; not current health)\n')
    print('Temporary development URL: ' + url)
    print('Mock development server interrupted')
    sys.exit(130)
if sys.argv[1:2] == ['-'] and sys.argv[3:4] == ['health-http'] and 'MOCK_HTTP_EXIT' in os.environ:
    print('Mock HTTP health checked')
    sys.exit(int(os.environ['MOCK_HTTP_EXIT']))
os.execv(REAL_PYTHON, [REAL_PYTHON] + sys.argv[1:])
'''.replace('REAL_PYTHON', repr(sys.executable)))
        self.executable('git', r'''
import json, os, sys
args = sys.argv[1:]
with open(os.environ['MANAGE_CALLS'], 'a') as stream:
    stream.write(json.dumps(['git'] + args) + '\n')
commit = 'a' * 40
if args == ['--version']:
    print('git version mock')
elif args[:1] == ['status']:
    print(os.environ.get('MOCK_GIT_DIRTY', ''), end='')
elif args[:2] == ['rev-parse', '--short']:
    print(commit[:7])
elif args[:1] == ['rev-parse']:
    print(commit)
elif args[:1] == ['rev-list']:
    print('0\t1')
elif args[:1] == ['show']:
    print('2.1.0')
elif args[:1] == ['ls-files']:
    sys.exit(1)
''')
        self.executable('deploy-mock', r'''
import json, os, sys
with open(os.environ['MANAGE_CALLS'], 'a') as stream:
    stream.write(json.dumps(['deploy'] + sys.argv[1:]) + '\n')
if sys.argv[1:2] == ['clean-redeploy'] and '--yes' not in sys.argv:
    print('Mock deploy: application-specific confirmation required', file=sys.stderr)
    sys.exit(1)
if sys.argv[1:2] == ['site-status']:
    print('Saved site URL: http://127.0.0.1:45678/ (cached; not current health)')
print('Mock deployment completed')
if sys.argv[1:2] != ['site-status']:
    sys.exit(int(os.environ.get('MOCK_DEPLOY_EXIT', '0')))
''')
        (self.root / 'scripts/deploy.sh').write_text(
            '#!/usr/bin/env bash\n"' + str(self.bin / 'deploy-mock') + '" "$@"\n')

    def executable(self, name, body):
        target = self.bin / name
        target.write_text('#!' + sys.executable + '\n' + body.lstrip())
        target.chmod(0o755)
        return target

    def docker_mock(self, inaccessible=False):
        self.executable('docker', r'''
import json, os, sys
args = sys.argv[1:]
with open(os.environ['MANAGE_CALLS'], 'a') as stream:
    stream.write(json.dumps(['docker'] + args) + '\n')
if args == ['info'] and os.environ.get('MOCK_DOCKER_DENIED') == '1':
    print('permission denied', file=sys.stderr)
    sys.exit(1)
if args[:1] == ['inspect']:
    if any('.State.Running' in arg for arg in args):
        print(os.environ.get('MOCK_HEALTH', 'true healthy'))
    else:
        print('version=1.9.0 revision=abcdef state=running')
elif 'ps' in args and '--quiet' in args:
    print('atlas-container')
''')
        if inaccessible:
            self.env['MOCK_DOCKER_DENIED'] = '1'

    def run_manager(self, *args, input='', cwd=None):
        return subprocess.run([BASH, str(self.root / 'scripts/manage.sh'), *args],
                              input=input, text=True, capture_output=True,
                              env=self.env, cwd=cwd or self.temporary.name, timeout=20)

    def records(self, tool=None):
        lines = self.calls.read_text().splitlines() if self.calls.exists() else []
        records = [json.loads(line) for line in lines]
        if tool == 'deploy':
            return [row for row in records if row[0] == tool and row[1:2] != ['site-status']]
        return records if tool is None else [row for row in records if row[0] == tool]

    def successful(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def make_backup(self):
        result = self.run_manager('backup')
        self.successful(result)
        return next((self.root / 'backups').iterdir())

    def test_bash_syntax(self):
        result = subprocess.run([BASH, '-n', str(MANAGER)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_menu_quit_and_source_version_without_docker(self):
        result = self.run_manager(input='0\n')
        self.successful(result)
        self.assertIn('source VERSION: 2.0.0', result.stdout)
        self.assertIn('Docker unavailable', result.stdout)
        self.assertIn('Goodbye', result.stdout)
        self.assertFalse(self.records('docker'))

    def test_invalid_menu_input_is_not_executed_and_menu_redisplays(self):
        result = self.run_manager(input='$(touch SHOULD_NOT_EXIST)\n999\n0\n')
        self.successful(result)
        self.assertEqual(result.stdout.count('Invalid selection'), 2)
        self.assertEqual(result.stdout.count('Choose an action:'), 3)
        self.assertFalse((self.root / 'SHOULD_NOT_EXIST').exists())
        self.assertFalse(self.records('deploy'))

    def test_menu_action_redisplays_after_success_or_failure(self):
        result = self.run_manager(input='2\n\n7\n\n0\n')
        self.successful(result)
        self.assertIn('Mock source build succeeded', result.stdout)
        self.assertEqual(result.stdout.count('Choose an action:'), 3)
        self.env['MOCK_BUILD_EXIT'] = '7'
        result = self.run_manager(input='2\n\n0\n')
        self.successful(result)
        self.assertIn('Action ended with exit 7', result.stderr)

    def test_info_help_and_no_menu_do_not_require_docker_or_python(self):
        (self.bin / 'python3').unlink()
        for args in (('info',), ('--no-menu',), ('--help',), ('help',)):
            with self.subTest(args=args):
                self.successful(self.run_manager(*args))
        self.assertFalse(self.records('docker'))
        self.assertFalse(self.records('deploy'))

    def test_info_shows_deployed_version_when_docker_available(self):
        self.docker_mock()
        result = self.run_manager('info')
        self.successful(result)
        self.assertIn('version=1.9.0', result.stdout)
        docker_calls = self.records('docker')
        self.assertTrue(any('atlas' in call and '--project-name' in call for call in docker_calls))

    def test_build_and_validate_without_docker(self):
        self.successful(self.run_manager('build'))
        self.successful(self.run_manager('validate'))
        self.assertTrue(any(call[1] == str(self.root / 'scripts/build.py')
                            for call in self.records('python3')))
        self.assertFalse(self.records('docker'))

    def test_invalid_json_validation_fails(self):
        (self.root / 'data/chapters/ch01.json').write_text('{')
        result = self.run_manager('validate')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('ERROR:', result.stderr)

    def test_deploy_alias_and_update_forward_supported_flags(self):
        self.successful(self.run_manager('deploy', '--pull', '--no-cache'))
        self.successful(self.run_manager('update', '--no-cache'))
        self.assertEqual(self.records('deploy'), [
            ['deploy', 'install', '--pull', '--no-cache'],
            ['deploy', 'update', '--pull', '--no-cache']])

    def test_status_logs_and_stop_delegate_without_unrequested_flags(self):
        for command in ('status', 'logs', 'stop'):
            self.successful(self.run_manager(command))
        self.assertEqual(self.records('deploy'), [
            ['deploy', 'status'], ['deploy', 'logs'], ['deploy', 'stop']])

    def test_start_restart_are_app_service_scoped(self):
        self.docker_mock()
        for command in ('start', 'restart'):
            self.successful(self.run_manager(command))
        actions = [call for call in self.records('docker') if 'start' in call or 'restart' in call]
        self.assertEqual(len(actions), 2)
        for call in actions:
            self.assertEqual(call[-1], 'atlas')
            self.assertIn('itilv5foundation', call)
            self.assertIn(str(self.root / 'compose.yaml'), call)

    def test_permission_failure_has_actionable_message(self):
        self.docker_mock(inaccessible=True)
        result = self.run_manager('start')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Docker daemon inaccessible', result.stderr)
        self.assertIn('WSL integration', result.stderr)
        self.assertFalse(any('start' in call for call in self.records('docker')))

    def test_native_git_bash_docker_paths_are_normalized(self):
        self.executable('cygpath', "print('C:/Mock App')\n")
        (self.root / '.env').write_text('PORT=8080\n')
        self.docker_mock()
        self.successful(self.run_manager('info'))
        compose_call = next(call for call in self.records('docker') if 'ps' in call)
        self.assertIn('C:/Mock App', compose_call)
        self.assertIn('C:/Mock App/compose.yaml', compose_call)
        self.assertIn('C:/Mock App/.env', compose_call)

    def test_python_test_dispatch_and_missing_python_do_not_need_docker(self):
        directory = self.root / 'tests'
        directory.mkdir()
        (directory / 'test_fixture.py').write_text(
            'import unittest\nclass Fixture(unittest.TestCase):\n'
            '    def test_ok(self): self.assertTrue(True)\n')
        result = self.run_manager('test')
        self.successful(result)
        self.assertIn('Ran 1 test', result.stderr)
        self.assertFalse(self.records('docker'))
        (self.bin / 'python3').unlink()
        result = self.run_manager('build')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Missing python3', result.stderr)

    def test_health_requires_healthy_container_and_successful_http(self):
        self.docker_mock()
        self.env['MOCK_HTTP_EXIT'] = '0'
        self.successful(self.run_manager('health'))
        self.env['MOCK_HEALTH'] = 'true unhealthy'
        self.assertNotEqual(self.run_manager('health').returncode, 0)
        self.env['MOCK_HEALTH'] = 'true healthy'
        self.env['MOCK_HTTP_EXIT'] = '1'
        self.assertNotEqual(self.run_manager('health').returncode, 0)

    def test_traefik_health_uses_https_domain_not_direct_host_port(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import MagicMock, patch
        (self.root / '.env').write_text('DEPLOY_MODE=traefik\nSITE_DOMAIN=study.example.com\nPORT=0\nBIND_ADDRESS=127.0.0.1\n')
        program = MANAGER.read_text().split("<<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
        response = MagicMock()
        response.status = 200
        opener = MagicMock()
        opener.open.return_value.__enter__.return_value = response
        with patch.object(sys, 'argv', ['-', str(self.root), 'health-http']), patch('urllib.request.build_opener', return_value=opener), redirect_stdout(StringIO()) as output:
            exec(compile(program, str(MANAGER), 'exec'), {'__name__': '__main__'})
        opener.open.assert_called_once_with('https://study.example.com/healthz', timeout=5)
        self.assertIn('HTTP health: 200 https://study.example.com/healthz', output.getvalue())

    def test_development_default_bind_and_interrupt_exit(self):
        result = self.run_manager('develop')
        self.assertEqual(result.returncode, 130, result.stdout + result.stderr)
        self.assertIn('http://127.0.0.1:43123/', result.stdout)
        server = next(call for call in self.records('python3') if call[1].endswith('/scripts/preview.py'))
        self.assertEqual(server[2:], ['--port', '0', '--bind', '127.0.0.1', '--directory', str(self.root / 'dist'), '--status-file', str(self.root / '.runtime/development-status.txt')])
        self.assertFalse(self.records('docker'))

    def test_development_explicit_bind_and_menu_returns_after_interrupt(self):
        result = self.run_manager('develop', '--port', '9001', '--bind', '::1')
        self.assertEqual(result.returncode, 130)
        self.assertIn('http://[::1]:9001/', result.stdout)
        result = self.run_manager(input='1\nlocal\nauto\n\n0\n')
        self.successful(result)
        self.assertEqual(result.stdout.count('Choose an action:'), 2)
        self.assertIn('Development server stopped', result.stdout)

    def test_invalid_config_values_leave_env_untouched(self):
        path = self.root / '.env'
        original = 'SECRET=never-echo-this\nPORT=8080\nBIND_ADDRESS=127.0.0.1\n'
        path.write_text(original)
        for port, bind in (('-1', '127.0.0.1'), ('65536', '127.0.0.1'),
                           ('abc', '127.0.0.1'), ('8080', 'localhost'),
                           ('8080', '1.2.3.999'), ('8080', '$(touch bad)')):
            with self.subTest(port=port, bind=bind):
                result = self.run_manager('config', port, bind)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(path.read_text(), original)
                self.assertNotIn('never-echo-this', result.stdout + result.stderr)
        self.assertFalse((self.root / '.envbackup').exists())

    def test_config_preserves_unknown_lines_and_private_settings_backup(self):
        original = '# keep me\nTOKEN=never-echo-this\nexport PORT = 8080\nBIND_ADDRESS=127.0.0.1\nEXTRA="x y"\n'
        path = self.root / '.env'
        path.write_text(original)
        result = self.run_manager('config', '9090', '0.0.0.0')
        self.successful(result)
        self.assertEqual(path.read_text(), '# keep me\nTOKEN=never-echo-this\nPORT=9090\nBIND_ADDRESS=0.0.0.0\nEXTRA="x y"\n')
        self.assertEqual((self.root / '.envbackup').read_text(), original)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE((self.root / '.envbackup').stat().st_mode), 0o600)
        self.assertNotIn('never-echo-this', result.stdout + result.stderr)
        self.assertIn('WARNING', result.stdout)
        self.assertFalse(self.records('deploy'))

    def test_ipv6_config_uses_bare_compose_host_ip_address(self):
        result = self.run_manager('config', '8080', '::1')
        self.successful(result)
        self.assertIn('BIND_ADDRESS=::1\n', (self.root / '.env').read_text())
        self.assertNotIn('WARNING', result.stdout)

    def test_backup_is_private_scoped_and_contains_source_artifacts_and_commit(self):
        secret = 'TOKEN=never-echo-this\nPORT=8080\n'
        (self.root / '.env').write_text(secret)
        (self.root / 'unrelated-private.txt').write_text('do not back up')
        target = self.make_backup()
        meta = json.loads((target / 'manifest.json').read_text())
        self.assertRegex(target.name, r'^\d{8}T\d{6}Z-')
        self.assertEqual(meta['application'], 'itilv5foundation')
        self.assertEqual(meta['version'], '2.0.0')
        self.assertEqual(meta['commit'], 'a' * 40)
        self.assertEqual((target / '.env').read_text(), secret)
        for path in (target / 'VERSION', target / 'dist/index.html', target / 'src/atlas.html',
                     target / 'data/chapters/ch01.json', target / 'artifacts/atlas.mm'):
            self.assertTrue(path.is_file(), path)
        self.assertFalse((target / 'unrelated-private.txt').exists())
        self.assertFalse((target / '.git').exists())
        self.assertEqual(stat.S_IMODE((self.root / 'backups').stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((target / '.env').stat().st_mode), 0o600)
        self.assertEqual((self.root / '.env').read_text(), secret)
        result = self.run_manager('backups')
        self.successful(result)
        self.assertIn(target.name, result.stdout)
        self.assertNotIn('never-echo-this', result.stdout + result.stderr)

    def test_backup_includes_and_restores_progress_storage_module(self):
        module = self.root / 'src/progress-storage.js'
        original = 'export const storageVersion = 1;\n'
        module.write_text(original)
        (self.root / 'src/unrelated.js').write_text('do not back up\n')
        target = self.make_backup()
        meta = json.loads((target / 'manifest.json').read_text())
        self.assertIn('src/progress-storage.js', meta['entries'])
        saved = target / 'src/progress-storage.js'
        self.assertTrue(saved.is_file())
        self.assertEqual(saved.read_text(), original)
        self.assertEqual(stat.S_IMODE(saved.stat().st_mode), 0o600)
        self.assertFalse((target / 'src/unrelated.js').exists())
        diagnostics = self.run_manager('diagnostics')
        self.successful(diagnostics)
        self.assertIn('present: src/progress-storage.js', diagnostics.stdout)
        module.write_text('changed\n')
        result = self.run_manager('restore', target.name, '--yes')
        self.successful(result)
        self.assertIn('src/progress-storage.js', result.stdout)
        self.assertEqual(module.read_text(), original)
        self.assertFalse(self.records('deploy'))
        saved.unlink()
        saved.mkdir()
        result = self.run_manager('restore', target.name, '--yes')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Invalid backup entry type', result.stderr)

    def test_backup_includes_and_restores_mock_sources_and_question_paper(self):
        sources = {'src/mock-test.js': 'const mock = 1;\n',
                   'src/mock-test.css': '.mock{display:block}\n',
                   'data/mock-exam.json': '{"questions":[]}\n'}
        for name, value in sources.items():
            (self.root / name).write_text(value)
        target = self.make_backup()
        meta = json.loads((target / 'manifest.json').read_text())
        for name, value in sources.items():
            self.assertIn(name, meta['entries'])
            self.assertEqual((target / name).read_text(), value)
            self.assertEqual(stat.S_IMODE((target / name).stat().st_mode), 0o600)
            (self.root / name).write_text('changed\n')
        result = self.run_manager('restore', target.name, '--yes')
        self.successful(result)
        for name, value in sources.items():
            self.assertEqual((self.root / name).read_text(), value)
        diagnostics = self.run_manager('diagnostics')
        self.successful(diagnostics)
        for name in sources:
            self.assertIn('present: ' + name, diagnostics.stdout)
        self.assertFalse(self.records('deploy'))
        bad = target / 'data/mock-exam.json'
        bad.unlink()
        bad.mkdir()
        result = self.run_manager('restore', target.name, '--yes')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Invalid backup entry type', result.stderr)

    def test_legacy_snapshot_without_mock_sources_preserves_current_mock_files(self):
        target = self.make_backup()
        sources = ('src/mock-test.js', 'src/mock-test.css', 'data/mock-exam.json')
        for name in sources:
            (self.root / name).write_text('new source absent from old snapshot\n')
        result = self.run_manager('restore', target.name, '--yes')
        self.successful(result)
        for name in sources:
            self.assertEqual((self.root / name).read_text(), 'new source absent from old snapshot\n')
        self.assertFalse(self.records('deploy'))

    def test_validate_requires_complete_mock_sources_for_new_template(self):
        (self.root / 'src/atlas.html').write_text('__ATLAS_DATA__ __ATLAS_MOCK__ __ATLAS_MOCK_CSS__\n')
        result = self.run_manager('validate')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Missing mock-test source', result.stderr)
        (self.root / 'src/mock-test.js').write_text('const mock = 1;\n')
        (self.root / 'src/mock-test.css').write_text('.mock{}\n')
        paper = {'questions': [{}] * 40, 'passPercent': 80, 'durationMinutes': 60}
        (self.root / 'data/mock-exam.json').write_text(json.dumps(paper))
        self.successful(self.run_manager('validate'))
        paper['passPercent'] = 65
        (self.root / 'data/mock-exam.json').write_text(json.dumps(paper))
        result = self.run_manager('validate')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('80% benchmark', result.stderr)

    def test_legacy_snapshot_without_progress_storage_module_still_restores(self):
        target = self.make_backup()
        meta = json.loads((target / 'manifest.json').read_text())
        self.assertNotIn('src/progress-storage.js', meta['entries'])
        self.assertFalse((target / 'src/progress-storage.js').exists())
        module = self.root / 'src/progress-storage.js'
        module.write_text('new module absent from old snapshot\n')
        (self.root / 'dist/index.html').write_text('changed\n')
        result = self.run_manager('restore', target.name, '--yes')
        self.successful(result)
        self.assertEqual((self.root / 'dist/index.html').read_text(), '<html>original</html>\n')
        self.assertEqual(module.read_text(), 'new module absent from old snapshot\n')
        self.assertEqual(len(list((self.root / 'backups').iterdir())), 2)
        self.assertFalse(self.records('deploy'))

    def test_backup_refuses_symlinked_scope_and_backup_directory(self):
        outside = Path(self.temporary.name) / 'outside'
        outside.mkdir()
        shutil.rmtree(self.root / 'artifacts')
        os.symlink(outside, self.root / 'artifacts')
        result = self.run_manager('backup')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Symbolic links refused', result.stderr)
        (self.root / 'artifacts').unlink()
        os.symlink(outside, self.root / 'backups')
        result = self.run_manager('backup')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(outside.iterdir()), [])

    def test_restore_requires_exact_target_and_fresh_confirmation(self):
        target = self.make_backup()
        (self.root / 'dist/index.html').write_text('changed')
        result = self.run_manager('restore', target.name)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Unattended action refused', result.stderr)
        self.assertIn('overwrite only these app paths', result.stdout)
        self.assertEqual((self.root / 'dist/index.html').read_text(), 'changed')
        result = self.run_manager('restore', '--yes')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(list((self.root / 'backups').iterdir())), 1)
        result = self.run_manager('restore', target.name, '--yes')
        self.successful(result)
        self.assertEqual((self.root / 'dist/index.html').read_text(), '<html>original</html>\n')
        self.assertEqual(len(list((self.root / 'backups').iterdir())), 2)
        self.assertFalse(self.records('deploy'))

    def test_restore_refuses_traversal_and_unrelated_manifest_entries(self):
        self.assertNotEqual(self.run_manager('restore', '../outside', '--yes').returncode, 0)
        target = self.make_backup()
        manifest = target / 'manifest.json'
        meta = json.loads(manifest.read_text())
        meta['entries'].append('../outside')
        manifest.write_text(json.dumps(meta))
        result = self.run_manager('restore', target.name, '--yes')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('outside the allowed application scope', result.stderr)

    def test_clean_redeploy_yes_is_forwarded_for_exact_command_only(self):
        self.successful(self.run_manager('clean-redeploy', '--yes', '--no-cache'))
        self.assertEqual(self.records('deploy')[-1], ['deploy', 'clean-redeploy', '--no-cache', '--yes'])
        for args in (('--yes',), ('install', '--yes'), ('info', '--pull'),
                     ('build', '--port', '8000'), ('start', '--no-cache')):
            with self.subTest(args=args):
                self.assertNotEqual(self.run_manager(*args).returncode, 0)
        self.assertEqual(len(self.records('deploy')), 1)

    def test_rollback_guidance_no_changes_and_committed_checkout_without_force(self):
        self.successful(self.run_manager('rollback'))
        self.assertFalse(any('switch' in row for row in self.records('git')))
        result = self.run_manager('rollback', 'v1.9.0')
        self.assertNotEqual(result.returncode, 0)
        self.successful(self.run_manager('rollback', 'v1.9.0', '--yes'))
        self.assertIn(['git', 'switch', '--detach', 'a' * 40], self.records('git'))
        self.env['MOCK_GIT_DIRTY'] = ' M src/atlas.html\n'
        result = self.run_manager('rollback', 'v1.8.0', '--yes')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Working tree is dirty', result.stderr)
        self.assertEqual(sum('switch' in row for row in self.records('git')), 1)

    def test_editor_input_is_split_without_shell_evaluation(self):
        self.executable('editor-mock', r'''
import json, os, sys
with open(os.environ['MANAGE_CALLS'], 'a') as stream:
    stream.write(json.dumps(['editor'] + sys.argv[1:]) + '\n')
''')
        self.env['EDITOR'] = 'editor-mock --wait $(touch SHOULD_NOT_EXIST)'
        self.successful(self.run_manager('edit', '01'))
        self.assertFalse((self.root / 'SHOULD_NOT_EXIST').exists())
        self.assertEqual(self.records('editor')[-1][-1], str(self.root / 'data/chapters/ch01.json'))
        self.assertIn('$(touch', self.records('editor')[-1])
        self.assertNotEqual(self.run_manager('edit', '../../etc/passwd').returncode, 0)

    def test_port_and_bind_forward_for_all_deployment_commands(self):
        for command in ('install', 'deploy', 'update', 'clean-redeploy'):
            for port in ('auto', '0', '9134'):
                args = [command, '--port', port, '--bind', '0.0.0.0']
                if command == 'clean-redeploy':
                    args.append('--yes')
                self.successful(self.run_manager(*args))
                call = self.records('deploy')[-1]
                self.assertEqual(call[-4:], ['--port', port, '--bind', '0.0.0.0'])
                self.assertEqual(call[1], 'install' if command == 'deploy' else command)
                if command == 'update':
                    self.assertEqual(call.count('--pull'), 1)

    def test_numeric_auto_config_preserves_deployment_metadata(self):
        path = self.root / '.env'
        for port, stored in (('auto', '0'), ('0', '0'), ('12345', '12345')):
            path.write_text('DEPLOY_MODE=traefik\nDOMAIN=example.test\nPORT=8080\nBIND_ADDRESS=127.0.0.1\n')
            self.successful(self.run_manager('config', port, '127.0.0.1'))
            self.assertIn('PORT=' + stored + '\n', path.read_text())
            self.assertIn('DEPLOY_MODE=traefik\nDOMAIN=example.test\n', path.read_text())

    def test_logs_export_cli_and_menu_single_file(self):
        self.successful(self.run_manager('logs-export'))
        self.successful(self.run_manager('logs-export', '--output', '.logs/all logs.log'))
        self.successful(self.run_manager(input='23\n\n\n0\n'))
        self.assertEqual(self.records('deploy'), [
            ['deploy', 'logs-export'], ['deploy', 'logs-export', '--output', '.logs/all logs.log'],
            ['deploy', 'logs-export']])

    def test_info_uses_optional_site_status_and_cached_development_record(self):
        self.run_manager('develop', '--port', 'auto')
        (self.bin / 'python3').unlink()
        result = self.run_manager('info')
        self.successful(result)
        self.assertIn('http://127.0.0.1:45678/', result.stdout)
        self.assertIn('http://127.0.0.1:43123/', result.stdout)
        self.assertIn('cached; not current health', result.stdout)
        self.assertIn(['deploy', 'site-status'], self.records())
        self.assertFalse(self.records('docker'))

    def test_guided_install_local_public_forward_and_preserve_metadata(self):
        for access, bind in (('local', '127.0.0.1'), ('public', '0.0.0.0')):
            (self.root / '.env').write_text('DEPLOY_MODE=traefik\nDOMAIN=keep.test\nPORT=8080\n')
            result = self.run_manager(input='5\n' + access + '\nauto\ny\nn\n\n0\n')
            self.successful(result)
            self.assertEqual(self.records('deploy')[-1], ['deploy', 'install', '--no-cache', '--mode', 'direct', '--port', 'auto', '--bind', bind])
            self.assertEqual((self.root / '.env').read_text(), 'DEPLOY_MODE=traefik\nDOMAIN=keep.test\nPORT=8080\n')
            if access == 'public':
                self.assertIn('NO AUTHENTICATION', result.stdout)

    def test_failed_guided_install_does_not_write_direct_mode_before_pull(self):
        original = 'DEPLOY_MODE=traefik\nPORT=9090\nBIND_ADDRESS=127.0.0.1\nTOKEN=keep-private\n'
        (self.root / '.env').write_text(original)
        self.env['MOCK_DEPLOY_EXIT'] = '1'
        result = self.run_manager(input='5\n2\nauto\ny\ny\n\n0\n')
        self.successful(result)  # The menu returns normally after reporting action failure.
        self.assertIn('Action ended with exit 1', result.stderr)
        self.assertEqual((self.root / '.env').read_text(), original)
        self.assertFalse((self.root / '.envbackup').exists())
        self.assertEqual(self.records('deploy')[-1], ['deploy', 'install', '--pull', '--no-cache', '--mode', 'direct', '--port', 'auto', '--bind', '0.0.0.0'])

    def test_guided_invalid_choice_reprompts_and_cancel_makes_no_changes(self):
        result = self.run_manager(input='5\ninvalid\npublic\ninvalid\nauto\nn\nn\nc\n0\n')
        self.successful(result)
        self.assertIn('Choose local, public, Traefik, keep', result.stdout)
        self.assertIn('Choose auto, keep', result.stdout)
        self.assertFalse(self.records('deploy'))
        self.assertFalse((self.root / '.env').exists())

    def test_guided_update_keep_and_manual_development(self):
        (self.root / '.env').write_text('DEPLOY_MODE=direct\nPORT=9100\nBIND_ADDRESS=127.0.0.1\nTOKEN=keep\n')
        self.successful(self.run_manager(input='6\n4\nkeep\nn\n\n0\n'))
        self.assertEqual(self.records('deploy')[-1], ['deploy', 'update', '--pull', '--port', '9100', '--bind', '127.0.0.1'])
        result = self.run_manager(input='1\npublic\nmanual\n9123\n\n0\n')
        self.successful(result)
        self.assertIn('NO AUTHENTICATION', result.stdout)
        call = next(row for row in self.records('python3') if row[1].endswith('/scripts/preview.py'))
        self.assertEqual(call[2:6], ['--port', '9123', '--bind', '0.0.0.0'])
        self.assertIn('TOKEN=keep', (self.root / '.env').read_text())

    def test_guided_blank_port_keeps_saved_port_for_all_deploy_actions(self):
        original = 'DEPLOY_MODE=direct\nPORT=32773\nBIND_ADDRESS=::1\nTOKEN=keep\n'
        (self.root / '.env').write_text(original)
        for choice, command, questions in (('5', 'install', 'n\nn\n'),
                                            ('6', 'update', 'n\n'),
                                            ('18', 'clean-redeploy', 'n\n')):
            with self.subTest(command=command):
                result = self.run_manager(input=choice + '\n4\n\n' + questions + '\n0\n')
                self.successful(result)
                expected = ['deploy', command]
                if command == 'update':
                    expected.append('--pull')
                expected += ['--port', '32773', '--bind', '::1']
                self.assertEqual(self.records('deploy')[-1], expected)
                self.assertIn('Enter keeps existing', result.stdout)
                self.assertNotIn('--yes', self.records('deploy')[-1])
                self.assertEqual((self.root / '.env').read_text(), original)

    def test_guided_blank_or_keep_unsaved_port_delegates_live_recovery(self):
        path = self.root / '.env'
        for saved in ('0', 'auto', None, 'no-file'):
            for reply in ('', 'keep'):
                with self.subTest(saved=saved, reply=reply):
                    if saved == 'no-file':
                        path.unlink(missing_ok=True)
                        original = None
                    else:
                        original = 'BIND_ADDRESS=127.0.0.1\n'
                        if saved is not None:
                            original += 'PORT=' + saved + '\n'
                        path.write_text(original)
                    result = self.run_manager(input='5\n4\n' + reply + '\nn\nn\n\n0\n')
                    self.successful(result)
                    self.assertEqual(self.records('deploy')[-1], ['deploy', 'install', '--bind', '127.0.0.1'])
                    self.assertIn('port=keep', result.stdout)
                    if original is None:
                        self.assertFalse(path.exists())
                    else:
                        self.assertEqual(path.read_text(), original)

    def test_guided_explicit_port_choices_override_saved_port(self):
        (self.root / '.env').write_text('PORT=32773\nBIND_ADDRESS=127.0.0.1\n')
        for response, expected in (('auto', 'auto'), ('0', '0'), ('9123', '9123'),
                                   ('manual\n9124', '9124')):
            with self.subTest(response=response):
                self.successful(self.run_manager(input='5\n4\n' + response + '\nn\nn\n\n0\n'))
                self.assertEqual(self.records('deploy')[-1], ['deploy', 'install', '--port', expected, '--bind', '127.0.0.1'])

    def test_guided_development_blank_port_still_uses_auto(self):
        (self.root / '.env').write_text('PORT=32773\nBIND_ADDRESS=::1\n')
        self.successful(self.run_manager(input='1\nlocal\n\n\n0\n'))
        server = next(row for row in self.records('python3') if row[1].endswith('/scripts/preview.py'))
        self.assertEqual(server[2:6], ['--port', 'auto', '--bind', '127.0.0.1'])
        self.assertFalse(self.records('deploy'))

    @unittest.skipUnless(os.name == 'posix', 'PTY tests run on POSIX hosts')
    def test_guided_local_and_public_choices_through_terminal(self):
        import pty
        import select
        for access, bind in (('1', '127.0.0.1'), ('2', '0.0.0.0')):
            master, slave = pty.openpty()
            process = subprocess.Popen([BASH, str(self.root / 'scripts/manage.sh')],
                                       stdin=slave, stdout=slave, stderr=slave, env=self.env)
            os.close(slave)
            output = bytearray()
            try:
                os.write(master, ('5\n' + access + '\nauto\nn\nn\n\n0\n').encode())
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    if select.select([master], [], [], 0.1)[0]:
                        try:
                            data = os.read(master, 65536)
                        except OSError:
                            break
                        if not data:
                            break
                        output.extend(data)
                    if process.poll() is not None:
                        break
                process.wait(timeout=2)
                self.assertEqual(process.returncode, 0, output.decode(errors='replace'))
                self.assertEqual(self.records('deploy')[-1], ['deploy', 'install', '--mode', 'direct', '--port', 'auto', '--bind', bind])
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                os.close(master)

    def test_menu_log_export_custom_path_and_cancel(self):
        self.successful(self.run_manager(input='23\n.logs/my all.log\n\n0\n'))
        self.assertEqual(self.records('deploy')[-1], ['deploy', 'logs-export', '--output', '.logs/my all.log'])
        self.successful(self.run_manager(input='23\nc\n0\n'))
        self.assertEqual(len(self.records('deploy')), 1)

    def test_traefik_menu_and_guided_no_host_mapping_flags(self):
        self.executable('traefik-mock', r'''
import json, os, sys
with open(os.environ['MANAGE_CALLS'], 'a') as stream:
    stream.write(json.dumps(['traefik'] + sys.argv[1:]) + '\n')
print('Mock existing Traefik setup/status')
''')
        (self.root / 'scripts/traefik.sh').write_text('#!/usr/bin/env bash\n"' + str(self.bin / 'traefik-mock') + '" "$@"\n')
        self.successful(self.run_manager(input='24\n2\n0\n'))
        self.assertEqual(self.records('traefik'), [['traefik', 'status']])
        self.successful(self.run_manager(input='5\n3\nn\nn\n\n0\n'))
        self.assertEqual(self.records('deploy')[-1], ['deploy', 'install'])
        self.assertEqual(self.records('traefik')[-1], ['traefik', 'configure'])
        self.successful(self.run_manager('traefik-status'))

    def test_invalid_flag_combinations_do_not_dispatch(self):
        for args in (('logs-export', '--port', 'auto'), ('develop', '--output', 'x'),
                     ('status', '--bind', '127.0.0.1'), ('install', '--port', '65536'),
                     ('update', '--port', 'bad'), ('logs-export', '--output'),
                     ('logs-export', '--output', '--yes'), ('--output', 'x'),
                     ('traefik', '--port', 'auto')):
            with self.subTest(args=args):
                self.assertNotEqual(self.run_manager(*args).returncode, 0)
        self.assertFalse(self.records('deploy'))

    def test_no_force_reset_global_prune_or_shell_evaluation(self):
        source = MANAGER.read_text()
        for forbidden in (r'\bdocker\s+system\s+prune\b', r'\bgit\s+reset\b',
                          r'\bgit\s+clean\b', r'\beval\s', r'curl[^\n]*\|\s*(?:ba)?sh',
                          r'\brm\s+-rf\b', r'\bgit\s+config\s+--global\b'):
            self.assertNotRegex(source, forbidden)
        for call in self.records():
            self.assertNotIn('--force', call)


if __name__ == '__main__':
    unittest.main()
