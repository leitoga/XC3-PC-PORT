#!/usr/bin/env python3
"""Saca todos los shaders NVN embebidos en los .ard de Xenoblade 3 (Switch 2 Edition): bf3.ard y dlcNN/bf3_dlcNN.ard.

    python3 tools/shader-cache/xc3_extract.py --romfs dump/romfs --out shaders/extracted [--known shaders/corpus/manifest.tsv]

Basado en extract_embedded.py del port del XC2 (mismo formato de grupo), con dos cambios para el XC3:
  - los registros xbc1 vienen comprimidos con zstd (tipo 3) además de zlib (tipo 1);
  - un registro descomprimido puede tener otros xbc1 adentro (los .wismt guardan sus streams así): se abren también.
Formato de grupo: secciones de control contiguas de 0xd8 bytes (magic 34127698, id 201); el código empieza en
round_up(fin del último control, 0x1000) y cada bloque arranca en el anterior redondeado a 0x100. La identidad de un
bloque son los primeros 16 hex del SHA-1 de su código (la misma que usa el runtime).
"""
import argparse
import hashlib
import mmap
import os
import struct
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor

from compression import zstd

XBC1 = b"xbc1"
CONTROL_MAGIC = b"\x34\x12\x76\x98"
CONTROL_SIZE = 0xd8
CONTROL_ID = 201
STAGE = {0: "vertex", 1: "fragment", 2: "geometry", 3: "tess_control", 4: "tess_eval", 5: "compute"}
MANIFEST_COLUMNS = ("id\tstage\tcode_off\tcode_size\tctrl_off\tctrl_size\tprogram_start\tprogram_bytes"
                    "\tconst_off\tconst_size\tcode_sha1_16\tcode_file\tctrl_file\n")


def inflate(buf, off):
    """Descomprime el xbc1 en buf[off:]; None si no es uno válido."""
    if off + 0x30 > len(buf):
        return None
    kind, unc, comp = struct.unpack_from("<III", buf, off + 4)
    if comp == 0 or unc == 0 or unc > 0x40000000 or off + 0x30 + comp > len(buf):
        return None
    payload = bytes(buf[off + 0x30:off + 0x30 + comp])
    try:
        if kind == 3:
            data = zstd.decompress(payload)
        elif kind == 1:
            data = zlib.decompress(payload)
        elif kind == 0:
            data = payload[:unc]
        else:
            return None
    except Exception:
        return None
    return data if len(data) == unc else None


def groups(data):
    """(code, ctrl) de cada bloque de cada grupo en data."""
    ctrls = []
    j = data.find(CONTROL_MAGIC)
    while j >= 0:
        if j + CONTROL_SIZE <= len(data) and struct.unpack_from("<I", data, j + 4)[0] == CONTROL_ID:
            ctrls.append(j)
        j = data.find(CONTROL_MAGIC, j + 4)
    if not ctrls:
        return
    # Paquetes ARC (cmn_assets.wipac, ...): cada programa es [control][código] y el código va a +0xe0 del control (a veces a
    # +0xf8 o +0x170). Se prueban esos tres: un candidato equivocado da un hash que el juego nunca pide (y el traductor lo
    # descarta si no es código).
    alone = [c for i, c in enumerate(ctrls)
             if (i == 0 or c - ctrls[i - 1] - CONTROL_SIZE >= 0x100) and (i + 1 == len(ctrls) or ctrls[i + 1] - c - CONTROL_SIZE >= 0x100)]
    for c in alone:
        cs = struct.unpack_from("<I", data, c + 0x44)[0]
        if 0 < cs < 0x100000:
            for delta in (0xe0, 0xf8, 0x170):
                if c + delta + cs <= len(data):
                    yield data[c + delta:c + delta + cs], data[c:c + CONTROL_SIZE]
    # ndsr.pck: el código va ANTES de la tabla de controles y un flujo de entradas de 16 bytes describe cada programa:
    # [control][?][código][(tamaño << 4) | flags] (extract_embedded.py del XC2).
    if data[:4] == b"NDSR":
        lo, hi = ctrls[0], ctrls[-1] + CONTROL_SIZE
        for k in range(0, len(data) - 16, 4):
            ctrl, _unused, code_off, field = struct.unpack_from("<IIII", data, k)
            if lo <= ctrl < hi and 0 < code_off < lo:
                size = field >> 4
                if size and code_off + size <= len(data):
                    yield data[code_off:code_off + size], data[ctrl:ctrl + CONTROL_SIZE]
    runs, cur = [], [ctrls[0]]
    for c in ctrls[1:]:
        # Una tabla puede tener un hueco chico entre controles (en shd_post.wishp hay uno de 0x30 bytes): sigue siendo el
        # mismo grupo y su código empieza después del último control de toda la tabla.
        if c - (cur[-1] + CONTROL_SIZE) < 0x100:
            cur.append(c)
        else:
            runs.append(cur)
            cur = [c]
    runs.append(cur)
    for run in runs:
        if len(run) == 1:
            continue   # un control suelto: ya se probaron sus candidatos de arriba
        pos = (run[-1] + CONTROL_SIZE + 0xfff) & ~0xfff
        if pos >= len(data):
            continue
        for c in run:
            cs = struct.unpack_from("<I", data, c + 0x44)[0]
            if cs == 0 or pos + cs > len(data):
                break
            yield data[pos:pos + cs], data[c:c + CONTROL_SIZE]
            pos += (cs + 0xff) & ~0xff


