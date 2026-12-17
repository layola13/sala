#!/bin/bash
cd /media/vdb/xiaohuoji-work/sajq-resid-58748/demos/bjq || exit 1
export SA_SLA=/media/vdb/cb-seg94-land/zig-out/bin/sa SA_NATIVE=/media/vdb/cb-seg94-land/zig-out/bin/sa
export BJQ_BIN=/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq
python3 build.py asm > build-land59065.log 2>&1; echo ASM_RC=$?
cp sajq-asm sajq-asm-v3m
python3 build.py llvm >> build-land59065.log 2>&1; echo LLVM_RC=$?
python3 gate-58748.py > gate-land59065.log 2>&1; echo GATE_RC=$?
python3 verify.py > verify-land59065.log 2>&1; echo VERIFY_RC=$?
python3 keys-verify-57215.py > keys-land59065.log 2>&1; echo KEYS_RC=$?
sed -e 's/sajq-asm-v3/sajq-asm-v3m/g' -e 's/price7-59065/price8-59065/g' -e 's/PRICE7_DONE/PRICE8_DONE/' price7-59065.py > price8-59065.py
python3 price8-59065.py > price8-59065.log 2>&1; echo PRICE8_RC=$?
echo DRIVER8_DONE_59065
