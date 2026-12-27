import asyncio
from functools import lru_cache
import socket
import struct

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent / 'vendor'))
from dbus_fast import BusType
from dbus_fast.aio import MessageBus

SERVICE = "ai.pamir.Lapis1"
INTERFACE = f"{SERVICE}.AppWindowManager"
PATH = "/ai/pamir/Lapis1/AppWindowManager"
HEADER = struct.Struct("<4sHHHHIIIQQQII")

CLIENT_FRAME, VISIBILITY, REQUEST, PRESENTED = 1, 2, 3, 4
DROPPED, CLOSING, INPUT = 5, 6, 8
FULL_FRAME, LEAVES_BACK, TAKES_INPUT = 1, 4, 8
STRIDE, HEIGHT = 50, 240
import ctypes as c


class Menu:
    def __init__(self):
        self.connect = False
        self.pressed = None

    def handle(self, code):
        if code & 256:
            self.pressed = None
        elif code in (5, 6, 7, 8):
            self.connect = code in (5, 7)
            self.pressed = None
        elif code in (1, 3):
            self.pressed = code
        elif code in (2, 4):
            valid = self.pressed == code - 1
            self.pressed = None
            if valid:
                return self.connect


@lru_cache(maxsize=16)
def render(test, connect=False, result=None, retry=False):
    lib = c.CDLL('libcairo.so.2')
    ptr, double = c.c_void_p, c.c_double
    def call(name, result, *args):
        f = getattr(lib, 'cairo_' + name)
        f.restype = result
        return f(*args)
    buf = (c.c_ubyte * (400*240))()
    surface = ptr(call('image_surface_create_for_data', ptr, buf, 2, 400, 240, 400))
    ctx = ptr(call('create', ptr, surface))
    def draw(name, *args):
        call(name, None, ctx, *args)
    def ink(v):
        draw('set_source_rgba', double(0), double(0), double(0), double(v))
    def label(x, y, size, message, bold=0):
        draw('select_font_face', b'Liberation Sans', 0, bold)
        draw('set_font_size', double(size))
        draw('move_to', double(x), double(y))
        draw('show_text', message.encode())
    draw('set_operator', 1)
    ink(1)
    heading = 'PRACTICE   /   WI-FI UNCHANGED' if test else ('CONNECTION FAILED' if retry else 'WI-FI DISCONNECTED')
    label(16, 26, 16, heading, 1)
    if result is not None:
        label(16, 96, 30, ('Connect once' if test else 'Connecting...') if result else 'Not now', 1)
        label(16, 137, 20, 'Practice complete' if test else ('Trying your iPhone' if result else 'Staying off cellular data'))
    else:
        label(16, 61, 27, 'Try the hotspot again?' if retry else 'Use iPhone hotspot?', 1)
        label(16, 88, 18, 'Saved iPhone   /   Uses cellular data')
        label(16, 113, 17, 'Turn on Allow Others to Join on iPhone.')
        for x, selected, title in [(16,connect,'Connect once'),(205,not connect,'Not now')]:
            ink(1)
            draw('rectangle', *map(double, (x,127,178,45)))
            draw('fill' if selected else 'stroke')
            ink(not selected)
            label(x + (24 if x==16 else 49), 156, 20, title, 1)
        ink(1)
        label(16, 201, 18, 'Swipe to choose   /   Click pad or Select', 1)
    call('surface_flush', None, surface)
    call('destroy', None, ctx)
    call('surface_destroy', None, surface)
    return bytes(sum((buf[i+j] >= 128) << (7-j) for j in range(8)) for i in range(0,len(buf),8))


