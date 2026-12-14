"""Direct deployment port/status/log contracts; mocked Docker, no real VPS.
Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
Personal learning/revision resource, not an official PeopleCert publication.
"""
import os
from pathlib import Path
import subprocess
import unittest
import test_deploy


class PortTests(unittest.TestCase):
    setUp = test_deploy.DeployTests.setUp
    run_script = test_deploy.DeployTests.run_script
    calls = test_deploy.DeployTests.calls
    docker_command = test_deploy.DeployTests.docker_command
    assert_success = test_deploy.DeployTests.assert_success
    def test_explicit_and_auto_ports(self):
        for port, actual in [('9087', '9087'), ('auto', '49152'), ('0', '49152')]:
            with self.subTest(port=port):
                result = self.run_script('install', '--port', port, '--bind', '127.0.0.1')
                self.assert_success(result)
                self.assertIn('PORT='+actual, (self.repo / '.env').read_text())
                self.assertIn('http://127.0.0.1:'+actual, result.stdout)
                self.assertEqual(self.docker_command('up')[-1]['port'], '0' if port in ('auto', '0') else port)

    def test_post_healthy_persistence_and_private_cache(self):
        content = 'PORT=9090\nBIND_ADDRESS=127.0.0.1\nUNKNOWN="$(touch should-not-exist)"\n# keep\n'
        (self.repo / '.env').write_text(content)
        result = self.run_script('install', '--port', 'auto')
        self.assert_success(result)
        saved = (self.repo / '.env').read_text()
        self.assertIn('PORT=49152', saved)
        self.assertIn('UNKNOWN="$(touch should-not-exist)"', saved)
        self.assertEqual((self.repo / '.envbackup').read_text(), content)
        self.assertFalse((self.repo / 'should-not-exist').exists())
        for file in ('.env', '.envbackup', '.runtime/site-status.txt'):
            self.assertEqual((self.repo / file).stat().st_mode & 0o777, 0o600)
        cache = (self.repo / '.runtime/site-status.txt').read_text()
        self.assertIn('Last successful healthy startup UTC:', cache)
        self.assertIn('Version: 2.0.0', cache)
        self.assertIn('Source revision: 1111111', cache)
        self.assertIn('http://127.0.0.1:49152', cache)

    def test_failure_does_not_persist_requested_settings(self):
        content = 'BIND_ADDRESS=127.0.0.1\nPORT=9090\n'
        (self.repo / '.env').write_text(content)
        result = self.run_script('install', '--port', 'auto', '--bind', '0.0.0.0', MOCK_HEALTH_FAIL=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.repo / '.env').read_text(), content)
        self.assertFalse((self.repo / '.runtime/site-status.txt').exists())

    def test_missing_or_zero_actual_mapping_not_success(self):
        result = self.run_script('install', '--port', 'auto', MOCK_MAPPING='127.0.0.1:0')
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Deployment healthy.', result.stdout)
        self.assertFalse((self.repo / '.runtime/site-status.txt').exists())

    def test_update_retains_existing_port(self):
        content = 'BIND_ADDRESS=127.0.0.1\nPORT=9123\n# unchanged\n'
        (self.repo / '.env').write_text(content)
        result = self.run_script('update')
        self.assert_success(result)
        self.assertEqual(self.docker_command('up')[0]['port'], '9123')
        self.assertEqual((self.repo / '.env').read_text(), content)

    def test_flags_do_not_edit_env_before_safe_pull(self):
        content = 'PORT=9123\nBIND_ADDRESS=127.0.0.1\n'
        (self.repo / '.env').write_text(content)
        result = self.run_script('update', '--port', 'auto', '--bind', '0.0.0.0', MOCK_DIRTY=' M file\n')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.repo / '.env').read_text(), content)
        self.assertFalse((self.repo / '.envbackup').exists())

    def test_status_mismatch_and_wildcard_guidance(self):
        (self.repo / '.env').write_text('PORT=9123\nBIND_ADDRESS=0.0.0.0\nSITE_URL=https://study.example.com\n')
        result = self.run_script('status', MOCK_MAPPING='0.0.0.0:49152')
        self.assert_success(result)
        self.assertIn('http://127.0.0.1:49152', result.stdout)
        self.assertIn('Configured vs live mismatch', result.stdout)
        self.assertIn('YOUR Docker host IP/DNS', result.stdout)
        self.assertIn('https://study.example.com', result.stdout)

    def test_cached_site_status_without_docker_git_or_python(self):
        self.assert_success(self.run_script('install', '--port', '9134'))
        minimal = self.repo / 'minimal-bin'
        minimal.mkdir()
        for name in ('dirname', 'cat'):
            os.symlink('/usr/bin/'+name, minimal / name)
        result = subprocess.run(['/bin/bash', str(self.repo / 'scripts/deploy.sh'), 'site-status'],
                                cwd=self.repo, env=dict(self.env, PATH=str(minimal)), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertIn('CACHED last successful deployment', result.stdout)
        self.assertIn('NOT current health', result.stdout)
        self.assertIn('http://127.0.0.1:9134', result.stdout)

    def test_invalid_port_and_flag_scope_fail_early(self):
        for args in [('install', '--port', '65536'), ('install', '--port', '-1'),
                     ('install', '--port', 'abc'), ('install', '--port'),
                     ('status', '--port', '80'), ('site-status', '--bind', '0.0.0.0'),
                     ('install', '--output', 'oops'), ('logs-export', '--port', '80'),
                     ('install', '--bind', 'example.com'), ('install', '--bind', '999.0.0.1')]:
            with self.subTest(args=args):
                self.assertNotEqual(self.run_script(*args).returncode, 0)
        self.assertEqual(self.calls(), [])
        self.assertFalse((self.repo / '.env').exists())

    def test_occupied_manual_port_no_fallback(self):
        (self.repo / '.env').write_text('PORT=9123\nBIND_ADDRESS=127.0.0.1\n')
        result = self.run_script('install', '--port', '8080', MOCK_OCCUPIED=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('port is already allocated', result.stdout)
        self.assertEqual(len(self.docker_command('up')), 1)
        self.assertEqual(self.docker_command('up')[0]['port'], '8080')
        self.assertIn('PORT=9123', (self.repo / '.env').read_text())

    def test_public_and_ipv6_bind(self):
        for bind in ('0.0.0.0', '::1'):
            result = self.run_script('install', '--bind', bind, '--port', '9135')
            self.assert_success(result)
            self.assertIn('BIND_ADDRESS='+bind, (self.repo / '.env').read_text())
            self.assertIn('http://'+('[::1]' if ':' in bind else '127.0.0.1')+':9135', result.stdout)
        result = self.run_script('install', '--bind', '0.0.0.0', '--port', '9135')
        self.assertIn('NO-AUTHENTICATION', result.stdout)

    def test_legacy_bracketed_ipv6_setting_is_normalized(self):
        original = 'PORT=9135\nBIND_ADDRESS=[::1]\nUNKNOWN=keep\n'
        (self.repo / '.env').write_text(original)
        result = self.run_script('install')
        self.assert_success(result)
        self.assertEqual(self.docker_command('up')[0]['bind'], '::1')
        self.assertIn('BIND_ADDRESS=::1\n', (self.repo / '.env').read_text())
        self.assertEqual((self.repo / '.envbackup').read_text(), original)
        self.assertIn('http://[::1]:9135', result.stdout)

    def test_direct_mode_is_saved_only_after_healthy_startup(self):
        original = 'DEPLOY_MODE=traefik\nPORT=9090\nBIND_ADDRESS=127.0.0.1\nTRAEFIK_NETWORK=edge\nSITE_DOMAIN=study.example.com\nNOTE=keep\n'
        (self.repo / '.env').write_text(original)
        result = self.run_script('install', '--mode', 'direct', '--port', '9090', '--bind', '0.0.0.0')
        self.assert_success(result)
        saved = (self.repo / '.env').read_text()
        self.assertIn('DEPLOY_MODE=direct\n', saved)
        self.assertIn('BIND_ADDRESS=0.0.0.0\n', saved)
        self.assertIn('TRAEFIK_NETWORK=edge\nSITE_DOMAIN=study.example.com\nNOTE=keep\n', saved)
        self.assertEqual((self.repo / '.envbackup').read_text(), original)
        self.assertNotIn(str(self.repo / 'compose.traefik.yaml'), self.docker_command('up')[0]['args'])

    def test_direct_mode_failure_or_dirty_actual_pull_does_not_change_settings(self):
        original = 'DEPLOY_MODE=traefik\nPORT=9090\nBIND_ADDRESS=127.0.0.1\nNOTE=keep\n'
        for mock in ({'MOCK_HEALTH_FAIL': 1}, {'MOCK_BUILD_FAIL': 1}, {'MOCK_DIRTY': ' M local.txt\n'}):
            with self.subTest(mock=mock):
                for marker in ('.pulled', '.started', 'calls.jsonl'):
                    (self.repo / marker).unlink(missing_ok=True)
                (self.repo / 'VERSION').write_text('2.0.0\n')
                (self.repo / '.env').write_text(original)
                result = self.run_script('install', '--pull', '--mode', 'direct', '--port', 'auto', '--bind', '0.0.0.0', **mock)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual((self.repo / '.env').read_text(), original)
                self.assertFalse((self.repo / '.envbackup').exists())

    def test_explicit_traefik_mode_persists_without_publishing_host_port(self):
        original = 'DEPLOY_MODE=direct\nTRAEFIK_NETWORK=edge\nSITE_DOMAIN=study.example.com\nPORT=9090\n'
        (self.repo / '.env').write_text(original)
        result = self.run_script('install', '--mode', 'traefik')
        self.assert_success(result)
        self.assertIn('DEPLOY_MODE=traefik\n', (self.repo / '.env').read_text())
        self.assertEqual((self.repo / '.envbackup').read_text(), original)
        self.assertEqual(self.docker_command('port'), [])

    def test_patch_forwards_bind_and_port(self):
        result = self.run_script('--port', '9136', '--bind', '0.0.0.0', script='patch.sh')
        self.assert_success(result)
        self.assertEqual(self.docker_command('up')[0]['port'], '9136')
        self.assertEqual(self.docker_command('up')[0]['bind'], '0.0.0.0')

    def test_logs_export_all_retained_scoped_private(self):
        (self.repo / '.env').write_text('PORT=9136\nBIND_ADDRESS=127.0.0.1\nSECRET=do-not-dump\n')
        result = self.run_script('logs-export', MOCK_INSTALLED=1)
        self.assert_success(result)
        files = list((self.repo / '.logs').glob('itil-atlas-*.log'))
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].stat().st_mode & 0o777, 0o600)
        log = files[0].read_text()
        self.assertIn('retained log entry', log)
        self.assertNotIn('do-not-dump', log)
        self.assertIn(str(files[0]), result.stdout)
        calls = self.docker_command('logs')
        self.assertEqual(calls[0]['args'][-4:], ['logs', '--no-color', '--timestamps', 'atlas'])
        self.assertNotIn('--tail', calls[0]['args'])
        self.assertNotIn('--follow', calls[0]['args'])
        self.assertEqual(self.docker_command('config'), [])
        self.assertTrue(all('--format' in c['args'] for c in self.calls() if c['args'][:1] == ['inspect']))

    def test_logs_export_custom_output_no_overwrite_or_symlinks(self):
        file = self.repo / 'diagnostic.log'
        result = self.run_script('logs-export', '--output', str(file))
        self.assert_success(result)
        original = file.read_bytes()
        result = self.run_script('logs-export', '--output', str(file))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(file.read_bytes(), original)
        os.symlink(file, self.repo / 'link.log')
        self.assertNotEqual(self.run_script('logs-export', '--output', 'link.log').returncode, 0)
        os.symlink(self.repo, self.repo / 'linked-dir')
        self.assertNotEqual(self.run_script('logs-export', '--output', 'linked-dir/new.log').returncode, 0)

    @unittest.skipUnless(hasattr(os, 'openpty'), 'POSIX terminal required')
    def test_guided_public_auto_and_explicit_no_duplicate_prompt(self):
        for args, input_bytes, prompts in [(('install',), b'public\nauto\n', True),
                  (('install', '--bind', '127.0.0.1', '--port', '9137'), b'', False)]:
            master, slave = os.openpty()
            try:
                proc = subprocess.Popen(['/bin/bash', str(self.repo / 'scripts/deploy.sh'), *args],
                                        cwd=self.repo, env=self.env, stdin=slave,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                os.close(slave)
                if input_bytes: os.write(master, input_bytes)
                output, _ = proc.communicate(timeout=15)
                self.assertEqual(proc.returncode, 0, output)
                self.assertEqual('Deployment access:' in output, prompts)
                self.assertEqual('Host port (' in output, prompts)
            finally:
                os.close(master)

    def test_traefik_no_host_port_and_conditional_overlays(self):
        content = ('DEPLOY_MODE=traefik\nTRAEFIK_NETWORK=edge\nSITE_DOMAIN=study.example.com\n'
                   'TRAEFIK_REDIRECT_HTTP=true\nTRAEFIK_CERT_RESOLVER=letsencrypt\nPORT=0\n')
        (self.repo / '.env').write_text(content)
        result = self.run_script('install')
        self.assert_success(result)
        self.assertEqual((self.repo / '.env').read_text(), content)
        self.assertIn('https://study.example.com', result.stdout)
        self.assertEqual(self.docker_command('port'), [])
        up = self.docker_command('up')[0]['args']
        for overlay in ('compose.traefik.yaml', 'compose.traefik-http.yaml', 'compose.traefik-cert.yaml'):
            self.assertIn(str(self.repo / overlay), up)
        self.assertNotEqual(self.run_script('install', '--port', 'auto').returncode, 0)
        result = self.run_script('install', MOCK_NETWORK_FAIL=1)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('No network is created automatically', result.stdout)


if __name__ == '__main__':
    unittest.main()
