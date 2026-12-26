import struct
class Lod: pass
def rd_str(b,o):
    e=b.index(b'\0',o); return b[o:e].decode('latin1'), e+1
def read(path):
    b=open(path,'rb').read(); assert b[:4]==b'MLOD'
    ver,n=struct.unpack_from('<II',b,4); o=12; lods=[]
    for li in range(n):
        L=Lod(); L.sig=b[o:o+4]; o+=4
        L.maj,L.mi,np_,nn,nf,L.flags=struct.unpack_from('<6I',b,o); o+=24
        L.points=[list(struct.unpack_from('<3fI',b,o+16*i)) for i in range(np_)]; o+=16*np_
        L.normals=[list(struct.unpack_from('<3f',b,o+12*i)) for i in range(nn)]; o+=12*nn
        L.faces=[]
        for i in range(nf):
            nv=struct.unpack_from('<I',b,o)[0]; o+=4
            vs=[list(struct.unpack_from('<IIff',b,o+16*k)) for k in range(4)]; o+=64
            fl=struct.unpack_from('<I',b,o)[0]; o+=4
            tex,o=rd_str(b,o); mat,o=rd_str(b,o)
            L.faces.append([nv,vs,fl,tex,mat])
        assert b[o:o+4]==b'TAGG',(li,b[o:o+4]); o+=4
        L.tags=[]
        while True:
            act=b[o]; o+=1; name,o=rd_str(b,o); ln=struct.unpack_from('<I',b,o)[0]; o+=4
            data=b[o:o+ln]; o+=ln
            L.tags.append([act,name,data])
            if name=='#EndOfFile#': break
        L.res=struct.unpack_from('<f',b,o)[0]; o+=4
        lods.append(L)
    tail=b[o:]
    return ver,lods,tail
def write(path,ver,lods,tail):
    out=bytearray(b'MLOD'+struct.pack('<II',ver,len(lods)))
    for L in lods:
        out+=L.sig+struct.pack('<6I',L.maj,L.mi,len(L.points),len(L.normals),len(L.faces),L.flags)
        for p in L.points: out+=struct.pack('<3fI',*p)
        for n in L.normals: out+=struct.pack('<3f',*n)
        for nv,vs,fl,tex,mat in L.faces:
            out+=struct.pack('<I',nv)
            for v in vs: out+=struct.pack('<IIff',*v)
            out+=struct.pack('<I',fl)+tex.encode('latin1')+b'\0'+mat.encode('latin1')+b'\0'
        out+=b'TAGG'
        for act,name,data in L.tags:
            out+=bytes([act])+name.encode('latin1')+b'\0'+struct.pack('<I',len(data))+data
        out+=struct.pack('<f',L.res)
    out+=tail
    open(path,'wb').write(out)
