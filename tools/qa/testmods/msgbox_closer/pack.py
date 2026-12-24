"""Minimal unsigned PBO writer: python pack.py <src dir> <out.pbo> <prefix>"""
import hashlib, os, struct, sys, time
src, out, prefix = sys.argv[1:4]
files = sorted(f for f in os.listdir(src) if os.path.isfile(os.path.join(src, f)))
hdr = b'\0' + struct.pack('<5I', 0x56657273, 0, 0, 0, 0) + b'prefix\0' + prefix.encode() + b'\0\0'
data = b''
for f in files:
    b = open(os.path.join(src, f), 'rb').read()
    hdr += f.encode() + b'\0' + struct.pack('<5I', 0, 0, 0, int(time.time()), len(b))
    data += b
hdr += b'\0' + struct.pack('<5I', 0, 0, 0, 0, 0)
body = hdr + data
open(out, 'wb').write(body + b'\0' + hashlib.sha1(body).digest())
print('wrote', out, len(body))
