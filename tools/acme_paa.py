"""Minimal PAA reader (DXT1/DXT5, LZO) and writer (DXT5, uncompressed mips) for ACME UI art."""
import struct, sys
import numpy as np

def lzo1x_decompress(src, out_len):
    dst = bytearray(); ip = 0
    def get(): 
        nonlocal ip; b = src[ip]; ip += 1; return b
    t = src[ip]
    state = 0
    if t > 17:
        ip += 1; t -= 17
        dst += src[ip:ip+t]; ip += t
        state = 4 if t >= 4 else t
        # fallthrough to first_literal_run handling
        if t < 4:
            state = t
    while len(dst) < out_len:
        t = get()
        if t < 16:
            if state == 0:
                if t == 0:
                    while src[ip] == 0:
                        t += 255; ip += 1
                    t += 15 + get()
                t += 3
                dst += src[ip:ip+t]; ip += t
                state = 4
                continue
            elif state != 4:
                # short match 2 bytes
                d = (t >> 2) + (get() << 2) + 1
                m = 2
                pos = len(dst) - d
                for i in range(m): dst.append(dst[pos+i])
                state = t & 3
                dst += src[ip:ip+state]; ip += state
                continue
            else:
                d = (t >> 2) + (get() << 2) + 2049
                m = 3
                pos = len(dst) - d
                for i in range(m): dst.append(dst[pos+i])
                state = t & 3
                dst += src[ip:ip+state]; ip += state
                continue
        if t >= 64:
            m = (t >> 5) - 1 + 2
            d = ((t >> 2) & 7) + (get() << 3) + 1
            st = t & 3
        elif t >= 32:
            m = t & 31
            if m == 0:
                while src[ip] == 0:
                    m += 255; ip += 1
                m += 31 + get()
            m += 2
            b0 = get(); b1 = get()
            d = ((b0 | (b1 << 8)) >> 2) + 1
            st = b0 & 3
        else:  # 16..31
            m = t & 7
            if m == 0:
                while src[ip] == 0:
                    m += 255; ip += 1
                m += 7 + get()
            m += 2
            b0 = get(); b1 = get()
            d = ((t & 8) << 11) + ((b0 | (b1 << 8)) >> 2)
            st = b0 & 3
            if d == 0:
                break
            d += 16384
        pos = len(dst) - d
        for i in range(m): dst.append(dst[pos+i])
        state = st
        dst += src[ip:ip+st]; ip += st
    return bytes(dst[:out_len])

