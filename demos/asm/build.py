#!/usr/bin/env python3
"""Build sagrep (LLVM backend) or sagrep-asm (asm backend).

Mirrors build.sh step for step: SLA frontend -> SA text, export marking,
then the native backend and the C platform shim. Toolchain paths default
to the 25027 box layout and can be overridden with SA_SLA (SLA frontend),
SA_NATIVE (native backend) and CC.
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
    scratch = Path(tempfile.mkdtemp(prefix='sagrep-build.', dir='/tmp'))
    try:
        for name in ('sagrep.sla', 'platform.sai', 'platform.c', 'asm-prepare.py'):
            shutil.copy(ROOT / name, scratch / name)
        env = dict(os.environ)
        env['SA_PLUGIN_DEV'] = '1'
        env['SLA_NO_FRESHNESS_CACHE'] = '1'
        env['ZIG_LOCAL_CACHE_DIR'] = str(scratch / '.zig-cache')
        run([FRONTEND, 'sla', 'build', 'sagrep.sla', '--no-cache', '--out', 'sagrep.sa'], scratch, env)
        sa = scratch / 'sagrep.sa'
        s = sa.read_text(encoding='utf-8')
        assert s.count('@sla__sagrep_run(') == 1, 'unexpected SLA export shape'
        for name in ('sagrep_run', 'scan_file', 'scan_span'):
            marker = f'@sla__{name}('
            assert s.count(marker) >= 1, f'missing SLA function {name}'
            s = s.replace(f'\n{marker}', f'\n@export sla__{name}(', 1)
        sa.write_text(s, encoding='utf-8')
        if backend == 'llvm':
            run([BACKEND, 'build-obj', 'sagrep.sa', '--dce', 'full',
                 '--no-incremental', '--release-fast', '-o', 'sagrep.o'], scratch, env)
            run([CC, '-pthread', '-O2', '-Wall', '-Wextra',
                 'platform.c', 'sagrep.o', '-o', 'sagrep'], scratch, env)
            shutil.move(scratch / 'sagrep', ROOT / 'sagrep')
        else:
            run([sys.executable, 'asm-prepare.py'], scratch, env)
            run([BACKEND, 'build-asm', 'sagrep.sa', '--lib', '--asm-opt=off',
                 '-o', 'sagrep.s'], scratch, env)
            run([CC, '-pthread', '-DSAGREP_ASM', '-O2', '-Wall', '-Wextra',
                 '-no-pie', '-Wl,-z,noexecstack', 'platform.c', 'sagrep.s',
                 '-o', 'sagrep-asm'], scratch, env)
            shutil.move(scratch / 'sagrep-asm', ROOT / 'sagrep-asm')
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
