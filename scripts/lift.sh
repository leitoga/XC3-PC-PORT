#!/bin/bash
# Traduce los 7 módulos de Xenoblade 3 a C++ (build/lift/<módulo>).
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
export PYTHONPATH=$ROOT/recomp
PY=${XC3_PY:-$ROOT/.venv/bin/python}
J=${JOBS:-$(( $(nproc) - 2 ))}
# Low-RAM guard (e.g. 16 GB APU systems): cap parallel jobs so the build never runs out of memory. Only when JOBS is unset and RAM < 20 GB.
if [ -z "${JOBS:-}" ]; then
  _MEMG=$(awk '/^MemTotal:/{print int($2/1048576)}' /proc/meminfo 2>/dev/null || echo 0)
  if [ "${_MEMG:-0}" -gt 0 ] && [ "${_MEMG:-0}" -lt 20 ]; then
    _CAP=$(( _MEMG * 2 / 5 )); [ "$_CAP" -lt 2 ] && _CAP=2
    [ "$J" -gt "$_CAP" ] && { echo "RAM ${_MEMG} GB: limiting parallel jobs $J -> $_CAP"; J=$_CAP; }
  fi
fi
for m in main sdk subsdk0 subsdk1 subsdk2 subsdk3 rtld; do
  case $m in main) b=0x7100000000;; sdk) b=0x7500000000;; subsdk0) b=0x7600000000;; subsdk1) b=0x7640000000;;
             subsdk2) b=0x7680000000;; subsdk3) b=0x76C0000000;; rtld) b=0x7700000000;; esac
  s=$ROOT/sites/sites-$m.txt; [ -f "$s" ] || s=
  [ -f build/lift/$m/module_$m.cpp ] && { echo "$m ya traducido"; continue; }
  echo "== $m ($b)"
  "$PY" -u -c "
import sys; from nxrecomp.program import lift_module
spec={'kind':'nso','path':sys.argv[1],'base':int(sys.argv[2],16),'name':sys.argv[3],'game':'xc3ns2','patches':None,
      'sites':sys.argv[4] or None,'census':None,'counters':None,'fps_sites':None,'index':None}
lift_module(spec, sys.argv[5], jobs=int(sys.argv[6]), bucket=0x40000)
" dump/exefs/$m $b $m "$s" build/lift/$m $J
done
echo LIFT_OK