SPH_SHADER_TYPE = {0: 1, 3: 2, 4: 3, 2: 4, 1: 5}   # etapa del control -> ShaderType del SPH (vertex 1, tess 2/3, geometry 4, pixel 5)


def plausible(code, ctrl):
    """El código de un shader gráfico empieza con su SPH: SphType 1 (2 en fragment), versión 4 y el ShaderType de su etapa.
    Los candidatos equivocados (+0xf8/+0x170 de un control que no era el suyo) casi nunca lo cumplen; el driver de NVIDIA
    se cae con alguno de ellos aunque spirv-val los acepte, así que no entran. Los de cómputo no tienen SPH: pasan."""
    st = struct.unpack_from("<H", ctrl, 0x56)[0]
    if st == 5:
        return True
    if st not in SPH_SHADER_TYPE or len(code) < 0x50:
        return False
    w = struct.unpack_from("<I", code, 0)[0]
    return (w & 0x1f) == (2 if st == 1 else 1) and ((w >> 5) & 0x1f) == 4 and ((w >> 10) & 0xf) == SPH_SHADER_TYPE[st]


def scan_buffer(data, depth=0):
    """Bloques en data y en los xbc1 que tenga adentro."""
    out = [g for g in groups(data) if plausible(*g)]
    if depth < 3:
        j = data.find(XBC1)
        while j >= 0:
            inner = inflate(data, j)
            if inner is not None:
                out.extend(scan_buffer(inner, depth + 1))
            j = data.find(XBC1, j + 4)
    return out


def work(args):
    """Un trozo del archivo: los xbc1 que empiezan en [lo, hi)."""
    path, lo, hi = args
    res, nrec = {}, 0
    with open(path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        # Los grupos sin comprimir (archivos guardados tal cual en el .ard) también cuentan: se buscan en el trozo crudo.
        for code, ctrl in groups(m[lo:min(hi + 0x400000, len(m))]):
            if not plausible(code, ctrl):
                continue
            res.setdefault(hashlib.sha1(code).hexdigest()[:16], (code, ctrl))
        j = m.find(XBC1, lo, hi)
        while j >= 0:
            data = inflate(m, j)
            if data is not None:
                nrec += 1
                for code, ctrl in scan_buffer(data, 1):
                    res.setdefault(hashlib.sha1(code).hexdigest()[:16], (code, ctrl))
            j = m.find(XBC1, j + 4, hi)
    return nrec, res


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--romfs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--known", default="")
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args(argv)

    ards = [os.path.join(a.romfs, "bf3.ard")]
    for n in range(1, 10):
        p = os.path.join(a.romfs, "dlc%02d" % n, "bf3_dlc%02d.ard" % n)
        if os.path.exists(p):
            ards.append(p)
    chunk = 256 << 20
    tasks = [(p, lo, min(lo + chunk, os.path.getsize(p))) for p in ards for lo in range(0, os.path.getsize(p), chunk)]
    known = set()
    if a.known and os.path.exists(a.known):
        known = {l.split("\t")[10] for l in open(a.known).read().splitlines()[1:] if l.count("\t") > 11}

    os.makedirs(a.out, exist_ok=True)
    blocks, nrec, t0 = {}, 0, time.time()
    with ProcessPoolExecutor(a.jobs) as ex:
        for i, (n, res) in enumerate(ex.map(work, tasks), 1):
            nrec += n
            for h, v in res.items():
                blocks.setdefault(h, v)
            if i % 8 == 0 or i == len(tasks):
                print("  %d/%d trozos  %.0fs  registros %d  bloques distintos %d" % (i, len(tasks), time.time() - t0, nrec, len(blocks)),
                      flush=True)

    with open(os.path.join(a.out, "manifest.tsv"), "w", newline="\n") as man:
        man.write(MANIFEST_COLUMNS)
        for h in sorted(blocks):
            code, ctrl = blocks[h]
            open(os.path.join(a.out, "code_%s.bin" % h), "wb").write(code)
            open(os.path.join(a.out, "ctrl_%s.bin" % h), "wb").write(ctrl)
            st = struct.unpack_from("<H", ctrl, 0x56)[0]
            ps = struct.unpack_from("<I", ctrl, 0x38)[0]
            man.write("run_%s\t%s\t0x0\t0x%x\t0x0\t0xd8\t0x0\t0x%x\t0x%x\t0x%x\t%s\tcode_%s.bin\tctrl_%s.bin\n" % (
                h, STAGE.get(st, "unknown"), len(code), ps,
                struct.unpack_from("<I", ctrl, 0x40)[0], struct.unpack_from("<I", ctrl, 0x3c)[0], h, h, h))
    hit = len(known & set(blocks))
    print("listo en %.0fs: %d registros xbc1, %d bloques distintos" % (time.time() - t0, nrec, len(blocks)))
    if known:
        print("de los %d que pidió el juego, %d están entre los extraídos" % (len(known), hit))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
