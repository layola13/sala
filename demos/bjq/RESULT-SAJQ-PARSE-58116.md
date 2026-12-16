# RESULT-SAJQ-PARSE-58116: parse-floor node path pricing + implementation (muse 58116)

Machine 25027, branch sajq-seg1-53354 base 7735dca (58028 presorted landing).
Harnesses in repo: price-58116-parse.py (+jsonl), probes-58116.py,
reprice-58116.py (+jsonl), cpu-58116.py (+jsonl), gates-58116.log,
gates-58116b.log, build-58116-asm.log, build-58116-llvm.log.
Binaries: sajq-asm / sajq (new), sajq-asm-prev-58116 (pre-segment), bjq GT.

## Pricing (before implementation)

Parse-only (length) grid, n=100000, 8 shapes, interleaved reps, sha vs bjq:
asm/llvm ratios: obj_num 5.71, obj_str 4.82, arr_num 5.88, arr_str 7.58,
arr_obj 7.53, arr_nested 18.94, esc_str 18.04, ws_obj 3.31. Absolute asm
parse: obj_num .6003s, arr_obj .7902s, obj_str .4999s, ws_obj .3267s,
arr_str .2076s, arr_nested .2065s, esc_str .1984s, arr_num .1165s.
Perf (task-clock, sajq-asm length on obj_num 100k): ld64 14.67%, sd64 3.62,
st_get 3.26, bytes_eq 3.44, decode_run about 4, parse_object about 4.7,
node_new 2.54+, scratch_push 4.17, dedupe_pairs about 5.6+, skip_ws 3.08,
in_ptr 1.27. The tax is generic-accessor call overhead spread over the
build path, confirming the 57954 diffuse-ceiling pricing: no single hot
symbol, incremental gains expected.

## Implementation

1. dedupe_pairs + dedupe_pairs_quad: ld64/sd64 replaced by direct
   LOAD64_AT/STORE64_AT on the pairs buffer; bytes_eq inlined at both
   compare sites (length check first, byte loop inline); quad loop break
   restructured to a dup-flag loop condition (same semantics).
2. parse_object: key off/len double-push and value push inlined (one
   scratch-length load, capacity check, direct stores, one store-back);
   capacity-edge fallback keeps the original scratch_push sequence when
   fewer than 3 scratch slots remain, preserving cap behavior exactly.
   Pair copy scratch->pairs replaced by one memcpy (count*24 bytes).
3. parse_array: value push inlined with the same capacity fallback;
   child copy scratch->childs replaced by one memcpy (count*8 bytes).
4. in_ptr inlined (direct slot-52 load) in parse_value, parse_array,
   parse_object, parse_number, match_word, scalar_delim_ok, skip_ws.
5. skip_ws call-site fast check at 7 parse sites: load pos/len, call
   skip_ws only when the current byte is JSON whitespace.
6. decode_run: ASCII runs of at most 32 bytes copied inline (byte loop,
   one slot-14 store-back) instead of strs_span->memcpy; longer runs keep
   strs_span. Single-byte path (next byte special) inlined with the same
   capacity error semantics as strs_byte (slot 34 = 6 when unset).

Build note: the SLA frontend codegen rejects AT_BYTE nested as a SET_BYTE
argument; the run copy hoists the byte into a local first. Bare blocks and
if-else branches ending in an i32 call vs a unit store are rejected;
call sites bind results to locals. Frontend bisect evidence in round logs.

## Gates (all green, both backends)

- probes-58116 (new, 49 cases vs bjq: rc + stdout sha + stderr presence):
  49/49 pass. Covers duplicate keys (quad + hash paths, 100k pairs),
  nesting 128/129, escapes incl. surrogate pairs and lone surrogates,
  control bytes, raw/bad UTF-8, run-length boundaries 32/33/1000,
  whitespace mixes, number forms and rejects, trailing commas, unclosed
  containers/strings, two-value streams, 200k-element arrays.
- verify.py: 71 cells, 0 FAIL.
- probes-58028: 20/20. probes-57643: 68/68. probes-57643-boundary: 31/31.
- probes-57541: 78/78. probes-57385: 162/162. keys-probe-57215: RC 0.
- Differential sha equality vs bjq held in every pricing/reprice cell.

## Reprice (paired CPU, task-clock, 15 pairs, new vs prev asm)

obj_num length: paired med 0.830, sign 15/15 (new .3753 vs prev .4134)
obj_num keys|length: 0.937, sign 13/15 (1.0777 vs 1.1171)
obj_str length: 0.920, sign 12/15 (.4057 vs .4814)
arr_str length: 0.907, sign 10/15 (.1764 vs .1859)
arr_obj length: 0.768, sign 15/15 (.5819 vs .7110)
arr_nested length: 0.864, sign 14/15 (.1695 vs .1990)
Wall-clock reprice (reprice-58116.jsonl) agrees directionally; load
variance (bjq min/med spread 3x in one window) makes wall ratios
secondary. Parse floor after the segment: obj_num asm/llvm about 4.3
(wall min), still the largest remaining parse gap; the win is real but
incremental, as priced in 57954.

## Residuals registered

(1) node_new is still a call at every parse site; inlining it at the
string/number/array/object returns is the next parse-path candidate,
unpriced.
(2) dedupe FNV hash walks key bytes one at a time; a chunked hash needs
an unaligned-load ruling for the asm backend, unpriced.
(3) Scratch-capacity boundary equivalence (fewer than 3 slots left)
rests on the fallback-to-original-pushes construction, not on a probe:
reaching the 8388608 scratch cap needs a multi-million-pair input,
registered as argued-not-probed.
(4) arr_str CPU sign 10/15 with q75 1.041: weakest cell, gain there is
within noise; no win claimed for arr_str alone.

## Hark five self-checks

(1) Differential: bjq GT sha/rc per cell in probes-58116 (49/49),
verify (71, 0 FAIL), pricing and reprice grids (eq=True every cell);
author expectation not used as judge.
(2) Counterexample kinds: silent acceptance - malformed inputs in
probes-58116 (trailing commas, bad escapes, lone surrogates, control
bytes, leading zeros, unclosed containers) all match bjq rc/sha;
mistranslation - stdout sha equality on every valid cell incl. escapes,
UTF-8, duplicate-key last-wins; false rejection - valid edge forms
(128-deep nesting, 32/33-byte runs, whitespace mixes, number forms,
empty containers/keys) all accepted with GT-equal output.
(3) Corpus hygiene: probe inputs are hand-written cases plus seeded
generators (seed 58116); expected outputs are live bjq output per cell,
nothing copied from current sajq behavior.
(4) Harness in repo: all harnesses, jsonl readings, gate logs and this
file are committed on sajq-seg1-53354; third parties can rerun them.
(5) Claim surface: claims are the six paired-CPU cells above, each tied
to cpu-58116.jsonl; arr_str registered as noise-level; capacity
boundary registered as argued-not-probed; no claim beyond the cells.
