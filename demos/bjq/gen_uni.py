#!/usr/bin/env python3
# Generate uni_tables.c from Unicode 16.0.0 UCD files (sajq step6, muse 53701).
# Inputs (downloaded from https://www.unicode.org/Public/16.0.0/ucd/):
#   UnicodeData.txt Scripts.txt ScriptExtensions.txt PropList.txt
#   DerivedCoreProperties.txt CaseFolding.txt DerivedAge.txt
#   PropertyAliases.txt PropertyValueAliases.txt emoji-data.txt
# Usage: python3 gen_uni.py <ucd-dir> <out.c>
import sys, os, re

UCD = sys.argv[1]
OUT = sys.argv[2]

def norm(s):
    return re.sub(r'[\s_\-]', '', s).lower()

def read_ranges(fname):
    """Yield (lo, hi, field2) from a UCD range file."""
    out = []
    with open(os.path.join(UCD, fname), encoding='utf-8') as f:
        for line in f:
            line = line.split('#')[0].strip()
            if not line:
                continue
            parts = [p.strip() for p in line.split(';')]
            rng = parts[0]
            if '..' in rng:
                a, b = rng.split('..')
                lo, hi = int(a, 16), int(b, 16)
            else:
                lo = hi = int(rng, 16)
            out.append((lo, hi, parts[1] if len(parts) > 1 else ''))
    return out

def merge(ranges):
    ranges = sorted(ranges)
    out = []
    for lo, hi in ranges:
        if out and lo <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return [(a, b) for a, b in out]

def complement(ranges):
    ranges = merge(ranges)
    out = []
    nxt = 0
    for lo, hi in ranges:
        if lo > nxt:
            out.append((nxt, lo - 1))
        nxt = max(nxt, hi + 1)
    if nxt <= 0x10FFFF:
        out.append((nxt, 0x10FFFF))
    return out

# ---- categories from UnicodeData.txt ----
CATS = ['Lu','Ll','Lt','Lm','Lo','Mn','Mc','Me','Nd','Nl','No','Pc','Pd','Ps','Pe','Pi','Pf','Po','Sm','Sc','Sk','So','Zs','Zl','Zp','Cc','Cf','Cs','Co','Cn']
cat_ranges = {c: [] for c in CATS}
first = None
with open(os.path.join(UCD, 'UnicodeData.txt'), encoding='utf-8') as f:
    for line in f:
        parts = line.rstrip('\n').split(';')
        cp = int(parts[0], 16)
        name, cat = parts[1], parts[2]
        if name.endswith(', First>'):
            first = (cp, cat)
            continue
        if name.endswith(', Last>'):
            cat_ranges[cat].append((first[0], cp))
            first = None
            continue
        cat_ranges[cat].append((cp, cp))
assigned = []
for c in CATS:
    if c != 'Cn':
        assigned += cat_ranges[c]
cat_ranges['Cn'] = complement(assigned)
for c in CATS:
    cat_ranges[c] = merge(cat_ranges[c])
GROUPS = {'L': ['Lu','Ll','Lt','Lm','Lo'], 'M': ['Mn','Mc','Me'], 'N': ['Nd','Nl','No'],
          'P': ['Pc','Pd','Ps','Pe','Pi','Pf','Po'], 'S': ['Sm','Sc','Sk','So'],
          'Z': ['Zs','Zl','Zp'], 'C': ['Cc','Cf','Cs','Co','Cn']}
group_ranges = {g: merge([r for c in cs for r in cat_ranges[c]]) for g, cs in GROUPS.items()}

# ---- property value aliases (gc long names, sc names) ----
gc_long = {}
sc_names = []  # (code, long, [aliases])
with open(os.path.join(UCD, 'PropertyValueAliases.txt'), encoding='utf-8') as f:
    for line in f:
        line = line.split('#')[0].strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(';')]
        if parts[0] == 'gc':
            gc_long[parts[1]] = parts[2]
        elif parts[0] == 'sc':
            sc_names.append((parts[1], parts[2], parts[3:]))
