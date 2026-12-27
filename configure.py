"""Interactive enrollment via NetworkManager's system bus, never command arguments."""
import asyncio
import getpass
import os
import sys
import uuid
import json
from pathlib import Path
from hotspot import CONFIG, HOME, profiles, valid_name, safe

sys.path.insert(0, str(Path(__file__).resolve().parent / 'vendor'))
from dbus_fast import BusType, Variant as V
from dbus_fast.aio import MessageBus


def settings(data, key):
    return {
        'connection': {'id': V('s', 'Lapis iPhone backup'), 'uuid': V('s', data['id']),
                       'type': V('s', '802-11-wireless'), 'autoconnect': V('b', False),
                       'metered': V('u', 1), 'permissions': V('as', ['user:' + getpass.getuser() + ':'])},
        '802-11-wireless': {'ssid': V('ay', data['ssid'].encode()), 'mode': V('s', 'infrastructure')},
        '802-11-wireless-security': {'key-mgmt': V('s', 'wpa-psk'), 'psk': V('s', key)},
        'ipv4': {'method': V('s', 'auto')}, 'ipv6': {'method': V('s', 'auto')},
    }


async def add(data, key):
    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
    try:
        service = 'org.freedesktop.NetworkManager'
        path = '/org/freedesktop/NetworkManager/Settings'
        obj = bus.get_proxy_object(service, path, await bus.introspect(service, path))
        await obj.get_interface(service + '.Settings').call_add_connection(settings(data, key))
    finally:
        bus.disconnect()


def setup():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit('Use a private interactive terminal.')
    name = input('Exact iPhone hotspot name: ')
    if not valid_name(name):
        sys.exit('Use a printable Wi-Fi name of 1 to 32 bytes with no outer spaces.')
    saved = list(profiles())
    ids = [uid for uid, _, ssid in saved if ssid == name]
    if len(ids) > 1:
        sys.exit('Duplicate profiles. Resolve duplicates in Wi-Fi settings first.')
    data = {'ssid': name, 'id': ids[0] if ids else str(uuid.uuid4())}
    if ids and not safe(data):
        sys.exit('Existing profile must be WPA-PSK, metered, and auto-connect off. Nothing changed.')
    if ids and input('Use existing manual profile without changing it? [y/N] ') != 'y':
        return
    home = input('Optional trusted Wi-Fi name for automatic return (Enter disables): ')
    if home:
        if home == name or len([u for u, a, s in saved if s == home and a == 'yes']) != 1:
            sys.exit('Choose one distinct saved auto-connect network.')
        data['return_to'] = home
        data['return_id'] = next(u for u, a, s in saved if s == home and a == 'yes')
    if not ids:
        import warnings
        warnings.simplefilter('error', getpass.GetPassWarning)
        key = getpass.getpass('Hotspot password (hidden): ')
        if not (key.isascii() and key.isprintable() and 8 <= len(key) <= 63):
            sys.exit('Expected 8 to 63 printable ASCII characters.')
        if key != getpass.getpass('Repeat password: '):
            sys.exit('Passwords differ. Nothing saved.')
        try:
            asyncio.run(add(data, key))
        except Exception:
            sys.exit('NetworkManager did not confirm setup. Check permissions and saved profiles.')
    if not safe(data):
        sys.exit('Profile check failed. Check saved networks before retrying.')
    import tempfile
    with tempfile.NamedTemporaryFile('w', dir=HOME, delete=False) as f:
        json.dump(data, f)
    os.replace(f.name, CONFIG)
    print('Saved. No connection attempted. Use practice to test controls.')
