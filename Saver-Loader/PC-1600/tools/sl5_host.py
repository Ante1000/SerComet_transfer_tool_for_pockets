#!/usr/bin/env python3
"""Host side of the PC-1600 Saver/Loader V5.0 (9600 bps 8N1, 3 ms of silence after every program line): sends a program image to the PC-1600
(LOAD: CALL &ED00 first) or receives one (SAVE: start this first, then CALL &EC00).  Needs pyserial (pip install pyserial).
The image = the program lines (number 2 B, length 1 B, bytes up to CR); a trailing FFH is ignored. The stream = the image + 1 checksum byte.
  python3 tools/sl5_host.py send COM3 program.img          # the PC-1600 waits 30 s for the first byte
  python3 tools/sl5_host.py recv COM3 out.img              # ends 0.5 s after the last byte
  python3 tools/sl5_host.py selftest
"""
import sys, time

BAUD = 9600
GAP = 0.003             # silence after every line: the PC-1600 stores the line in the meantime (up to 1.8 ms for a 250 byte line)
USB = 0.002             # a margin for the USB-serial latency and the timer


def split_lines(img):
    out = []; i = 0
    while i < len(img) and img[i] != 0xFF:
        if i + 3 > len(img):
            raise ValueError('truncated line at byte %d' % i)
        j = i + 3 + img[i + 2]
        if j > len(img) or img[j - 1] != 13:
            raise ValueError('bad line at byte %d' % i)
        out.append(bytes(img[i:j])); i = j
    return out


def checksum(img):
    return sum(img) & 255


def send(port, img):
    lines = split_lines(img)
    body = b''.join(lines)
    for ln in lines + [bytes([checksum(body)])]:
        port.write(ln); port.flush()
        time.sleep(len(ln) * 10 / BAUD + GAP + USB)       # the bytes leave the adapter first, then the pause
    return len(lines)


def recv(port, first_timeout=120.0):
    port.timeout = first_timeout
    data = bytearray(port.read(1))
    port.timeout = 0.5
    while True:
        b = port.read(256)
        if not b:
            break
        data += b
    if len(data) < 1:
        raise ValueError('nothing received')
    img, chk = bytes(data[:-1]), data[-1]
    if checksum(img) != chk:
        raise ValueError('checksum error')
    split_lines(img)
    return img


def selftest():
    img = b''.join(bytes([0, 10 * k, 3, 65, 66, 13]) for k in range(1, 6))
    assert len(split_lines(img + b'\xff')) == 5
    class Fake:
        def __init__(s): s.w = []; s.buf = b''; s.timeout = None
        def write(s, b): s.w.append(bytes(b)); s.buf += b
        def flush(s): pass
        def read(s, n):
            r = s.buf[:n]; s.buf = s.buf[n:]; return r
    global time
    real = time.sleep; time.sleep = lambda x: None
    f = Fake(); n = send(f, img)
    time.sleep = real
    assert n == 5 and len(f.w) == 6 and f.w[-1] == bytes([checksum(img)])
    f.buf = b''.join(f.w); assert recv(f, 1.0) == img
    print('selftest ok')


if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == 'selftest':
        selftest(); sys.exit()
    if len(sys.argv) != 4 or sys.argv[1] not in ('send', 'recv'):
        sys.exit(__doc__)
    import serial
    p = serial.Serial(sys.argv[2], BAUD, 8, 'N', 1)
    if sys.argv[1] == 'send':
        print('%d lines sent' % send(p, open(sys.argv[3], 'rb').read()))
    else:
        img = recv(p); open(sys.argv[3], 'wb').write(img); print('%d bytes, %d lines, checksum ok' % (len(img), len(split_lines(img))))
