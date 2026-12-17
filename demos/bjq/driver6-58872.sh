#!/bin/bash
cd /media/vdb/xiaohuoji-work/sajq-resid-58748/demos/bjq || exit 1
export SA_SLA=/media/vdb/cb-seg94-land/zig-out/bin/sa
export SA_NATIVE=/media/vdb/cb-seg94-land/zig-out/bin/sa
python3 gate-58748.py > gate-v2-58872.log 2>&1; echo GATE_RC=$?
python3 verify.py > verify-v2-58872.log 2>&1; echo VERIFY_RC=$?
python3 keys-verify-57215.py > keys-v2-58872.log 2>&1; echo KEYS_RC=$?
python3 price6-58872.py > price6-58872.log 2>&1; echo PRICE6_RC=$?
echo DRIVER6_DONE_58872
