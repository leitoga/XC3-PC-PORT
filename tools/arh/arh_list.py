# Lista los nombres de archivo de un bf3.arh de XC3 (arh1: tabla de strings y trie de doble arreglo, XOR con la clave del header).
import struct, sys
d = bytearray(open(sys.argv[1], 'rb').read())
(_, slen, ncount, soff, slen2, noff, nlen, foff, fcount, key) = struct.unpack_from('<4s9I', d, 0)
key ^= 0xF3F35353
def xor(off, n):
    for i in range(off, off + n - n % 4, 4):
        struct.pack_into('<I', d, i, struct.unpack_from('<I', d, i)[0] ^ key)
xor(soff, slen); xor(noff, nlen)
nodes = [struct.unpack_from('<ii', d, noff + 8 * i) for i in range(ncount)]
strs = d[soff:soff + slen]
out = []
def walk(n, prefix, depth=0):
    nxt, prev = nodes[n]
    if nxt < 0:
        o = -nxt
        e = strs.index(0, o)
        suf = strs[o:e].decode('latin1')
        fid = struct.unpack_from('<I', strs, e + 1)[0]
        out.append((prefix + suf, fid))
        return
    for c in range(1, 128):
        k = nxt ^ c
        if 0 <= k < ncount and nodes[k][1] == n and k != n:
            walk(k, prefix + chr(c), depth + 1)
sys.setrecursionlimit(10000)
walk(0, '')
for p, f in sorted(out):
    print('%6d %s' % (f & 0xffffff, p))
