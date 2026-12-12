# RESULT sagrep tsa vs bgrep 0.1.7 eight-cell (Sunny, 2026-12-12, muse DM 50068)

Box: 25024 hostname d5f71648941e, AMD EPYC 7B12 8 CPUs, load before
0.33/0.31/0.28, after 0.92/0.46/0.33. Genuinely low-load window.
JEV route A_measure_24_lowload 0.96 (B 0.02 / C 0.02).

Binaries: tsa sagrep sha256 c4c247d6... = lowload24 sagrep24e build
(translator e91e0686 + cmdline libc patch; that patch landed in tsgosa
main 38695298 with identical SA body, so this binary represents
current main). bgrep 0.1.7 sha256 e1aa45f3..., copied from 25027
/tmp/bgrep, version verified by verify.py. rg 14.1.0, GNU grep 3.11.

Correctness: sala demos/grep verify.py check ALL PASS (21 small + 5
spec, 7 three-way byte compares, sci three words sorted diff empty
12241/4375/182 lines, -l/--files sorted, large split + late NUL);
bench output agreement sagrep vs bgrep checked by verify.py per cell.
sci corpus on 25024: 525 files / 9,931,009 bytes.

Bench verify.py bench --repeats 15 --bgrep (bench-bgrep15.log), median
ms, sagrep / bgrep wall ratio:
100MB low 14.97/11.45 = 1.308x LOSE; high 77.37/95.54 = 0.810x;
high/-c 20.43/11.47 = 1.781x LOSE; high/-i 96.27/115.16 = 0.836x;
sci/-r 9.35/6.61 = 1.415x LOSE; 5000/-r 11.61/12.08 = 0.961x;
sci/-l 6.99/5.49 = 1.273x LOSE; sci/--files 3.42/3.52 = 0.973x.
4 win / 4 lose vs bgrep. (Same window vs rg-j8 all eight <=0.92x.)
Weak cells: -c (bgrep count path very fast), sci/-r and -l (small
tree walk+scan), low-hit single file. No optimization in this segment
(JEV A measure-only); suggested next: -c + sci walk hotspot segment.
