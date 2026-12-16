# sajq date segment implementation plan (prep, pending muse ruling)

Basis: RESULT-SAJQ-SEG3-DATE-GTPIN-53354.md (87 cells, bjq GT), checkpoint 84eab72.

## Scope
Four builtins: fromdate, fromdateiso8601 (alias), todate, todateiso8601 (alias).
Currently compile-time rejected on both backends; 87 DIFF cells expected.

## Model pinned by GT
- fromdate: parse ISO8601 string; field range check first (month 1-12, day 1-31,
  hour 0-23, minute 0-59, second 0-60); then civil-calendar rollover
  (Feb 31 -> Mar 3, Apr 31 -> May 1, second 60 -> next minute;
  9999-12-31T23:59:60 -> 253402300800, no upper re-check).
  Year 0000 accepted (leap), 0000-01-01 -> -62167219200.
- todate: bounds-check the raw numeric value against [-62135596800, 253402300799]
  first, then truncate toward zero; format UTC ISO8601.
  Asymmetry: year 0000 reachable via fromdate but rejected by todate.
- Type errors: five wording families (boolean/array/object/number/null) pinned
  verbatim for both directions; original input string embedded unescaped in
  error messages.

## Implementation steps (on ruling)
1. Lexer/parser: accept the four builtin names in primary position.
2. Runtime helpers in sajq.sla: days-from-civil / civil-from-days (proleptic
   Gregorian incl. year 0), ISO8601 parse with field checks then rollover via
   total-days arithmetic, ISO8601 format with zero padding.
3. Error paths: reuse pinned wording tables; embed raw input unescaped.
4. Probes: rerun seg3-date-gtpin.py 87 cells both backends; add counterexamples
   (silent acceptance: out-of-range fields must error; mistranslation: rollover
   edges; false rejection: 0000 year, second 60).
5. Full regression: op probes + verify cells; checkpoint commit same round.

## Risks
- f64 precision near bounds: todate raw-value check before truncation is pinned;
  keep arithmetic in f64 days (exact below 2^53, range is about 2.5e11 s, safe).
- Negative years / year over 9999 formatting: GT rejects via field/bounds checks;
  mirror exactly, no extra acceptance.