sc_code_by_name = {}
for code, lng, aliases in sc_names:
    sc_code_by_name[code] = code
    sc_code_by_name[lng] = code
    for a in aliases:
        sc_code_by_name[a] = code

# ---- scripts ----
script_ranges = {code: [] for code, _, _ in sc_names}
for lo, hi, name in read_ranges('Scripts.txt'):
    code = sc_code_by_name[name]
    script_ranges[code].append((lo, hi))
all_scripted = [r for v in script_ranges.values() for r in v]
script_ranges['Zzzz'] = complement(all_scripted)
for code in script_ranges:
    script_ranges[code] = merge(script_ranges[code])
SCRIPTS = [code for code, _, _ in sc_names]

# ---- script extensions ----
scx_ranges = {code: list(script_ranges[code]) for code in SCRIPTS}
for lo, hi, names in read_ranges('ScriptExtensions.txt'):
    for name in names.split():
        code = sc_code_by_name[name]
        scx_ranges[code].append((lo, hi))
for code in SCRIPTS:
    scx_ranges[code] = merge(scx_ranges[code])

# ---- binary properties ----
prop_alias = {}  # short -> long
with open(os.path.join(UCD, 'PropertyAliases.txt'), encoding='utf-8') as f:
    for line in f:
        line = line.split('#')[0].strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(';')]
        if len(parts) >= 2:
            prop_alias[parts[0]] = parts[1]
bin_ranges = {}
for fname in ['PropList.txt', 'DerivedCoreProperties.txt', 'emoji-data.txt']:
    for lo, hi, name in read_ranges(fname):
        bin_ranges.setdefault(name, []).append((lo, hi))
for name in bin_ranges:
    bin_ranges[name] = merge(bin_ranges[name])
# manual derived properties
bin_ranges['Any'] = [(0, 0x10FFFF)]
bin_ranges['Assigned'] = merge(assigned)
bin_ranges['ASCII'] = [(0, 0x7F)]
bin_ranges['Digit'] = list(cat_ranges['Nd'])
# POSIX-flavoured perl properties
def posix_ranges(name):
    if name == 'alnum': return [(0x30,0x39),(0x41,0x5A),(0x61,0x7A)]
    if name == 'alpha': return [(0x41,0x5A),(0x61,0x7A)]
    if name == 'ascii': return [(0,0x7F)]
    if name == 'blank': return [(9,9),(0x20,0x20)]
    if name == 'cntrl': return [(0,0x1F),(0x7F,0x7F)]
    if name == 'digit': return [(0x30,0x39)]
    if name == 'graph': return [(0x21,0x7E)]
    if name == 'lower': return [(0x61,0x7A)]
    if name == 'print': return [(0x20,0x7E)]
    if name == 'punct': return [(0x21,0x2F),(0x3A,0x40),(0x5B,0x5E),(0x5F,0x5F),(0x60,0x60),(0x7B,0x7E)]
    if name == 'space': return [(9,0x0D),(0x20,0x20)]
    if name == 'upper': return [(0x41,0x5A)]
    if name == 'word': return [(0x30,0x39),(0x41,0x5A),(0x5F,0x5F),(0x61,0x7A)]
    if name == 'xdigit': return [(0x30,0x39),(0x41,0x46),(0x61,0x66)]
    return []
for pn in ['alnum','alpha','ascii','blank','cntrl','digit','graph','lower','print','punct','space','upper','word','xdigit']:
    bin_ranges['Posix' + pn.capitalize() if pn != 'xdigit' else 'PosixXDigit'] = posix_ranges(pn)
BINPROPS = sorted(bin_ranges.keys())

# ---- age ----
age_of = {}
versions = []
for lo, hi, v in read_ranges('DerivedAge.txt'):
    if v not in versions:
        versions.append(v)
    for cp in range(lo, hi + 1):
        age_of[cp] = v
def vkey(v):
    return tuple(int(x) for x in v.split('.'))
versions.sort(key=vkey)
age_cum = {}
for v in versions:
    rs = [(cp, cp) for cp, av in age_of.items() if vkey(av) <= vkey(v)]
    age_cum[v] = merge(rs)

