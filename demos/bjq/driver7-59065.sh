#!/bin/bash
cd /media/vdb/xiaohuoji-work/sajq-resid-58748/demos/bjq || exit 1
export SA_SLA=/media/vdb/cb-seg94-land/zig-out/bin/sa
export SA_NATIVE=/media/vdb/cb-seg94-land/zig-out/bin/sa
python3 build.py asm > build-v3-59065.log 2>&1; echo ASM_RC=$?
cp sajq-asm sajq-asm-v3
python3 build.py llvm > build-v3llvm-59065.log 2>&1; echo LLVM_RC=$?
cp sajq sajq-v3
python3 gate-58748.py > gate-v3-59065.log 2>&1; echo GATE_RC=$?
python3 verify.py > verify-v3-59065.log 2>&1; echo VERIFY_RC=$?
python3 keys-verify-57215.py > keys-v3-59065.log 2>&1; echo KEYS_RC=$?
python3 price7-59065.py > price7-59065.log 2>&1; echo PRICE7_RC=$?
echo DRIVER7_DONE_59065
