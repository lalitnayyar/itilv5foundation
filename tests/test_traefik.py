"""Existing-proxy integration tests; Docker mocks and terminal-driven wizard.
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
FAKE_DOCKER = r'''#!/usr/bin/env python3
# Prepared for Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
import json, os, pathlib, sys
args = sys.argv[1:]
root = pathlib.Path(os.environ['MOCK_ROOT'])
with (root / 'calls.jsonl').open('a') as stream:
    stream.write(json.dumps(args) + '\n')
if args == ['info']:
    if os.environ.get('MOCK_DOCKER_FAIL'): sys.exit(1)
elif args[:2] == ['network', 'ls']:
    print('proxy-net\nbridge')
elif args[:2] == ['network', 'inspect']:
    if args[2] not in ('proxy-net', 'bridge'): sys.exit(1)
elif args[:1] == ['ps']:
    if os.environ.get('MOCK_INSTALLED'): print('abcdef123456')
elif args[:1] == ['inspect']:
    fmt = args[args.index('--format') + 1]
    if '.HostConfig.PortBindings' in fmt:
        print('/itilv5foundation-atlas-1 | state=running | health=healthy | host_port_bindings={} | connected_networks=proxy-net')
    elif 'traefik.enable' in fmt: print('true')
    elif 'traefik.docker.network' in fmt: print('proxy-net')
    elif 'server.port' in fmt: print('8080')
    elif '.rule' in fmt: print('Host(`study.example.com`)')
    else: print('')
else:
    print('Forbidden/unexpected Docker mutation: ' + repr(args), file=sys.stderr)
    sys.exit(91)
'''


class TraefikTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='atlas-traefik-test-')
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        (self.repo / 'scripts').mkdir()
        shutil.copy2(ROOT / 'scripts' / 'traefik.sh', self.repo / 'scripts' / 'traefik.sh')
        self.bin = self.repo / 'bin'
        self.bin.mkdir()
        docker = self.bin / 'docker'
        docker.write_text(FAKE_DOCKER)
        docker.chmod(0o755)
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ['PATH'], MOCK_ROOT=str(self.repo))
        for key in ('MOCK_DOCKER_FAIL', 'MOCK_INSTALLED'):
            self.env.pop(key, None)

    def run_script(self, *args, **mock):
        return subprocess.run(['bash', str(self.repo / 'scripts' / 'traefik.sh'), *args],
                              cwd=self.repo, env=dict(self.env, **mock), text=True, input='',
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)

    def terminal(self, answers, command='configure'):
        master, slave = os.openpty()
        try:
            process = subprocess.Popen(['bash', str(self.repo / 'scripts' / 'traefik.sh'), command],
                                       cwd=self.repo, env=self.env, stdin=slave,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            os.close(slave)
            slave = None
            os.write(master, ('\n'.join(answers) + '\n').encode())
            output, _ = process.communicate(timeout=15)
            return process.returncode, output
        finally:
            if slave is not None:
                os.close(slave)
            os.close(master)

    def calls(self):
        path = self.repo / 'calls.jsonl'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def test_syntax_help_and_arguments_do_not_need_docker(self):
        result = subprocess.run(['bash', '-n', str(ROOT / 'scripts' / 'traefik.sh')], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.run_script('--help').returncode, 0)
        self.assertNotEqual(self.run_script('configure', '--yes').returncode, 0)
        self.assertNotEqual(self.run_script('nope').returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_nonterminal_configure_and_disable_are_refused(self):
        self.assertNotEqual(self.run_script('configure').returncode, 0)
        self.assertNotEqual(self.run_script('disable').returncode, 0)
        self.assertFalse((self.repo / '.env').exists())
        self.assertEqual(self.calls(), [])

    def test_disable_yes_updates_only_mode_never_docker(self):
        existing = '# keep\nSECRET=do-not-display\nDEPLOY_MODE=traefik\nSITE_DOMAIN=study.example.com\n'
        (self.repo / '.env').write_text(existing)
        result = self.run_script('disable', '--yes')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual((self.repo / '.env').read_text(), existing.replace('DEPLOY_MODE=traefik\n', '') + 'DEPLOY_MODE=direct\n')
        self.assertEqual((self.repo / '.env').stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.calls(), [])

    def test_symlink_env_refused(self):
        target = self.repo / 'private'
        target.write_text('DEPLOY_MODE=traefik\n')
        (self.repo / '.env').symlink_to(target)
        self.assertNotEqual(self.run_script('disable', '--yes').returncode, 0)
        self.assertEqual(target.read_text(), 'DEPLOY_MODE=traefik\n')

    @unittest.skipUnless(hasattr(os, 'openpty'), 'POSIX terminal required')
    def test_wizard_default_certificate_and_review_save(self):
        existing = '# preserve\nSECRET=$(touch NEVER)\nPORT=9000\nSITE_DOMAIN=old.example.com\n'
        (self.repo / '.env').write_text(existing)
        code, output = self.terminal(['study.example.com', 'proxy-net', '', '', 'no', 'save'])
        self.assertEqual(code, 0, output)
        content = (self.repo / '.env').read_text()
        for line in ('DEPLOY_MODE=traefik', 'SITE_DOMAIN=study.example.com', 'TRAEFIK_NETWORK=proxy-net',
                     'TRAEFIK_HTTPS_ENTRYPOINT=websecure', 'TRAEFIK_HTTP_ENTRYPOINT=web',
                     'TRAEFIK_CERT_RESOLVER=', 'TRAEFIK_REDIRECT_HTTP=false', 'SECRET=$(touch NEVER)', 'PORT=9000'):
            self.assertIn(line + '\n', content)
        self.assertNotIn('old.example.com', content)
        self.assertIn('No app authentication', output)
        self.assertIn('no host-published ports', output)
        self.assertFalse((self.repo / 'NEVER').exists())
        self.assertEqual((self.repo / '.env').stat().st_mode & 0o777, 0o600)
        self.assertTrue(all(call[0] in ('info', 'network') for call in self.calls()))

    @unittest.skipUnless(hasattr(os, 'openpty'), 'POSIX terminal required')
    def test_wizard_named_resolver_redirect_and_back(self):
        code, output = self.terminal(['study.example.com', 'proxy-net', 'websecure', 'existing-acme',
                                      'yes', 'web', 'back', 'http', 'save'])
        self.assertEqual(code, 0, output)
        content = (self.repo / '.env').read_text()
        self.assertIn('TRAEFIK_CERT_RESOLVER=existing-acme\n', content)
        self.assertIn('TRAEFIK_REDIRECT_HTTP=true\n', content)
        self.assertIn('TRAEFIK_HTTP_ENTRYPOINT=http\n', content)
        self.assertGreaterEqual(output.count('Review'), 2)

    @unittest.skipUnless(hasattr(os, 'openpty'), 'POSIX terminal required')
    def test_cancel_at_each_prompt_preserves_original(self):
        original = 'SECRET=retain\nDEPLOY_MODE=direct\n'
        answers = ['study.example.com', 'proxy-net', 'websecure', 'existing-acme', 'yes', 'web']
        for step in range(len(answers) + 1):
            with self.subTest(step=step):
                (self.repo / '.env').write_text(original)
                code, output = self.terminal(answers[:step] + ['cancel'])
                self.assertEqual(code, 2, output)
                self.assertEqual((self.repo / '.env').read_text(), original)
                self.assertEqual(list(self.repo.glob('.env-edit-*')), [])

    @unittest.skipUnless(hasattr(os, 'openpty'), 'POSIX terminal required')
    def test_malicious_domain_network_and_resolver_rejected(self):
        code, output = self.terminal(['$(touch OWNED)', 'study.example.com', 'proxy-net;touch OWNED',
                                      'proxy-net', 'websecure', '`touch OWNED`', '', 'no', 'cancel'])
        self.assertEqual(code, 2, output)
        self.assertIn('Invalid FQDN', output)
        self.assertIn('Invalid resolver', output)
        self.assertFalse((self.repo / 'OWNED').exists())
        self.assertFalse((self.repo / '.env').exists())
        self.assertFalse(any(';' in ' '.join(call) for call in self.calls()))

    @unittest.skipUnless(hasattr(os, 'openpty'), 'POSIX terminal required')
    def test_disable_terminal_confirmation_is_exact_and_cancel_safe(self):
        (self.repo / '.env').write_text('DEPLOY_MODE=traefik\n')
        code, output = self.terminal(['yes'], command='disable')
        self.assertEqual(code, 2, output)
        self.assertEqual((self.repo / '.env').read_text(), 'DEPLOY_MODE=traefik\n')
        code, output = self.terminal(['disable'], command='disable')
        self.assertEqual(code, 0, output)
        self.assertEqual((self.repo / '.env').read_text(), 'DEPLOY_MODE=direct\n')
        self.assertEqual(self.calls(), [])

    def test_diagnostics_redact_env_and_scope_docker_to_atlas(self):
        (self.repo / '.env').write_text('DEPLOY_MODE=traefik\nSITE_DOMAIN=study.example.com\nTRAEFIK_NETWORK=proxy-net\nSECRET=very-secret\nTRAEFIK_CERT_RESOLVER=$(touch OWNED)\n')
        result = self.run_script('diagnostics', MOCK_INSTALLED='1')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn('very-secret', result.stdout)
        self.assertNotIn('touch OWNED', result.stdout)
        self.assertIn('<invalid/redacted>', result.stdout)
        self.assertIn('host_port_bindings={}', result.stdout)
        self.assertIn('connected_networks=proxy-net', result.stdout)
        self.assertIn('NOT verified', result.stdout)
        ps = next(call for call in self.calls() if call[0] == 'ps')
        self.assertIn('label=com.docker.compose.project=itilv5foundation', ps)
        self.assertIn('label=com.docker.compose.service=atlas', ps)
        self.assertTrue(all(call[0] in ('info', 'network', 'ps', 'inspect') for call in self.calls()))

    def test_unavailable_docker_diagnostics_do_not_claim_success(self):
        result = self.run_script('status', MOCK_DOCKER_FAIL='1')
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn('not verified', result.stdout)

    def test_overlay_contract_static(self):
        https = (ROOT / 'compose.traefik.yaml').read_text()
        http = (ROOT / 'compose.traefik-http.yaml').read_text()
        cert = (ROOT / 'compose.traefik-cert.yaml').read_text()
        self.assertIn('ports: !reset []', https)
        self.assertIn('external: true', https)
        self.assertNotIn('certresolver', https)
        self.assertNotIn('.tls', http)
        self.assertIn('${TRAEFIK_CERT_RESOLVER:?', cert)
        for content in (https, http, cert):
            self.assertIn('Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.', content)

    def test_real_compose_config_without_daemon(self):
        docker = shutil.which('docker')
        if not docker:
            self.skipTest('Real Docker CLI unavailable')
        version = subprocess.run([docker, 'compose', 'version'], capture_output=True, text=True)
        if version.returncode:
            self.skipTest('Real Compose plugin unavailable')
        env = dict(os.environ, SITE_DOMAIN='study.example.com', TRAEFIK_NETWORK='proxy-net',
                   TRAEFIK_HTTPS_ENTRYPOINT='websecure', TRAEFIK_HTTP_ENTRYPOINT='web')
        env.pop('TRAEFIK_CERT_RESOLVER', None)
        base = [docker, 'compose', '--project-directory', str(ROOT), '-f', str(ROOT / 'compose.yaml'),
                '-f', str(ROOT / 'compose.traefik.yaml')]
        for redirect in (False, True):
            command = base + (['-f', str(ROOT / 'compose.traefik-http.yaml')] if redirect else [])
            result = subprocess.run(command + ['config', '--format', 'json'], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            model = json.loads(result.stdout)
            app = model['services']['atlas']
            self.assertFalse(app.get('ports'))
            self.assertTrue(model['networks']['itil-traefik']['external'])
            labels = app['labels']
            self.assertEqual(labels['traefik.http.services.itil-atlas.loadbalancer.server.port'], '8080')
            self.assertNotIn('traefik.http.routers.itil-atlas-https.tls.certresolver', labels)
            self.assertEqual('traefik.http.routers.itil-atlas-http.rule' in labels, redirect)
        cert_command = base + ['-f', str(ROOT / 'compose.traefik-cert.yaml'), 'config', '--format', 'json']
        result = subprocess.run(cert_command, env=dict(env, TRAEFIK_CERT_RESOLVER='existing-acme'), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['services']['atlas']['labels']['traefik.http.routers.itil-atlas-https.tls.certresolver'], 'existing-acme')
        result = subprocess.run(cert_command, env=dict(env, TRAEFIK_CERT_RESOLVER=''), capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0, result.stdout)


if __name__ == '__main__':
    unittest.main()
