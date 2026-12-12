#!/bin/bash
# Differential verify: fresh bfd ground truth vs safd (LLVM + ASM), 293 cells.
# Prereqs: bin/bfd installed (BFD_INSTALL_DIR=$PWD/bin sh install-bfd.sh),
# safd and safd-asm built (python3 build.py llvm; python3 build.py asm).
cd "$(dirname "$0")"
mkdir -p verify-out
exec > verify-out/run.log 2>&1
date '+START %F %T %Z'
for n in 1 2 3; do
  if [ $n -eq 1 ]; then P=bfd-probe.py; else P=bfd-probe$n.py; fi
  echo ROUND$n $P
  timeout 600 python3 $P bin/bfd bfd-fresh --rebuild > verify-out/r$n-bfd.txt 2>verify-out/r$n-bfd.err; echo r$n-bfd rc=$?
  timeout 900 python3 $P safd safd-llvm > verify-out/r$n-safd.txt 2>verify-out/r$n-safd.err; echo r$n-safd rc=$?
  timeout 900 python3 $P safd-asm safd-asm > verify-out/r$n-asm.txt 2>verify-out/r$n-asm.err; echo r$n-asm rc=$?
done
python3 diffcells.py | tee verify-out/diff-summary.txt
date '+END %F %T %Z'
echo ALLDONE