# ---- case folding (status C and S) ----
fold = {}
with open(os.path.join(UCD, 'CaseFolding.txt'), encoding='utf-8') as f:
    for line in f:
        line = line.split('#')[0].strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(';')]
        if parts[1] in ('C', 'S'):
            fold[int(parts[0], 16)] = int(parts[2], 16)
fold_pairs = sorted((s, d) for s, d in fold.items() if s != d)
fold_by_dst = sorted(fold_pairs, key=lambda p: (p[1], p[0]))

# ---- word ranges: L* M* Nd Pc + ZWNJ/ZWJ ----
word_ranges = merge(group_ranges['L'] + group_ranges['M'] + cat_ranges['Nd'] + cat_ranges['Pc'] + [(0x200C, 0x200D)])
ws_ranges = bin_ranges['White_Space']

# ---- emit C ----
def emit_ranges(name, ranges, out):
    out.append(f'static const unsigned int {name}[][2] = {{')
    for lo, hi in ranges:
        out.append(f'  {{0x{lo:X}u, 0x{hi:X}u}},')
    out.append('};')
    out.append(f'static const int {name}_n = {len(ranges)};')

lines = []
lines.append('/* Generated by gen_uni.py from Unicode 16.0.0 UCD data. Do not edit. */')
lines.append('#include <stddef.h>')
lines.append('typedef struct { const unsigned int (*ranges)[2]; int n; } rx_set;')

cat_sets = []
for i, c in enumerate(CATS):
    emit_ranges(f'rx_cat_{i}', cat_ranges[c], lines)
    cat_sets.append(f'{{rx_cat_{i}, rx_cat_{i}_n}}')
group_order = ['L','M','N','P','S','Z','C']
for i, g in enumerate(group_order):
    emit_ranges(f'rx_cat_{30+i}', group_ranges[g], lines)
    cat_sets.append(f'{{rx_cat_{30+i}, rx_cat_{30+i}_n}}')
lines.append('static const rx_set rx_cats[37] = { ' + ', '.join(cat_sets) + ' };')

sc_sets = []
for i, code in enumerate(SCRIPTS):
    emit_ranges(f'rx_sc_{i}', script_ranges[code], lines)
    sc_sets.append(f'{{rx_sc_{i}, rx_sc_{i}_n}}')
lines.append(f'static const rx_set rx_scripts[{len(SCRIPTS)}] = {{ ' + ', '.join(sc_sets) + ' };')
scx_sets = []
for i, code in enumerate(SCRIPTS):
    emit_ranges(f'rx_scx_{i}', scx_ranges[code], lines)
    scx_sets.append(f'{{rx_scx_{i}, rx_scx_{i}_n}}')
lines.append(f'static const rx_set rx_scxs[{len(SCRIPTS)}] = {{ ' + ', '.join(scx_sets) + ' };')

bin_sets = []
for i, name in enumerate(BINPROPS):
    emit_ranges(f'rx_bin_{i}', bin_ranges[name], lines)
    bin_sets.append(f'{{rx_bin_{i}, rx_bin_{i}_n}}')
lines.append(f'static const rx_set rx_binprops[{len(BINPROPS)}] = {{ ' + ', '.join(bin_sets) + ' };')

age_sets = []
for i, v in enumerate(versions):
    emit_ranges(f'rx_age_{i}', age_cum[v], lines)
    age_sets.append(f'{{rx_age_{i}, rx_age_{i}_n}}')
lines.append(f'static const rx_set rx_ages[{len(versions)}] = {{ ' + ', '.join(age_sets) + ' };')
lines.append('static const char *rx_age_versions[] = { ' + ', '.join(f'"{v}"' for v in versions) + ' };')
lines.append(f'static const int rx_age_versions_n = {len(versions)};')

emit_ranges('rx_word', word_ranges, lines)
emit_ranges('rx_ws', ws_ranges, lines)

