"""NetworkManager adapter and single-use approval loop. No secret reads."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parent
HOME = Path.home() / '.config' / 'lapis-hotspot'
CONFIG = HOME / 'settings.json'
ERRORS = (ValueError, OSError, sp.SubprocessError, KeyError, TypeError)


def nm(*args):
    return sp.check_output(['nmcli', '-t', '-e', 'no', *args], text=True,
                           env=dict(os.environ, LC_ALL='C'), timeout=40,
                           stderr=sp.DEVNULL).rstrip(chr(10))


def profiles():
    for row in nm('-f', 'UUID,TYPE,AUTOCONNECT', 'con', 'show').splitlines():
        uid, kind, auto = row.split(':')
        if kind == '802-11-wireless':
            yield uid, auto, nm('-g', '802-11-wireless.ssid', 'con', 'show', 'uuid', uid)


def load():
    data = json.loads(CONFIG.read_text())
    if str(uuid.UUID(data['id'])) != data['id'] or not valid_name(data['ssid']):
        raise ValueError('Invalid settings')
    return data


def valid_name(name):
    return isinstance(name, str) and name.isprintable() and name == name.strip() and 0 < len(name.encode()) <= 32


def safe(data):
    matches = [(uid, auto) for uid, auto, name in profiles() if name == data['ssid']]
    if matches != [(data['id'], 'no')]:
        return False
    fields = 'connection.metered,802-11-wireless-security.key-mgmt'
    return nm('-g', fields, 'con', 'show', 'uuid', data['id']).splitlines() == ['yes', 'wpa-psk']


def state(data):
    rows = [row.split(':', 3) for row in nm('-f', 'DEVICE,TYPE,STATE,CON-UUID', 'dev').splitlines()]
    wifi = [row for row in rows if row[1] == 'wifi']
    if len(wifi) != 1:
        return 'wait', ''
    dev, _, status, uid = wifi[0]
    if status == 'connected':
        return ('phone' if uid == data['id'] else 'regular'), dev
    if status == 'disconnected' and not any(k == 'ethernet' and s.startswith('connected') for _, k, s, _ in rows):
        return 'offline', dev
    return 'wait', dev


def visible(dev, scan=False):
    return set(nm('-g', 'SSID', 'dev', 'wifi', 'list', 'ifname', dev,
                  '--rescan', 'yes' if scan else 'no').splitlines())


def screen_ready():
    state_text = sp.check_output(['busctl', 'call', 'ai.pamir.Lapis1',
        '/ai/pamir/Lapis1/AppWindowManager', 'ai.pamir.Lapis1.AppWindowManager',
        'GetPresentationState'], text=True, timeout=4)
    return state_text.split()[2:3] == ['"window"']


def prompt(data, initial, retry):
    if not screen_ready():
        return None
    args = [sys.executable, str(ROOT / 'prompt.py')] + (['--retry'] if retry else [])
    with sp.Popen(args) as child:
        try:
            while child.poll() is None:
                if state(data) != initial:
                    return None
                time.sleep(1)
            return {0: True, 10: False}.get(child.returncode)
        finally:
            if child.poll() is None:
                child.terminate()


def request(data):
    initial = state(data)
    if initial[0] != 'offline' or not safe(data):
        return False
    for retry in (False, True):
        approval = prompt(data, initial, retry)
        if approval is not True:
            return approval
        if load() != data or not safe(data) or state(data) != initial:
            return False
        try:
            nm('-w', '25', 'con', 'up', 'uuid', data['id'], 'ifname', initial[1])
            return True
        except sp.SubprocessError:
            print('Connection failed. No automatic retry.', flush=True)
            if state(data) != initial:
                break
    return False


def candidate(data, dev):
    name = data.get('return_to')
    if not name or name == data['ssid'] or name not in visible(dev, True):
        return None
    ids = [uid for uid, auto, ssid in profiles() if ssid == name and auto == 'yes' and uid != data['id']]
    return ids[0] if len(ids) == 1 and ids[0] == data.get('return_id') else None


def watch():
    since = previous = None
    asked = False
    scan = 0
    while True:
        try:
            data = load()
            mode, dev = state(data)
            now = time.monotonic()
            if mode in ('regular', 'phone'):
                asked = False
            if mode != 'offline':
                since = None
            elif not asked:
                if since is None:
                    since = now
                if now - since >= 15:
                    # Only a definite outcome consumes this outage's prompt.
                    asked = request(data) is not None
                    since = None
            if mode != 'phone':
                previous = None
            elif now >= scan and data.get('return_to'):
                scan = now + 45
                target = candidate(data, dev)
                if target and target == previous and load() == data and safe(data) and state(data) == ('phone', dev):
                    previous = None
                    nm('-w', '25', 'con', 'up', 'uuid', target, 'ifname', dev)
                else:
                    previous = target
        except ERRORS:
            previous = since = None
            print('Check settings or NetworkManager. No approval retained.', flush=True)
        time.sleep(5)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['watch', 'status', 'practice', 'setup', 'panel'])
    mode = parser.parse_args().mode
    if mode == 'status':
        data = load()
        print('Connection:', state(data)[0], '| Manual metered profile:', safe(data))
        return
    if mode == 'practice':
        sp.run([sys.executable, str(ROOT / 'prompt.py'), '--preview'], check=True)
        return
    if mode == 'panel':
        from panel import serve
        serve()
        return
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (HOME / 'active.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if mode == 'setup':
            from configure import setup
            setup()
        else:
            watch()


if __name__ == '__main__':
    try:
        main()
    except BlockingIOError:
        sys.exit('Stop the existing watcher before setup or starting another copy.')
    except ERRORS:
        sys.exit('Check setup, permissions and NetworkManager. No secrets logged.')