async def main(test):
    menu = Menu()
    result = current = None
    retry = '--retry' in sys.argv
    shown = False
    sent = {}
    displayed = None
    frame_flags, frame_sequence = FULL_FRAME, 0
    pending, dirty = None, True
    client, daemon = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with client, daemon:
        client.setblocking(False)
        bus = await MessageBus(bus_type=BusType.SYSTEM, negotiate_unix_fd=True).connect()
        try:
            proxy = bus.get_proxy_object(SERVICE, PATH, await bus.introspect(SERVICE, PATH))
            manager = proxy.get_interface(INTERFACE)
            get_input = getattr(manager, "call_get_input_capabilities", None)
            capabilities = await get_input() if get_input else 0
            if capabilities & 3 != 3:
                raise RuntimeError('Missing input capabilities')
            frame_flags |= 2 | TAKES_INPUT
            await manager.call_create_window('iPhone backup', 'wifiSlash', daemon.fileno())
            daemon.close()

            loop = asyncio.get_running_loop()
            async def present(grant):
                nonlocal frame_sequence
                window, generation, visibility, token = grant
                frame_sequence += 1
                pixels = render(test, menu.connect, result, retry)
                sent[frame_sequence] = (menu.connect, result)
                header = HEADER.pack(b'LPFW', 1, CLIENT_FRAME, HEADER.size, frame_flags,
                                     window, generation, visibility, frame_sequence, token,
                                     0, len(pixels), 0)
                await loop.sock_sendall(client, header + pixels)

            parked = False
            while True:
                # Keep the offline window available. Expire a pending choice,
                # not the window. Hidden windows never retain approval.
                try:
                    packet = await asyncio.wait_for(loop.sock_recv(client, HEADER.size + 1),
                                                    None if parked else (25 if shown else 15))
                except asyncio.TimeoutError:
                    if not shown or result is not None:
                        return None
                    if not menu.connect and menu.pressed is None:
                        continue
                    menu = Menu()
                    displayed = None
                    dirty = True
                    if pending:
                        await present(pending)
                        pending, dirty = None, False
                    continue
                if not packet:
                    return None
                if len(packet) != HEADER.size:
                    raise ValueError("Unexpected control packet size")
                magic, version, kind, size, flags, window, generation, visibility, sequence, token, _, payload, reserved = HEADER.unpack(packet)
                if (magic, version, size, payload, reserved) != (b"LPFW", 1, HEADER.size, 0, 0):
                    raise ValueError("Unexpected control packet header")

                identity = (window, generation, visibility, token)
                if kind == VISIBILITY:
                    print('Visibility', flags, flush=True)
                    if not flags & 1:
                        # Home/switcher: keep the app available but invalidate input.
                        # System scenes and suspend: retry only once the OS is ready.
                        if flags >> 8 in (3, 4, 5):
                            return None
                    parked = not bool(flags & 1)
                    result = displayed = None
                    sent.clear()
                    pending, dirty, shown = None, True, False
                    menu = Menu()
                    current = identity if flags & 1 else None
                elif kind == PRESENTED and identity == current:
                    shown = True
                    displayed = sent.pop(sequence, None)
                    print('Displayed', displayed, flush=True)
                    if displayed is not None and displayed[1] is not None:
                        if test:
                            await asyncio.sleep(1.5)
                        return result
                elif kind == REQUEST and identity == current:
                    pending = identity
                elif kind == DROPPED:
                    sent.pop(sequence, None)
                    dirty = True
                elif kind == CLOSING:
                    return False
                elif kind in (7, INPUT):

                    if identity != current or not shown:
                        continue
                    if kind == 7:
                        return False
                    if flags in (1, 3) and displayed != (menu.connect, None):
                        continue
                    if not shown or identity != current or result is not None:
                        continue
                    before = menu.connect
                    decision = menu.handle(flags)
                    if decision is not None and displayed == (menu.connect, None):
                        result = decision
                        dirty = True
                    if menu.connect != before:
                        dirty = True

                if pending and dirty:
                    await present(pending)
                    pending, dirty = None, False
        finally:
            bus.disconnect()


if __name__ == '__main__':
    test = '--preview' in sys.argv
    try:
        approved = asyncio.run(asyncio.wait_for(main(test), 60 if test else None))
    except asyncio.TimeoutError:
        approved = None
    if test:
        sys.exit(0)
    # Reserve a distinct code for explicit dismissal. Exceptions never approve.
    sys.exit(0 if approved is True else 10 if approved is False else 20)