def _c565(c):
    r = (c >> 11) & 31; g = (c >> 5) & 63; b = c & 31
    return np.array([r*255//31, g*255//63, b*255//31], dtype=np.int32)

def dxt_decode(data, w, h, dxt5):
    img = np.zeros((h, w, 4), np.uint8)
    bs = 16 if dxt5 else 8
    i = 0
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            blk = data[i:i+bs]; i += bs
            if dxt5:
                a0, a1 = blk[0], blk[1]
                abits = int.from_bytes(blk[2:8], 'little')
                al = [a0, a1]
                if a0 > a1: al += [((7-k)*a0 + k*a1)//7 for k in range(1,7)]   # DXT5: (6a0+a1)/7 .. (a0+6a1)/7
                else: al += [((5-k)*a0 + k*a1)//5 for k in range(1,5)] + [0, 255]   # (4a0+a1)/5 .. (a0+4a1)/5
                cb = blk[8:]
            else:
                cb = blk
            c0, c1 = struct.unpack('<HH', cb[:4]); bits = struct.unpack('<I', cb[4:8])[0]
            p0, p1 = _c565(c0), _c565(c1)
            if c0 > c1 or dxt5:
                pal = [p0, p1, (2*p0+p1)//3, (p0+2*p1)//3]; alpha3 = 255
            else:
                pal = [p0, p1, (p0+p1)//2, np.array([0,0,0])]; alpha3 = 0
            for py in range(4):
                for px in range(4):
                    k = py*4+px
                    ci = (bits >> (2*k)) & 3
                    if by+py < h and bx+px < w:
                        img[by+py, bx+px, :3] = pal[ci]
                        if dxt5: img[by+py, bx+px, 3] = al[(abits >> (3*k)) & 7]
                        else: img[by+py, bx+px, 3] = alpha3 if ci == 3 else 255
    return img

def read_paa(path):
    b = open(path, 'rb').read()
    typ = struct.unpack('<H', b[:2])[0]; p = 2
    while b[p:p+4] == b'GGAT':
        ln = struct.unpack('<I', b[p+8:p+12])[0]; p += 12 + ln
    pal = struct.unpack('<H', b[p:p+2])[0]; p += 2 + pal*3
    w, h = struct.unpack('<HH', b[p:p+4]); size = int.from_bytes(b[p+4:p+7], 'little'); p += 7
    data = b[p:p+size]
    lzo = bool(w & 0x8000); w &= 0x7fff
    dxt5 = typ == 0xFF05
    if typ not in (0xFF01, 0xFF05): raise ValueError('type %x' % typ)
    need = w*h*(1 if dxt5 else 0.5)
    need = int(need)
    if lzo: data = lzo1x_decompress(data, need)
    return dxt_decode(data, w, h, dxt5)

if __name__ == '__main__':
    from PIL import Image
    Image.fromarray(read_paa(sys.argv[1])).save(sys.argv[2])

# ---- writer: DXT5, uncompressed mip data, the same TAGGs hemtt/ImageToPAA write ----
def _enc565(c):
    r, g, b = [int(v) for v in c]
    return ((r * 31 + 127) // 255 << 11) | ((g * 63 + 127) // 255 << 5) | ((b * 31 + 127) // 255)

def _dxt5_block(px):  # px: 16x4 uint8
    a = px[:, 3].astype(int)
    a0, a1 = int(a.max()), int(a.min())
    if a0 == a1:
        abits = 0
    else:
        pal = [a0, a1] + [((7 - k) * a0 + k * a1) // 7 for k in range(1, 7)]
        idx = [min(range(8), key=lambda j: abs(pal[j] - v)) for v in a]
        abits = 0
        for k, i in enumerate(idx): abits |= i << (3 * k)
    rgb = px[:, :3].astype(int)
    lum = rgb @ np.array([3, 6, 1])
    cmax = rgb[int(lum.argmax())]; cmin = rgb[int(lum.argmin())]
    c0, c1 = _enc565(cmax), _enc565(cmin)
    if c0 < c1: c0, c1 = c1, c0; cmax, cmin = cmin, cmax
    p0, p1 = _c565(c0), _c565(c1)
    pal = [p0, p1, (2 * p0 + p1) // 3, (p0 + 2 * p1) // 3]
    bits = 0
    if c0 != c1:
        for k in range(16):
            d = [int(((rgb[k] - p) ** 2).sum()) for p in pal]
            bits |= int(np.argmin(d)) << (2 * k)
    return bytes([a0, a1]) + abits.to_bytes(6, 'little') + struct.pack('<HHI', c0, c1, bits)

def dxt5_encode(img):
    h, w = img.shape[:2]
    out = bytearray()
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            out += _dxt5_block(img[by:by + 4, bx:bx + 4].reshape(16, 4))
    return bytes(out)

def write_paa(path, img):
    img = np.ascontiguousarray(img.astype(np.uint8))
    mips = [img]
    while min(mips[-1].shape[:2]) > 4:
        m = mips[-1].astype(np.float32)
        # premultiplied box filter keeps edges clean
        a = m[..., 3:4] / 255.0
        pm = np.concatenate([m[..., :3] * a, m[..., 3:4]], axis=2)
        pm = (pm[0::2, 0::2] + pm[1::2, 0::2] + pm[0::2, 1::2] + pm[1::2, 1::2]) / 4
        aa = np.maximum(pm[..., 3:4] / 255.0, 1e-6)
        rgb = np.where(pm[..., 3:4] > 0, pm[..., :3] / aa, 255)
        mips.append(np.clip(np.concatenate([rgb, pm[..., 3:4]], axis=2) + 0.5, 0, 255).astype(np.uint8))
    datas = [dxt5_encode(m) for m in mips]
    avg = img.reshape(-1, 4).mean(axis=0).astype(int)
    taggs = b''
    taggs += b'GGATCGVA' + struct.pack('<I', 4) + bytes([avg[2], avg[1], avg[0], avg[3]])
    taggs += b'GGATCXAM' + struct.pack('<I', 4) + b'\xff\xff\xff\xff'
    taggs += b'GGATGALF' + struct.pack('<I', 4) + b'\x01\xff\xff\xff'
    head_len = 2 + len(taggs) + 12 + 64 + 2
    offs = []; o = head_len
    for (m, d) in zip(mips, datas):
        offs.append(o); o += 7 + len(d)
    offs += [0] * (16 - len(offs))
    taggs += b'GGATSFFO' + struct.pack('<I', 64) + struct.pack('<16I', *offs)
    b = struct.pack('<H', 0xFF05) + taggs + struct.pack('<H', 0)
    assert len(b) == head_len
    for m, d in zip(mips, datas):
        b += struct.pack('<HH', m.shape[1], m.shape[0]) + len(d).to_bytes(3, 'little') + d
    b += b'\x00' * 6
    open(path, 'wb').write(b)
