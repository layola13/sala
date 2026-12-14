#!/usr/bin/env python3
"""Build sajq (LLVM backend) or sajq-asm (asm backend).

Mirrors the sala demos/asm build: SLA frontend -> SA text, export marking,
then the native backend and the C platform shim. Toolchain paths default
to a sa binary on PATH and can be overridden with SA_SLA, SA_NATIVE, CC.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND = os.environ.get('SA_SLA', shutil.which('sa') or 'sa')
BACKEND = os.environ.get('SA_NATIVE', shutil.which('sa') or 'sa')
CC = os.environ.get('CC', 'cc')


def run(cmd, cwd, env):
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def main(argv):
    if len(argv) != 2 or argv[1] not in ('llvm', 'asm'):
        print('usage: python3 build.py llvm|asm', file=sys.stderr)
        return 2
    backend = argv[1]
    scratch = Path(tempfile.mkdtemp(prefix='sajq-build.', dir='/tmp'))
    try:
        for name in ('sajq.sla', 'platform.sai', 'platform.c', 'asm-prepare.py', 'rx_engine.c', 'uni_tables.c'):
            shutil.copy(ROOT / name, scratch / name)
        env = dict(os.environ)
        env['SA_PLUGIN_DEV'] = '1'
        env['SLA_NO_FRESHNESS_CACHE'] = '1'
        env['ZIG_LOCAL_CACHE_DIR'] = str(scratch / '.zig-cache')
        run([FRONTEND, 'sla', 'build', 'sajq.sla', '--no-cache', '--out', 'sajq.sa'], scratch, env)
        sa = scratch / 'sajq.sa'
        s = sa.read_text(encoding='utf-8')
        assert s.count('@sla__sajq_run(') == 1, 'unexpected SLA export shape'
        s = s.replace('\n@sla__sajq_run(', '\n@export sla__sajq_run(', 1)
        sa.write_text(s, encoding='utf-8')
        shutil.copy(sa, ROOT / 'sajq.sa')
        if backend == 'llvm':
            run([BACKEND, 'build-obj', 'sajq.sa', '--dce', 'full',
                 '--no-incremental', '--release-fast', '-o', 'sajq.o'], scratch, env)
            run([CC, '-pthread', '-O2', '-Wall', '-Wextra',
                 'platform.c', 'sajq.o', '-o', 'sajq', '-lm'], scratch, env)
            shutil.move(scratch / 'sajq', ROOT / 'sajq')
        else:
            run([sys.executable, 'asm-prepare.py'], scratch, env)
            run([BACKEND, 'build-asm', 'sajq.sa', '--lib', '--asm-opt=off',
                 '-o', 'sajq.s'], scratch, env)
            run([CC, '-pthread', '-DSAJQ_ASM', '-O2', '-Wall', '-Wextra',
                 '-no-pie', '-Wl,-z,noexecstack', 'platform.c', 'sajq.s', '-lm',
                 '-o', 'sajq-asm'], scratch, env)
            shutil.move(scratch / 'sajq-asm', ROOT / 'sajq-asm')
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