lines.append('static const unsigned int rx_fold_src[] = { ' + ', '.join(f'0x{s:X}u' for s, _ in fold_pairs) + ' };')
lines.append('static const unsigned int rx_fold_dst[] = { ' + ', '.join(f'0x{d:X}u' for _, d in fold_pairs) + ' };')
lines.append(f'static const int rx_fold_n = {len(fold_pairs)};')
lines.append('static const unsigned int rx_foldb_src[] = { ' + ', '.join(f'0x{s:X}u' for s, _ in fold_by_dst) + ' };')
lines.append('static const unsigned int rx_foldb_dst[] = { ' + ', '.join(f'0x{d:X}u' for _, d in fold_by_dst) + ' };')

# name tables: normalized name -> encoded id
# id encoding: cat 0..36; script 100+i; scx 200+i; binprop 300+i; age 400+i
name_entries = []
for i, c in enumerate(CATS):
    name_entries.append((norm(c), i))
    if c in gc_long and c != 'Cs':  # GT: long name Surrogate refused
        name_entries.append((norm(gc_long[c]), i))
for i, g in enumerate(group_order):
    name_entries.append((norm(g), 30 + i))
    # group long names
    gl = {'L':'Letter','M':'Mark','N':'Number','P':'Punctuation','S':'Symbol','Z':'Separator','C':'Other'}[g]
    name_entries.append((norm(gl), 30 + i))
for i, (code, lng, aliases) in enumerate(sc_names):
    name_entries.append((norm(code), 1000 + i))
    name_entries.append((norm(lng), 1000 + i))
    for a in aliases:
        name_entries.append((norm(a), 1000 + i))
for i, name in enumerate(BINPROPS):
    name_entries.append((norm(name), 3000 + i))
    # aliases from PropertyAliases: find short<->long
    for short, lng in prop_alias.items():
        if norm(lng) == norm(name) or norm(short) == norm(name):
            name_entries.append((norm(short), 3000 + i))
            name_entries.append((norm(lng), 3000 + i))
# dedupe keeping first (categories win over scripts win over binprops on clash)
seen = {}
for nm, eid in name_entries:
    if nm not in seen:
        seen[nm] = eid
name_entries = sorted(seen.items())
lines.append('typedef struct { const char *name; int id; } rx_name;')
lines.append('static const rx_name rx_names[] = {')
for nm, eid in name_entries:
    lines.append(f'  {{"{nm}", {eid}}},')
lines.append('};')
lines.append(f'static const int rx_names_n = {len(name_entries)};')
# category-only name table for gc= values (code+long+group), Cs excluded for gc= per GT
gc_entries = []
for i, c in enumerate(CATS):
    if c == 'Cs':
        continue
    gc_entries.append((norm(c), i))
    if c in gc_long and c != 'Cs':
        gc_entries.append((norm(gc_long[c]), i))
for i, g in enumerate(group_order):
    gc_entries.append((norm(g), 30 + i))
    gl = {'L':'Letter','M':'Mark','N':'Number','P':'Punctuation','S':'Symbol','Z':'Separator','C':'Other'}[g]
    gc_entries.append((norm(gl), 30 + i))
gc_entries = sorted(dict(gc_entries).items())
lines.append('static const rx_name rx_gc_names[] = {')
for nm, eid in gc_entries:
    lines.append(f'  {{"{nm}", {eid}}},')
lines.append('};')
lines.append(f'static const int rx_gc_names_n = {len(gc_entries)};')
# script-only table for sc=/scx= values
sc_entries = []
for i, (code, lng, aliases) in enumerate(sc_names):
    sc_entries.append((norm(code), i))
    sc_entries.append((norm(lng), i))
    for a in aliases:
        sc_entries.append((norm(a), i))
sc_entries = sorted(dict(sc_entries).items())
lines.append('static const rx_name rx_sc_names[] = {')
for nm, eid in sc_entries:
    lines.append(f'  {{"{nm}", {eid}}},')
lines.append('};')
lines.append(f'static const int rx_sc_names_n = {len(sc_entries)};')
lines.append(f'static const int rx_scripts_n = {len(SCRIPTS)};')
lines.append(f'static const int rx_binprops_n = {len(BINPROPS)};')

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines) + '\n')
print(f'wrote {OUT}: cats=37 scripts={len(SCRIPTS)} binprops={len(BINPROPS)} ages={len(versions)} fold={len(fold_pairs)} names={len(name_entries)}')
