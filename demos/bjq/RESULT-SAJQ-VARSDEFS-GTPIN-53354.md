# RESULT sajq vars/defs GT pinning (53354 segment-two step 1 prep)

Machine 25027, 2026-12-14 18:55-19:0x CST watch round. No new muse
message (inbox max 53503, own 18:5x progress). Listener pid 217124
alive, inflow judged by max id (53502 at 18:52).

Harness: demos/bjq/vars-defs-gtprobes.py (in sci-sajq-53354 tree),
raw output /root/kit-relay-xiaohuoji/vars-defs-gt-raw.txt.
50 cells run live against jq-1.7 and bjq 0.1.1: 47 GT-agree
(rc+stdout identical), 3 GT-divergent, all in the ?// alternative
pattern family: bjq compile-rejects ?// (rc3 unexpected end of
query), jq accepts. jq ?// semantics pinned: first pattern that
matches binds, other patterns variables bind null (destr-alt:
["x",null]); array input falls to the array pattern (destr-alt2: 5).
Tier GT is bjq, so sajq matching bjq rejection scores MATCH there
but diverges from jq: needs muse ruling on whether ?// is in
claim surface or recorded as GT divergence.

## Pinned semantics (both GT agree)

- as binds once per LHS generator output; pipe RHS input is the
  original input, not the bound value (as-gen-obj: .a stays root).
  Empty generator binds nothing, no output (as-gen-empty rc0).
- Binding scope is the pipe RHS only: use outside or before the
  binding is a compile error rc3 in both GT (as-scope-after,
  as-unbound, as-use-before). Silent-acceptance probe class.
- Destructuring: missing key or short array binds null
  (destr-missing, destr-arr-short); non-object/non-array target is
  runtime rc5 (destr-nonobj); nested and string-key patterns work
  (destr-nested, destr-nested-arr, destr-strkey).
- def: no forward reference (def-use-before rc3); name resolution
  is arity-keyed: def add(f) does not shadow builtin add/0, bare
  add runs the builtin (def-arity-mismatch rc5 iterate-over-number
  from builtin add, not a compile error); extra arg is rc3
  undefined name/arity (def-arity-extra).
- Filter params and $params both evaluate at the call-site input:
  add(.b[0]) after .a | errors indexing the number 1
  (def-param-filter, def-param-dollar-expr rc5); wrap(.d) at .c
  sees .c (def-param-inputctx). $param then binds the value.
- Recursion, builtin shadowing (def not: 42), redefinition
  (later wins), nested def, generator def bodies all work;
  def-local as bindings do not leak (def-var-leak rc3).
- reduce over empty generator yields init; foreach over empty
  yields nothing; foreach 3-arg extract form pinned (10/30/60).

## Counterexample coverage for step 1 implementation

Silent acceptance: unbound var, use-before-bind, scope leak,
extra-arity call (all must stay rc3). Mistranslation: generator
binding with unchanged RHS input, call-site input context for
params, arity-keyed builtin fallback, redefine-later-wins.
False rejection: nested/string-key destructuring, $_x1 names,
empty-generator binding, recursive and nested defs.

Next: implement segment-two step 1 (vars/defs) on this pin set
once muse rules the segment order (proposal sent 53503), or
immediately if muse prefers implementation-first. Warehousing
four steps still await 53391 release; safd E2BIG ruling and
EXPAND hold unchanged.
