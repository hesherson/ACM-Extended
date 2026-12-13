import struct, sys
from PIL import Image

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
        t = get()
        # fallthrough handled below
    else:
        t = get()
    # main loop using standard lzo1x algorithm
    first = True
    while True:
        if state == 0 and t < 16:
            if t == 0:
                while src[ip] == 0:
                    t += 255; ip += 1
                t += 15 + get()
            t += 3
            dst += src[ip:ip+t]; ip += t
            state = 4
            t = get()
            continue
        if t >= 64:
            m_pos = len(dst) - 1 - ((t >> 2) & 7) - (get() << 3)
            length = (t >> 5) - 1 + 2
        elif t >= 32:
            length = t & 31
            if length == 0:
                while src[ip] == 0:
                    length += 255; ip += 1
                length += 31 + get()
            length += 2
            d = src[ip] | (src[ip+1] << 8); ip += 2
            m_pos = len(dst) - 1 - (d >> 2)
            t = d
        elif t >= 16:
            m_pos = len(dst) - ((t & 8) << 11)
            length = t & 7
            if length == 0:
                while src[ip] == 0:
                    length += 255; ip += 1
                length += 7 + get()
            length += 2
            d = src[ip] | (src[ip+1] << 8); ip += 2
            m_pos -= d >> 2
            if m_pos == len(dst):
                break
            m_pos -= 0x4000
            t = d
        else:
            if state == 4:
                m_pos = len(dst) - 1 - (1 + 0x0800) - (t >> 2) - (get() << 2) + 1
                m_pos = len(dst) - (1 + 0x0800) - (t >> 2) - (src[ip-1] << 2)
                length = 3
            else:
                m_pos = len(dst) - 1 - (t >> 2) - (get() << 2)
                length = 2
        for i in range(length):
            dst.append(dst[m_pos + i])
        state = t & 3
        if state:
            dst += src[ip:ip+state]; ip += state
        t = get()
        if state == 0 and t < 16 and False:
            pass
    return bytes(dst)

def read(path):
    b = open(path, 'rb').read()
    typ = struct.unpack('<H', b[:2])[0]; p = 2
    while b[p:p+4] == b'GGAT':
        p += 8; ln = struct.unpack('<I', b[p:p+4])[0]; p += 4 + ln
    pal = struct.unpack('<H', b[p:p+2])[0]; p += 2 + pal*3
    w, h = struct.unpack('<HH', b[p:p+4]); p += 4
    size = b[p] | b[p+1] << 8 | b[p+2] << 16; p += 3
    data = b[p:p+size]
    comp = bool(w & 0x8000); w &= 0x7fff
    fmt = {0xff01: 1, 0xff05: 3}[typ]
    raw_len = w*h//2 if fmt == 1 else w*h
    if comp:
        data = lzo1x_decompress(data, raw_len)
    return Image.frombytes('RGBA', (w, h), data[:raw_len], 'bcn', fmt), hex(typ), comp

if __name__ == '__main__':
    im, t, c = read(sys.argv[1]); print(im.size, t, c); im.save(sys.argv[2])
