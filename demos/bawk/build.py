#!/usr/bin/env python3
"""Build saawk (LLVM backend) or saawk-asm (asm backend).

Mirrors the sala demos/asm build: SLA frontend -> SA text, export marking,
then the native backend and the C platform shim. Toolchain paths default
to the 25027 box layout and can be overridden with SA_SLA, SA_NATIVE, CC.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND = os.environ.get('SA_SLA', '/media/vdb/kit-work/item0/toolchain/sa')
BACKEND = os.environ.get('SA_NATIVE', '/media/vdb/cb-seg94-land/zig-out/bin/sa')
CC = os.environ.get('CC', 'cc')


def run(cmd, cwd, env):
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def main(argv):
    if len(argv) != 2 or argv[1] not in ('llvm', 'asm'):
        print('usage: python3 build.py llvm|asm', file=sys.stderr)
        return 2
    backend = argv[1]
    scratch = Path(tempfile.mkdtemp(prefix='saawk-build.', dir='/tmp'))
    try:
        for name in ('saawk.sla', 'platform.sai', 'platform.c', 'asm-prepare.py'):
            shutil.copy(ROOT / name, scratch / name)
        env = dict(os.environ)
        env['SA_PLUGIN_DEV'] = '1'
        env['SLA_NO_FRESHNESS_CACHE'] = '1'
        env['ZIG_LOCAL_CACHE_DIR'] = str(scratch / '.zig-cache')
        run([FRONTEND, 'sla', 'build', 'saawk.sla', '--no-cache', '--out', 'saawk.sa'], scratch, env)
        sa = scratch / 'saawk.sa'
        s = sa.read_text(encoding='utf-8')
        assert s.count('@sla__saawk_run(') == 1, 'unexpected SLA export shape'
        s = s.replace('\n@sla__saawk_run(', '\n@export sla__saawk_run(', 1)
        sa.write_text(s, encoding='utf-8')
        shutil.copy(sa, ROOT / 'saawk.sa')
        if backend == 'llvm':
            run([BACKEND, 'build-obj', 'saawk.sa', '--dce', 'full',
                 '--no-incremental', '--release-fast', '-o', 'saawk.o'], scratch, env)
            run([CC, '-pthread', '-O2', '-Wall', '-Wextra',
                 'platform.c', 'saawk.o', '-o', 'saawk', '-lm'], scratch, env)
            shutil.move(scratch / 'saawk', ROOT / 'saawk')
        else:
            run([sys.executable, 'asm-prepare.py'], scratch, env)
            run([BACKEND, 'build-asm', 'saawk.sa', '--lib', '--asm-opt=off',
                 '-o', 'saawk.s'], scratch, env)
            run([CC, '-pthread', '-DSAAWK_ASM', '-O2', '-Wall', '-Wextra',
                 '-no-pie', '-Wl,-z,noexecstack', 'platform.c', 'saawk.s', '-lm',
                 '-o', 'saawk-asm'], scratch, env)
            shutil.move(scratch / 'saawk-asm', ROOT / 'saawk-asm')
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
