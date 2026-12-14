#!/usr/bin/env python3
"""Build safd (LLVM backend) or safd-asm (asm backend).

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
    scratch = Path(tempfile.mkdtemp(prefix='safd-build.', dir='/tmp'))
    try:
        for name in ('safd.sla', 'platform.sai', 'platform.c', 'unicode_tables.c', 'asm-prepare.py'):
            shutil.copy(ROOT / name, scratch / name)
        env = dict(os.environ)
        env['SA_PLUGIN_DEV'] = '1'
        env['SLA_NO_FRESHNESS_CACHE'] = '1'
        env['ZIG_LOCAL_CACHE_DIR'] = str(scratch / '.zig-cache')
        run([FRONTEND, 'sla', 'build', 'safd.sla', '--no-cache', '--out', 'safd.sa'], scratch, env)
        sa = scratch / 'safd.sa'
        s = sa.read_text(encoding='utf-8')
        assert s.count('@sla__safd_run(') == 1, 'unexpected SLA export shape'
        s = s.replace('\n@sla__safd_run(', '\n@export sla__safd_run(', 1)
        assert s.count('@sla__safd_worker(') == 1, 'unexpected SLA worker export shape'
        s = s.replace('\n@sla__safd_worker(', '\n@export sla__safd_worker(', 1)
        sa.write_text(s, encoding='utf-8')
        shutil.copy(sa, ROOT / 'safd.sa')
        if backend == 'llvm':
            run([BACKEND, 'build-obj', 'safd.sa', '--dce', 'full',
                 '--no-incremental', '--release-fast', '-o', 'safd.o'], scratch, env)
            run([CC, '-pthread', '-O2', '-Wall', '-Wextra',
                 'platform.c', 'unicode_tables.c', 'safd.o', '-o', 'safd'], scratch, env)
            shutil.move(scratch / 'safd', ROOT / 'safd')
        else:
            run([sys.executable, 'asm-prepare.py'], scratch, env)
            run([BACKEND, 'build-asm', 'safd.sa', '--lib', '--asm-opt=off',
                 '-o', 'safd.s'], scratch, env)
            run([CC, '-pthread', '-DSAFD_ASM', '-O2', '-Wall', '-Wextra',
                 '-no-pie', '-Wl,-z,noexecstack', 'platform.c', 'unicode_tables.c', 'safd.s',
                 '-o', 'safd-asm'], scratch, env)
            shutil.move(scratch / 'safd-asm', ROOT / 'safd-asm')
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
