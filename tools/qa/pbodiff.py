"""Compare the entries of two PBOs (name, size, sha256 of data). python pbodiff.py old.pbo new.pbo"""
import hashlib, struct, sys
def entries(path):
    b = open(path, "rb").read(); i = 0; heads = []
    def cstr():
        nonlocal i
        j = b.index(b"\0", i); s = b[i:j]; i = j + 1; return s.decode("latin1")
    first = True
    while True:
        name = cstr(); mime, orig, res, ts, size = struct.unpack_from("<5I", b, i); i += 20
        if first and name == "" and mime == 0x56657273:
            while cstr() != "": cstr()
            first = False; continue
        first = False
        if name == "": break
        heads.append((name, size))
    out = {}
    for name, size in heads:
        out[name] = (size, hashlib.sha256(b[i:i+size]).hexdigest()[:12]); i += size
    return out
a, c = entries(sys.argv[1]), entries(sys.argv[2])
for n in sorted(set(a) | set(c)):
    if a.get(n) != c.get(n): print("%-60s old %s new %s" % (n, a.get(n), c.get(n)))
print("entries old %d new %d" % (len(a), len(c)))
