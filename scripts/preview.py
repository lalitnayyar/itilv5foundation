#!/usr/bin/env python3
"""Temporary development preview; not a permanent service or health monitor.

Author: Lalit Nayyar; lalitnayyar@gmail.com; +971508320336; +919595353336.
Personal learning/revision resource, not an official PeopleCert publication.
"""
import argparse
import datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import os
from pathlib import Path
import signal
import socket
import sys
import tempfile


def port_value(value):
    if value == 'auto':
        return 0
    if not value.isascii() or not value.isdigit() or len(value) > 5 or not 0 <= int(value) <= 65535:
        raise argparse.ArgumentTypeError('Port must be auto or 0-65535 (0 = auto)')
    return int(value)


def bind_value(value):
    try:
        if '%' in value:
            raise ValueError('Zone identifiers are unsupported')
        return str(ipaddress.ip_address(value))
    except ValueError:
        raise argparse.ArgumentTypeError('Bind must be an IPv4/IPv6 literal') from None


def record(path, url, state):
    """Refuse linked ancestors/targets, then atomically save a private URL record."""
    path = Path(os.path.abspath(path))
    for current in (path, *path.parents):
        if current.is_symlink():
            raise ValueError('Symbolic links refused for development status')
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.parent.is_dir() or (path.exists() and not path.is_file()):
        raise ValueError('Development status must be a regular file')
    path.parent.chmod(0o700)
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    fd, temporary = tempfile.mkstemp(prefix='.development-status-', dir=path.parent)
    try:
        os.chmod(temporary, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write('Development URL: ' + url + '\n')
            stream.write('Recorded state: ' + state + ' (cached; not current health)\n')
            stream.write('Recorded UTC: ' + stamp + '\n')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def serve(port, bind, directory, status_file):
    address = ipaddress.ip_address(bind)
    server_class = ThreadingHTTPServer
    if address.version == 6:
        class IPv6Server(ThreadingHTTPServer):
            address_family = socket.AF_INET6
        server_class = IPv6Server
    handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
    # The OS chooses a free port while binding this very server: no probing race.
    with server_class((bind, port), handler) as server:
        actual_port = server.server_address[1]
        host = ('::1' if address.version == 6 else '127.0.0.1') if address.is_unspecified else bind
        if ':' in host:
            host = '[' + host + ']'
        url = 'http://' + host + ':' + str(actual_port) + '/'
        record(status_file, url, 'serving when recorded')
        print('Temporary development URL: ' + url, flush=True)
        print('Bound address: ' + bind + ':' + str(actual_port), flush=True)
        print('URL record: ' + str(status_file) + ' (cached; not a health check)', flush=True)
        if not address.is_loopback:
            print('WARNING: public/non-loopback bind exposes an unauthenticated app; use firewall, HTTPS and access controls.', flush=True)
        print('Ctrl-C stops this temporary server and returns to the menu.', flush=True)
        try:
            server.serve_forever(poll_interval=0.2)
        except KeyboardInterrupt:
            return 130
        finally:
            record(status_file, url, 'stopped')
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=port_value, default=0)
    parser.add_argument('--bind', type=bind_value, default='127.0.0.1')
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--status-file', type=Path, required=True)
    args = parser.parse_args(argv)
    if not args.directory.is_dir():
        parser.error('Preview directory does not exist; build first')
    def interrupt(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupt)
    try:
        return serve(args.port, args.bind, args.directory, args.status_file)
    except (OSError, ValueError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
