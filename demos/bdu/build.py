#!/usr/bin/env python3
"""Build sadu (LLVM backend) or sadu-asm (asm backend).

Mirrors the safd build: SLA frontend -> SA text, export marking,
then the native backend and the C platform shim. Toolchain paths
default to the 25027 box layout and can be overridden with SA_SLA,
SA_NATIVE, CC.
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
    scratch = Path(tempfile.mkdtemp(prefix='sadu-build.', dir='/tmp'))
    try:
        for name in ('sadu.sla', 'platform.sai', 'platform.c', 'asm-prepare.py'):
            shutil.copy(ROOT / name, scratch / name)
        # asm-prepare.py targets safd.sa; point it at sadu.sa.
        prep = scratch / 'asm-prepare.py'
        prep.write_text(prep.read_text().replace('safd.sa', 'sadu.sa'))
        env = dict(os.environ)
        env['SA_PLUGIN_DEV'] = '1'
        env['SLA_NO_FRESHNESS_CACHE'] = '1'
        env['ZIG_LOCAL_CACHE_DIR'] = str(scratch / '.zig-cache')
        run([FRONTEND, 'sla', 'build', 'sadu.sla', '--no-cache', '--out', 'sadu.sa'], scratch, env)
        sa = scratch / 'sadu.sa'
        s = sa.read_text(encoding='utf-8')
        assert s.count('@sla__sadu_run(') == 1, 'unexpected SLA export shape'
        s = s.replace('\n@sla__sadu_run(', '\n@export sla__sadu_run(', 1)
        sa.write_text(s, encoding='utf-8')
        shutil.copy(sa, ROOT / 'sadu.sa')
        if backend == 'llvm':
            run([BACKEND, 'build-obj', 'sadu.sa', '--dce', 'full',
                 '--no-incremental', '--release-fast', '-o', 'sadu.o'], scratch, env)
            run([CC, '-pthread', '-O2', '-Wall', '-Wextra',
                 'platform.c', 'sadu.o', '-o', 'sadu'], scratch, env)
            shutil.move(scratch / 'sadu', ROOT / 'sadu')
        else:
            run([sys.executable, 'asm-prepare.py'], scratch, env)
            run([BACKEND, 'build-asm', 'sadu.sa', '--lib', '--asm-opt=off',
                 '-o', 'sadu.s'], scratch, env)
            run([CC, '-pthread', '-DSADU_ASM', '-O2', '-Wall', '-Wextra',
                 '-no-pie', '-Wl,-z,noexecstack', 'platform.c', 'sadu.s',
                 '-o', 'sadu-asm'], scratch, env)
            shutil.move(scratch / 'sadu-asm', ROOT / 'sadu-asm')
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
