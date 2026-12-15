"""Deployment contract tests using command mocks; no Docker daemon required.
Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FAKE_COMMAND = r'''#!/usr/bin/env python3
import json, os, pathlib, sys
args = sys.argv[1:]
name = pathlib.Path(sys.argv[0]).name
root = pathlib.Path(os.environ['MOCK_ROOT'])
with (root / 'calls.jsonl').open('a') as stream:
    stream.write(json.dumps({'tool': name, 'args': args,
        'version': os.environ.get('APP_VERSION'), 'revision': os.environ.get('VCS_REF'),
        'msys': os.environ.get('MSYS_NO_PATHCONV'), 'port': os.environ.get('PORT'), 'bind': os.environ.get('BIND_ADDRESS')}) + '\n')
updated = (root / '.pulled').exists()
head = '2222222' if updated else '1111111'
if name == 'git':
    if args == ['rev-parse', '--is-inside-work-tree']:
        print('true')
    elif args[:2] == ['rev-parse', '--verify']:
        print(('1111111' if os.environ.get('MOCK_SYNC') else '2222222') if args[2] == 'origin/main' else head)
    elif args[:2] == ['remote', 'get-url']:
        print('https://github.com/lalitnayyar/itilv5foundation.git')
    elif args[:1] == ['fetch']:
        if os.environ.get('MOCK_FETCH_FAIL'):
            print('fatal: remote unavailable', file=sys.stderr); sys.exit(1)
    elif args[:1] == ['rev-list']:
        print(os.environ.get('MOCK_COUNTS', '0\t1'))
    elif args[:2] == ['status', '--porcelain']:
        print(os.environ.get('MOCK_DIRTY', ''), end='')
    elif args[:1] == ['symbolic-ref']:
        print(os.environ.get('MOCK_BRANCH', 'main'))
    elif args[:1] == ['pull']:
        if os.environ.get('MOCK_DIVERGED'):
            print('fatal: Not possible to fast-forward, aborting.', file=sys.stderr)
            sys.exit(128)
        (root / 'VERSION').write_text('2.1.0\n')
        (root / '.pulled').write_text('true')
    else:
        print('unexpected git call: '+repr(args), file=sys.stderr); sys.exit(90)
elif name == 'docker':
    if args == ['info']:
        if os.environ.get('MOCK_DOCKER_FAIL'): sys.exit(1)
        print('mock daemon')
    elif args[:2] == ['network', 'inspect']:
        if os.environ.get('MOCK_NETWORK_FAIL'): sys.exit(1)
        print('existing network')
    elif args[:1] == ['inspect']:
        version = '2.1.0' if (root / '.started').exists() and updated else '2.0.0'
        print('/itilv5foundation-atlas-1 | image=itilv5foundation:'+version+' | version='+version+' | revision='+head+' | state=running | health=healthy')
    elif args[:2] == ['image', 'ls']:
        if '--quiet' in args:
            if os.environ.get('MOCK_IMAGES'): print('sha256:appimage')
        elif os.environ.get('MOCK_IMAGES'):
            print('itilv5foundation:2.0.0|sha256:appimage')
            print('itilv5foundation:1.9.0|sha256:oldimage')
            print('<none>:<none>|sha256:dangling')
            print('unrelated:latest|sha256:unrelated')
    elif args[:2] == ['image', 'inspect']:
        if args[args.index('--format') + 1] == '{{.Id}}':
            print(os.environ.get('MOCK_BUILT_ID', 'sha256:builtimage'))
        else: print('sha256:appimage | tags=itilv5foundation:2.0.0 | version=2.0.0 | revision=1111111')
    elif args[:2] == ['image', 'rm']:
        pass
    elif args[:1] == ['compose']:
        commands = ['version', 'up', 'config', 'ps', 'build', 'down', 'logs', 'stop', 'port']
        command = next((a for a in args[1:] if a in commands), None)
        if command is None:
            print('unexpected compose call: '+repr(args), file=sys.stderr); sys.exit(91)
        i = args.index(command)
        options = args[i+1:]
        if command == 'version':
            if os.environ.get('MOCK_COMPOSE_FAIL'): sys.exit(1)
            print('Docker Compose version v2.24.0')
        elif command == 'up' and '--help' in options:
            if os.environ.get('MOCK_OLD_COMPOSE'): print('Usage: docker compose up')
            else: print('  --wait Wait for services healthy\n  --wait-timeout int Timeout')
        elif command == 'ps':
            if '--quiet' in options:
                if os.environ.get('MOCK_PS_FAIL') and options[-1:] == ['atlas']: sys.exit(1)
                if (root / '.started').exists() or (os.environ.get('MOCK_INSTALLED') != '0' and
                        (os.environ.get('MOCK_INSTALLED') or 'MOCK_MAPPING' in os.environ)):
                    print(os.environ.get('MOCK_CONTAINER_IDS', 'appcontainer'))
            else: print('NAME itilv5foundation-atlas-1 STATUS healthy')
        elif command == 'build':
            if os.environ.get('MOCK_BUILD_FAIL'):
                print('mock build failed', file=sys.stderr); sys.exit(1)
            (root / '.built').write_text('true')
        elif command == 'port':
            if os.environ.get('MOCK_PORT_FAIL'): sys.exit(1)
            if not (root / '.started').exists() and os.environ.get('MOCK_LIVE_PORT_FAIL'): sys.exit(1)
            if not (root / '.started').exists() and 'MOCK_LIVE_MAPPING' in os.environ:
                print(os.environ['MOCK_LIVE_MAPPING']); sys.exit(0)
            port = os.environ.get('PORT')
            if not port:
                for line in (root / '.env').read_text().splitlines() if (root / '.env').exists() else []:
                    if line.startswith('PORT='): port = line.split('=',1)[1]
            print(os.environ.get('MOCK_MAPPING', os.environ.get('BIND_ADDRESS', '127.0.0.1')+':'+(port if port and port != '0' else '49152')))
        elif command == 'up':
            if os.environ.get('MOCK_OCCUPIED'):
                print('port is already allocated', file=sys.stderr); sys.exit(1)
            if os.environ.get('MOCK_HEALTH_FAIL'):
                print('container unhealthy', file=sys.stderr); sys.exit(1)
            (root / '.started').write_text('true')
            (root / '.running').write_text('true')
        elif command == 'logs':
            print('atlas | retained log entry')
        elif command in ['down', 'stop']:
            (root / '.running').unlink(missing_ok=True)
        elif command == 'config': pass
    else:
        print('unexpected docker call: '+repr(args), file=sys.stderr); sys.exit(92)
'''


class DeployTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='itilv5-deploy-test-')
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        (self.repo / 'scripts').mkdir()
        for name in ('deploy.sh', 'patch.sh'):
            shutil.copy2(ROOT / 'scripts' / name, self.repo / 'scripts' / name)
        for name in ('compose.yaml', 'Dockerfile', '.env.example'):
            shutil.copy2(ROOT / name, self.repo / name)
        (self.repo / 'VERSION').write_text('2.0.0\n')
        self.bin = self.repo / 'bin'
        self.bin.mkdir()
        for command in ('docker', 'git'):
            executable = self.bin / command
            executable.write_text(FAKE_COMMAND)
            executable.chmod(0o755)
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ['PATH'], MOCK_ROOT=str(self.repo))
        for key in list(self.env):
            if key.startswith('MOCK_') and key != 'MOCK_ROOT':
                del self.env[key]
        self.env.pop('DEPLOY_WAIT_TIMEOUT', None)

    def run_script(self, *args, script='deploy.sh', **mock):
        env = dict(self.env, **{key: str(value) for key, value in mock.items()})
        return subprocess.run(['bash', str(self.repo / 'scripts' / script), *args],
                              cwd=self.repo, env=env, text=True, input='',
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)

    def calls(self):
        path = self.repo / 'calls.jsonl'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def docker_command(self, command):
        return [c for c in self.calls() if c['tool'] == 'docker' and
                c['args'][:1] == ['compose'] and command in c['args'] and
                '--help' not in c['args']]

    def assert_success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_bash_syntax(self):
        result = subprocess.run(['bash', '-n', str(self.repo / 'scripts' / 'deploy.sh'),
                                 str(self.repo / 'scripts' / 'patch.sh')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_help_needs_no_docker(self):
        result = self.run_script('--help')
        self.assert_success(result)
        self.assertIn('clean-redeploy', result.stdout)
        self.assertEqual(self.calls(), [])

    def test_native_git_bash_docker_paths_are_normalized(self):
        converter = self.bin / 'cygpath'
        converter.write_text("#!/bin/sh\nprintf '%s\\n' 'C:/Atlas Demo'\n")
        converter.chmod(0o755)
        shutil.copy2(self.repo / '.env.example', self.repo / '.env')
        result = self.run_script('status', MOCK_INSTALLED=1)
        self.assert_success(result)
        calls = [c for c in self.calls() if c['tool'] == 'docker' and '--project-directory' in c['args']]
        self.assertTrue(calls)
        for call in calls:
            args = call['args']
            self.assertEqual(args[args.index('--project-directory') + 1], 'C:/Atlas Demo')
            self.assertEqual(args[args.index('--file') + 1], 'C:/Atlas Demo/compose.yaml')
            self.assertEqual(args[args.index('--env-file') + 1], 'C:/Atlas Demo/.env')
            self.assertEqual(call['msys'], '1')

    def test_docker_context_excludes_private_manager_files(self):
        excluded = (ROOT / '.dockerignore').read_text().splitlines()
        for path in ('.env', '.envbackup', '.env-edit-*', 'backups'):
            self.assertIn(path, excluded)

    def test_image_status_does_not_join_possibly_empty_repo_tags(self):
        result = self.run_script('status', MOCK_IMAGES=1)
        self.assert_success(result)
        calls = [c for c in self.calls() if c['tool'] == 'docker' and c['args'][:2] == ['image', 'inspect']]
        self.assertTrue(calls)
        for call in calls:
            template = call['args'][call['args'].index('--format') + 1]
            self.assertIn('{{json .RepoTags}}', template)
            self.assertNotIn('join .RepoTags', template)

    def test_install_builds_recreates_and_waits(self):
        result = self.run_script('install')
        self.assert_success(result)
        self.assertEqual(self.docker_command('build')[0]['args'][-3:], ['build', '--pull', 'atlas'])
        up = self.docker_command('up')[0]
        for flag in ('--detach', '--force-recreate', '--wait', '--wait-timeout'):
            self.assertIn(flag, up['args'])
        self.assertEqual(up['version'], '2.0.0')
        self.assertIn('No existing containers installed', result.stdout)
        self.assertFalse(any(c['args'][:1] in (['pull'], ['fetch']) for c in self.calls() if c['tool'] == 'git'))
        self.assertIn('PORT=49152', (self.repo / '.env').read_text())
        self.assertEqual((self.repo / '.envbackup').read_bytes(), (self.repo / '.env.example').read_bytes())

    def test_update_fetches_compares_fast_forwards_and_rereads_version(self):
        result = self.run_script('update', '--no-cache', APP_VERSION='9.9.9', MOCK_INSTALLED=1)
        self.assert_success(result)
        calls = self.calls()
        fetch = next(i for i,c in enumerate(calls) if c['tool'] == 'git' and c['args'] == ['fetch', 'origin', 'main'])
        compare = next(i for i,c in enumerate(calls) if c['tool'] == 'git' and c['args'][:1] == ['rev-list'])
        pull = next(i for i,c in enumerate(calls) if c['tool'] == 'git' and c['args'] == ['pull', '--ff-only', 'origin', 'main'])
        build = self.docker_command('build')[0]
        build_index = calls.index(build)
        self.assertLess(fetch, compare)
        self.assertLess(compare, pull)
        self.assertLess(pull, build_index)
        self.assertEqual(build['version'], '2.1.0')
        self.assertEqual(build['revision'], '2222222')
        self.assertIn('--no-cache', build['args'])
        self.assertIn('--pull', build['args'])
        self.assertEqual(self.docker_command('up')[0]['version'], '2.1.0')
        self.assertIn('version=2.0.0', result.stdout)
        self.assertIn('version=2.1.0', result.stdout)
        self.assertIn('Commit difference', result.stdout)

    def test_install_pull_is_explicit(self):
        result = self.run_script('install', '--pull')
        self.assert_success(result)
        self.assertEqual(self.docker_command('build')[0]['version'], '2.1.0')
        self.assertTrue(any(c['args'] == ['pull', '--ff-only', 'origin', 'main'] for c in self.calls()))

    def test_already_current_dirty_install_skips_pull_and_preserves_local_work(self):
        local = self.repo / 'local-study-notes.txt'
        local.write_text('Keep this local file unchanged.\n')
        result = self.run_script('install', '--pull', '--mode', 'direct', '--bind', '0.0.0.0', '--port', 'auto', '--no-cache',
                                 MOCK_SYNC=1, MOCK_COUNTS='0\t0', MOCK_DIRTY=' M scripts/build.py\n?? local-study-notes.txt\n')
        self.assert_success(result)
        self.assertIn('Already at the latest GitHub main commit; no pull is needed', result.stdout)
        self.assertIn('Local changes are preserved', result.stdout)
        self.assertEqual(local.read_text(), 'Keep this local file unchanged.\n')
        self.assertEqual(self.docker_command('build')[0]['version'], '2.0.0')
        self.assertFalse(any(c['tool'] == 'git' and c['args'][:1] in (['pull'], ['stash'], ['reset'], ['clean']) for c in self.calls()))

    def test_already_current_clean_update_skips_redundant_pull(self):
        result = self.run_script('update', MOCK_SYNC=1, MOCK_COUNTS='0\t0')
        self.assert_success(result)
        self.assertEqual(self.docker_command('build')[0]['version'], '2.0.0')
        self.assertFalse(any(c['tool'] == 'git' and c['args'][:1] == ['pull'] for c in self.calls()))

    def test_already_current_non_main_checkout_is_still_refused(self):
        result = self.run_script('update', MOCK_SYNC=1, MOCK_COUNTS='0\t0', MOCK_BRANCH='rollback')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('outside branch main', result.stdout)
        self.assertEqual(self.docker_command('build'), [])

    def test_dirty_tree_refuses_pull_without_force_or_rebuild(self):
        original = (self.repo / 'VERSION').read_bytes()
        result = self.run_script('update', '--yes', MOCK_DIRTY=' M src/atlas.html\n?? notes.txt\n')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('working tree is dirty', result.stdout)
        self.assertIn(' M src/atlas.html', result.stdout)
        self.assertIn('?? notes.txt', result.stdout)
        self.assertIn('fix-install.sh --repo', result.stdout)
        self.assertEqual((self.repo / 'VERSION').read_bytes(), original)
        self.assertEqual(self.docker_command('build'), [])
        self.assertFalse(any(c['args'][:1] in (['pull'], ['reset'], ['stash'], ['checkout']) for c in self.calls() if c['tool'] == 'git'))
        self.assertFalse((self.repo / '.env').exists())

    def test_divergence_has_no_reset_and_no_rebuild(self):
        result = self.run_script('update', MOCK_DIVERGED=1, MOCK_COUNTS='1\t1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('fast-forward', result.stdout)
        self.assertIn('bash scripts/deploy.sh logs', result.stdout)
        self.assertEqual(self.docker_command('build'), [])
        self.assertFalse(any('reset' in c['args'] or '--force' in c['args'] for c in self.calls()))

    def test_other_branch_refuses_pull_but_install_can_rebuild(self):
        result = self.run_script('update', MOCK_BRANCH='rollback')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('outside branch main', result.stdout)
        self.assertEqual(self.docker_command('build'), [])
        result = self.run_script('install', MOCK_BRANCH='rollback')
        self.assert_success(result)

    def test_existing_env_never_overwritten_even_after_pull(self):
        content = b'BIND_ADDRESS=0.0.0.0\nPORT=9090\nAPP_VERSION=1.0.0\n# Keep my edits\n'
        (self.repo / '.env').write_bytes(content)
        result = self.run_script('update')
        self.assert_success(result)
        self.assertEqual((self.repo / '.env').read_bytes(), content)
        self.assertIn('Preserving existing .env unchanged', result.stdout)
        build = self.docker_command('build')[0]
        self.assertEqual(build['version'], '2.1.0')
        self.assertIn('--env-file', build['args'])
        self.assertIn(str(self.repo / '.env'), build['args'])

    def test_clean_requires_specific_confirmation(self):
        result = self.run_script('clean-redeploy', MOCK_INSTALLED=1, MOCK_IMAGES=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('interactive confirmation or explicit --yes', result.stdout)
        self.assertIn('progress stays in each browser', result.stdout)
        self.assertIn('itilv5foundation:1.9.0', result.stdout)
        self.assertEqual(self.docker_command('down'), [])
        self.assertEqual(self.docker_command('build'), [])
        self.assertFalse(any(c['args'][:2] == ['image', 'rm'] for c in self.calls()))

    @unittest.skipUnless(hasattr(os, 'openpty'), 'A POSIX terminal is required')
    def test_interactive_confirmation_accepts_only_exact_phrase(self):
        master, slave = os.openpty()
        try:
            process = subprocess.Popen(['bash', str(self.repo / 'scripts' / 'deploy.sh'), 'clean-redeploy'],
                                       cwd=self.repo, env=self.env, stdin=slave,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            os.close(slave)
            slave = None
            os.write(master, b'\n\nclean-redeploy\n')
            output, _ = process.communicate(timeout=15)
            self.assertEqual(process.returncode, 0, output)
            self.assertIn('Type clean-redeploy to confirm', output)
            self.assertEqual(len(self.docker_command('down')), 1)
        finally:
            if slave is not None:
                os.close(slave)
            os.close(master)

    @unittest.skipUnless(hasattr(os, 'openpty'), 'A POSIX terminal is required')
    def test_interactive_confirmation_cancellation_is_not_destructive(self):
        master, slave = os.openpty()
        try:
            process = subprocess.Popen(['bash', str(self.repo / 'scripts' / 'deploy.sh'), 'clean-redeploy'],
                                       cwd=self.repo, env=self.env, stdin=slave,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            os.close(slave)
            slave = None
            os.write(master, b'\n\nyes\n')
            output, _ = process.communicate(timeout=15)
            self.assertNotEqual(process.returncode, 0, output)
            self.assertIn('Cleanup cancelled', output)
            self.assertEqual(self.docker_command('down'), [])
            self.assertEqual(self.docker_command('build'), [])
        finally:
            if slave is not None:
                os.close(slave)
            os.close(master)

    def test_clean_yes_scope_is_only_application(self):
        result = self.run_script('clean-redeploy', '--yes', '--no-cache', MOCK_INSTALLED=1, MOCK_IMAGES=1,
                                 COMPOSE_PROJECT_NAME='unrelated')
        self.assert_success(result)
        down = self.docker_command('down')[0]
        self.assertIn('--project-name', down['args'])
        self.assertEqual(down['args'][down['args'].index('--project-name')+1], 'itilv5foundation')
        self.assertIn('--remove-orphans', down['args'])
        self.assertNotIn('--volumes', down['args'])
        self.assertNotIn('--rmi', down['args'])
        removed = [c['args'][-1] for c in self.calls() if c['args'][:2] == ['image', 'rm']]
        self.assertEqual(removed, ['sha256:appimage', 'itilv5foundation:1.9.0', 'sha256:dangling'])
        self.assertNotIn('itilv5foundation:2.0.0', removed)  # Never delete the freshly built tag.
        self.assertNotIn('unrelated:latest', removed)
        self.assertTrue(all('label=io.itilv5foundation.application=itilv5foundation' in c['args'] for c in self.calls() if c['args'][:2] == ['image', 'ls']))
        self.assertFalse(any('prune' in c['args'] or '-f' in c['args'] or '--force' in c['args'] for c in self.calls()))
        self.assertIn('--no-cache', self.docker_command('build')[0]['args'])
        self.assertIn('Leaving non-application tag untouched', result.stdout)
        self.assertLess(self.calls().index(self.docker_command('build')[0]), self.calls().index(down))
        self.assertLess(self.calls().index(down), self.calls().index(self.docker_command('up')[0]))

    def test_clean_pull_updates_before_deletion_and_build(self):
        result = self.run_script('clean-redeploy', '--pull', '--yes', MOCK_IMAGES=1)
        self.assert_success(result)
        self.assertEqual(self.docker_command('down')[0]['version'], '2.1.0')
        self.assertEqual(self.docker_command('build')[0]['version'], '2.1.0')

    def test_status_and_stop_do_not_build_or_pull(self):
        for command in ('status', 'stop'):
            with self.subTest(command=command):
                result = self.run_script(command, MOCK_INSTALLED=1)
                self.assert_success(result)
        self.assertEqual(self.docker_command('build'), [])
        self.assertFalse(any(c['args'][:1] == ['pull'] for c in self.calls() if c['tool'] == 'git'))
        self.assertEqual(self.docker_command('stop')[0]['args'][-2:], ['stop', 'atlas'])

    def test_logs_follow_only_atlas(self):
        result = self.run_script('logs')
        self.assert_success(result)
        self.assertEqual(self.docker_command('logs')[0]['args'][-5:], ['logs', '--follow', '--tail', '100', 'atlas'])

    def test_docker_access_failure_has_exact_next_step(self):
        result = self.run_script('install', MOCK_DOCKER_FAIL=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Cannot access Docker', result.stdout)
        self.assertIn('docker info', result.stdout)
        self.assertEqual(self.docker_command('build'), [])

    def test_old_compose_fails_before_build(self):
        result = self.run_script('install', MOCK_OLD_COMPOSE=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Upgrade', result.stdout)
        self.assertEqual(self.docker_command('build'), [])

    def test_health_failure_is_not_reported_as_success(self):
        result = self.run_script('install', MOCK_HEALTH_FAIL=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('container unhealthy', result.stdout)
        self.assertNotIn('Deployment healthy.', result.stdout)

    def test_invalid_arguments_do_not_touch_docker(self):
        for args in (('wat',), ('status', '--pull'), ('install', 'stop')):
            with self.subTest(args=args):
                self.assertNotEqual(self.run_script(*args).returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_invalid_source_version_refused(self):
        (self.repo / 'VERSION').write_text('bad/tag\n')
        result = self.run_script('install')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Docker-tag-safe version', result.stdout)
        self.assertEqual(self.docker_command('build'), [])

    def test_patch_checks_version_and_invokes_safe_update(self):
        result = self.run_script('--no-cache', '--yes', script='patch.sh')
        self.assert_success(result)
        self.assertIn('current source VERSION=2.0.0', result.stdout)
        self.assertEqual(self.docker_command('build')[0]['version'], '2.1.0')
        self.assertIn('--no-cache', self.docker_command('build')[0]['args'])
        self.assertEqual(self.docker_command('down'), [])
        self.assertTrue(any(c['args'] == ['pull', '--ff-only', 'origin', 'main'] for c in self.calls()))

    def test_patch_dirty_tree_and_default_options(self):
        result = self.run_script(script='patch.sh', MOCK_DIRTY=' M local.txt\n')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.docker_command('build'), [])
        result = self.run_script(script='patch.sh')
        self.assert_success(result)

    def test_git_bash_path_conversion_disabled(self):
        result = self.run_script('install')
        self.assert_success(result)
        self.assertTrue(all(c['msys'] == '1' for c in self.calls() if c['tool'] == 'docker'))

    def test_live_port_recovered_when_saved_auto_zero_missing_or_no_env(self):
        path = self.repo / '.env'
        for saved in ('0', 'auto', None, 'no-file'):
            with self.subTest(saved=saved):
                for marker in ('.started', '.built', 'calls.jsonl'):
                    (self.repo / marker).unlink(missing_ok=True)
                if saved == 'no-file':
                    path.unlink(missing_ok=True)
                else:
                    path.write_text('BIND_ADDRESS=127.0.0.1\n' +
                                    ('' if saved is None else 'PORT=' + saved + '\n'))
                result = self.run_script('install', MOCK_INSTALLED=1, MOCK_LIVE_MAPPING='127.0.0.1:32773',
                                         COMPOSE_PROJECT_NAME='unrelated')
                self.assert_success(result)
                self.assertIn('Keeping existing atlas published host port 32773', result.stdout)
                self.assertEqual(self.docker_command('build')[0]['port'], '32773')
                self.assertEqual(self.docker_command('up')[0]['port'], '32773')
                self.assertIn('PORT=32773\n', path.read_text())
                self.assertEqual(self.docker_command('down'), [])
                before_build = self.calls()[:self.calls().index(self.docker_command('build')[0])]
                lookup = next(c for c in before_build if c['tool'] == 'docker' and 'port' in c['args'])
                self.assertEqual(lookup['args'][-3:], ['port', 'atlas', '8080'])
                self.assertEqual(lookup['args'][lookup['args'].index('--project-name') + 1], 'itilv5foundation')

    def test_same_port_dual_stack_mappings_preserve_selected_ipv6_bind(self):
        (self.repo / '.env').write_text('PORT=0\nBIND_ADDRESS=[::1]\n')
        result = self.run_script('install', MOCK_INSTALLED=1,
                                 MOCK_LIVE_MAPPING='0.0.0.0:32773\n[::]:32773')
        self.assert_success(result)
        self.assertEqual(self.docker_command('up')[0]['port'], '32773')
        self.assertEqual(self.docker_command('up')[0]['bind'], '::1')
        self.assertIn('BIND_ADDRESS=::1\n', (self.repo / '.env').read_text())

    def test_recovered_port_does_not_override_explicit_bind(self):
        (self.repo / '.env').write_text('PORT=auto\nBIND_ADDRESS=::1\n')
        result = self.run_script('install', '--bind', '0.0.0.0', MOCK_INSTALLED=1,
                                 MOCK_LIVE_MAPPING='[::1]:32773')
        self.assert_success(result)
        self.assertEqual(self.docker_command('build')[0]['port'], '32773')
        self.assertEqual(self.docker_command('up')[0]['bind'], '0.0.0.0')
        self.assertIn('BIND_ADDRESS=0.0.0.0\n', (self.repo / '.env').read_text())

    def test_explicit_auto_and_zero_do_not_recover_live_port(self):
        for port in ('auto', '0'):
            with self.subTest(port=port):
                for marker in ('.started', 'calls.jsonl'):
                    (self.repo / marker).unlink(missing_ok=True)
                (self.repo / '.env').write_text('PORT=32773\nBIND_ADDRESS=127.0.0.1\n')
                result = self.run_script('install', '--port', port, MOCK_INSTALLED=1,
                                         MOCK_LIVE_MAPPING='malformed mapping')
                self.assert_success(result)
                self.assertEqual(self.docker_command('build')[0]['port'], '0')
                self.assertEqual(self.docker_command('up')[0]['port'], '0')
                self.assertEqual(len(self.docker_command('port')), 1)  # Only post-start validation.
                self.assertIn('PORT=49152\n', (self.repo / '.env').read_text())

    def test_concrete_saved_and_explicit_numeric_ports_take_precedence(self):
        for saved, args, expected in (('32773', (), '32773'),
                                      ('32773', ('--port', '9123'), '9123'),
                                      ('0', ('--port', '9124'), '9124')):
            with self.subTest(saved=saved, args=args):
                for marker in ('.started', 'calls.jsonl'):
                    (self.repo / marker).unlink(missing_ok=True)
                (self.repo / '.env').write_text('PORT=' + saved + '\nBIND_ADDRESS=127.0.0.1\n')
                result = self.run_script('install', *args, MOCK_INSTALLED=1,
                                         MOCK_LIVE_MAPPING='127.0.0.1:32774\n[::1]:32775')
                self.assert_success(result)
                self.assertEqual(self.docker_command('build')[0]['port'], expected)
                self.assertEqual(self.docker_command('up')[0]['port'], expected)
                self.assertEqual(len(self.docker_command('port')), 1)

    def test_malformed_or_ambiguous_live_mapping_refuses_new_port_or_recreation(self):
        original = 'PORT=0\nBIND_ADDRESS=127.0.0.1\nTOKEN=keep\n'
        (self.repo / '.env').write_text(original)
        for mapping in ('not a mapping', '127.0.0.1:0', '127.0.0.1:65536',
                        '999.0.0.1:32773', '[::1:32773', '::1]:32773',
                        '127.0.0.1:32773\n[::1]:32774',
                        '127.0.0.1:32773\ninvalid',
                        '127.0.0.1:32773\n\n[::1]:32773'):
            with self.subTest(mapping=mapping):
                (self.repo / 'calls.jsonl').unlink(missing_ok=True)
                result = self.run_script('install', MOCK_INSTALLED=1, MOCK_LIVE_MAPPING=mapping)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn('Cannot safely recover the existing atlas port', result.stdout)
                self.assertEqual(self.docker_command('build'), [])
                self.assertEqual(self.docker_command('up'), [])
                self.assertEqual(self.docker_command('down'), [])
                self.assertEqual(self.docker_command('config'), [])
                self.assertEqual((self.repo / '.env').read_text(), original)
                self.assertFalse((self.repo / '.envbackup').exists())
                self.assertFalse((self.repo / '.runtime/site-status.txt').exists())

    def test_no_container_does_not_invent_existing_mapping(self):
        result = self.run_script('install', MOCK_INSTALLED=0, MOCK_LIVE_MAPPING='127.0.0.1:32773')
        self.assert_success(result)
        self.assertEqual(self.docker_command('build')[0]['port'], '0')
        self.assertEqual(self.docker_command('up')[0]['port'], '0')
        self.assertEqual(len(self.docker_command('port')), 1)
        self.assertNotIn('Keeping existing atlas published host port', result.stdout)

    def test_existing_container_without_host_publication_can_use_auto(self):
        (self.repo / '.env').write_text('PORT=0\nBIND_ADDRESS=127.0.0.1\n')
        result = self.run_script('install', MOCK_INSTALLED=1, MOCK_LIVE_MAPPING='')
        self.assert_success(result)
        self.assertEqual(self.docker_command('build')[0]['port'], '0')
        self.assertEqual(self.docker_command('up')[0]['port'], '0')
        self.assertIn('PORT=49152\n', (self.repo / '.env').read_text())

    def test_prior_traefik_no_published_port_can_switch_to_direct_auto(self):
        original = 'DEPLOY_MODE=traefik\nPORT=0\nBIND_ADDRESS=127.0.0.1\nSITE_DOMAIN=study.example.com\n'
        (self.repo / '.env').write_text(original)
        result = self.run_script('install', '--mode', 'direct', MOCK_INSTALLED=1, MOCK_LIVE_PORT_FAIL=1)
        self.assert_success(result)
        self.assertEqual(self.docker_command('build')[0]['port'], '0')
        self.assertEqual(self.docker_command('up')[0]['port'], '0')
        self.assertNotIn(str(self.repo / 'compose.traefik.yaml'), self.docker_command('up')[0]['args'])
        self.assertIn('DEPLOY_MODE=direct\n', (self.repo / '.env').read_text())
        self.assertEqual((self.repo / '.envbackup').read_text(), original)

    def test_multiple_existing_atlas_containers_fail_before_mapping_or_build(self):
        (self.repo / '.env').write_text('PORT=0\nBIND_ADDRESS=127.0.0.1\n')
        result = self.run_script('install', MOCK_INSTALLED=1,
                                 MOCK_CONTAINER_IDS='atlas-one\natlas-two',
                                 MOCK_LIVE_MAPPING='127.0.0.1:32773')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Cannot safely recover the existing atlas port', result.stdout)
        self.assertEqual(self.docker_command('port'), [])
        self.assertEqual(self.docker_command('build'), [])
        self.assertEqual(self.docker_command('up'), [])

    def test_site_status_does_not_report_imaginary_mapping_without_container(self):
        result = self.run_script('site-status', MOCK_INSTALLED=0, MOCK_MAPPING='127.0.0.1:32773')
        self.assert_success(result)
        self.assertIn('Live Docker mapping unavailable', result.stdout)
        self.assertNotIn('Actual published mappings', result.stdout)
        self.assertNotIn('http://127.0.0.1:32773', result.stdout)
        self.assertEqual(self.docker_command('port'), [])

    def test_live_container_lookup_failure_does_not_select_new_port(self):
        result = self.run_script('install', MOCK_PS_FAIL=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Cannot safely recover the existing atlas port', result.stdout)
        self.assertEqual(self.docker_command('port'), [])
        self.assertEqual(self.docker_command('build'), [])
        self.assertEqual(self.docker_command('up'), [])
        self.assertFalse((self.repo / '.env').exists())

    def test_recovered_occupied_port_never_falls_back(self):
        original = 'PORT=0\nBIND_ADDRESS=127.0.0.1\n'
        (self.repo / '.env').write_text(original)
        result = self.run_script('install', MOCK_INSTALLED=1,
                                 MOCK_LIVE_MAPPING='127.0.0.1:32773', MOCK_OCCUPIED=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('port is already allocated', result.stdout)
        self.assertEqual(len(self.docker_command('up')), 1)
        self.assertEqual(self.docker_command('up')[0]['port'], '32773')
        self.assertEqual(self.docker_command('down'), [])
        self.assertEqual(self.docker_command('stop'), [])
        self.assertEqual((self.repo / '.env').read_text(), original)
        self.assertFalse((self.repo / '.envbackup').exists())
        self.assertFalse((self.repo / '.runtime/site-status.txt').exists())

    def test_build_failure_leaves_existing_app_running_for_all_build_actions(self):
        original = 'PORT=0\nBIND_ADDRESS=127.0.0.1\n'
        for command in ('install', 'update', 'clean-redeploy'):
            with self.subTest(command=command):
                (self.repo / 'calls.jsonl').unlink(missing_ok=True)
                (self.repo / '.env').write_text(original)
                (self.repo / '.running').write_text('existing app')
                result = self.run_script(command, *(['--yes'] if command == 'clean-redeploy' else []),
                                         MOCK_INSTALLED=1, MOCK_BUILD_FAIL=1,
                                         MOCK_SYNC=1, MOCK_COUNTS='0\t0',
                                         MOCK_LIVE_MAPPING='127.0.0.1:32773')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('mock build failed', result.stdout)
                self.assertEqual(self.docker_command('build')[0]['port'], '32773')
                self.assertEqual(self.docker_command('up'), [])
                self.assertEqual(self.docker_command('down'), [])
                self.assertEqual(self.docker_command('stop'), [])
                self.assertFalse(any(c['args'][:2] == ['image', 'rm'] for c in self.calls()))
                self.assertEqual((self.repo / '.running').read_text(), 'existing app')
                self.assertEqual((self.repo / '.env').read_text(), original)
                self.assertFalse((self.repo / '.envbackup').exists())
                self.assertFalse((self.repo / '.runtime/site-status.txt').exists())

    def test_failed_new_build_does_not_create_settings_or_cache(self):
        result = self.run_script('install', MOCK_BUILD_FAIL=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.docker_command('up'), [])
        self.assertFalse((self.repo / '.env').exists())
        self.assertFalse((self.repo / '.envbackup').exists())
        self.assertFalse((self.repo / '.runtime/site-status.txt').exists())

    def test_post_start_ambiguous_mapping_does_not_persist_config_or_cache(self):
        original = 'PORT=32773\nBIND_ADDRESS=127.0.0.1\n'
        (self.repo / '.env').write_text(original)
        result = self.run_script('install', '--port', 'auto',
                                 MOCK_MAPPING='127.0.0.1:32774\n[::1]:32775')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Settings/cache not saved', result.stdout)
        self.assertNotIn('Deployment healthy.', result.stdout)
        self.assertEqual((self.repo / '.env').read_text(), original)
        self.assertFalse((self.repo / '.envbackup').exists())
        self.assertFalse((self.repo / '.runtime/site-status.txt').exists())

    def test_unexpected_concrete_post_start_port_preserves_existing_records(self):
        original = 'PORT=32773\nBIND_ADDRESS=127.0.0.1\n'
        (self.repo / '.env').write_text(original)
        (self.repo / '.envbackup').write_text('older settings\n')
        (self.repo / '.runtime').mkdir()
        (self.repo / '.runtime/site-status.txt').write_text('historical success\n')
        result = self.run_script('install', MOCK_INSTALLED=1, MOCK_MAPPING='127.0.0.1:32774')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('differs from selected port 32773', result.stdout)
        self.assertNotIn('Deployment healthy.', result.stdout)
        self.assertEqual(len(self.docker_command('up')), 1)
        self.assertEqual(self.docker_command('up')[0]['port'], '32773')
        self.assertEqual((self.repo / '.env').read_text(), original)
        self.assertEqual((self.repo / '.envbackup').read_text(), 'older settings\n')
        self.assertEqual((self.repo / '.runtime/site-status.txt').read_text(), 'historical success\n')

    def test_git_preflight_finishes_before_live_port_recovery(self):
        result = self.run_script('update', MOCK_INSTALLED=1, MOCK_LIVE_MAPPING='127.0.0.1:32773')
        self.assert_success(result)
        calls = self.calls()
        pull = next(i for i, c in enumerate(calls) if c['tool'] == 'git' and c['args'][:1] == ['pull'])
        self.assertLess(pull, calls.index(self.docker_command('port')[0]))
        for marker in ('.started', '.pulled', 'calls.jsonl'):
            (self.repo / marker).unlink(missing_ok=True)
        (self.repo / 'VERSION').write_text('2.0.0\n')
        result = self.run_script('update', MOCK_INSTALLED=1, MOCK_DIRTY=' M local.txt\n',
                                 MOCK_LIVE_MAPPING='malformed')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.docker_command('port'), [])
        self.assertEqual(self.docker_command('build'), [])

    def test_clean_retains_candidate_image_if_build_reuses_its_id(self):
        result = self.run_script('clean-redeploy', '--yes', MOCK_INSTALLED=1, MOCK_IMAGES=1,
                                 MOCK_BUILT_ID='sha256:appimage')
        self.assert_success(result)
        removed = [c['args'][-1] for c in self.calls() if c['args'][:2] == ['image', 'rm']]
        self.assertEqual(removed, ['itilv5foundation:1.9.0', 'sha256:dangling'])
        self.assertIn('Retaining successfully built app image: itilv5foundation:2.0.0', result.stdout)
        self.assertLess(self.calls().index(self.docker_command('build')[0]),
                        self.calls().index(self.docker_command('down')[0]))
        self.assertEqual(self.docker_command('up')[0]['args'][-1], 'atlas')

    @unittest.skipUnless(hasattr(os, 'openpty'), 'A POSIX terminal is required')
    def test_interactive_blank_recovers_live_port_and_explicit_auto_is_honored(self):
        for answer, expected in (('', '32773'), ('auto', '0'), ('9123', '9123')):
            with self.subTest(answer=answer):
                for marker in ('.started', 'calls.jsonl'):
                    (self.repo / marker).unlink(missing_ok=True)
                (self.repo / '.env').write_text('PORT=0\nBIND_ADDRESS=127.0.0.1\n')
                master, slave = os.openpty()
                try:
                    process = subprocess.Popen(['bash', str(self.repo / 'scripts/deploy.sh'), 'install'],
                                               cwd=self.repo, env=dict(self.env, MOCK_INSTALLED='1',
                                               MOCK_LIVE_MAPPING='127.0.0.1:32773'), stdin=slave,
                                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                    os.close(slave)
                    slave = None
                    os.write(master, ('\n' + answer + '\n').encode())
                    output, _ = process.communicate(timeout=15)
                    self.assertEqual(process.returncode, 0, output)
                    self.assertEqual(self.docker_command('up')[0]['port'], expected)
                    self.assertEqual(len(self.docker_command('port')), 2 if answer == '' else 1)
                finally:
                    if slave is not None:
                        os.close(slave)
                    os.close(master)


if __name__ == '__main__':
    unittest.main()
