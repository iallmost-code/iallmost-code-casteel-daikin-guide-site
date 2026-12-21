"""List what changed in the guide's readable text between two builds.

Usage:
  python scripts/review_changes.py OLD_index.html NEW_index.html

Prints each changed card with removed (-) and added (+) text, and flags
changes inside manual-quoted tables (fault charts, spec and switch tables),
which should match the printed manual word for word. Standard library only.
"""
import difflib
import html
import re
import sys


def cards(path):
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'<(script|style)\b.*?</\1>', ' ', s, flags=re.S)
    out = {}
    for m in re.finditer(r'<(details|section)\b([^>]*class="[^"]*ref-card[^"]*"[^>]*)>(.*?)</\1>', s, re.S):
        body = m.group(3)
        t = re.search(r'<summary[^>]*>(.*?)</summary>|fault-platform-label">(.*?)</div>', body, re.S)
        title = html.unescape(re.sub(r'<[^>]+>', '', (t.group(1) or t.group(2)) if t else '')).strip()[:110]
        rows = []
        for part in re.split(r'</(?:tr|li|p|h\d|summary|div)>', body):
            cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', part, re.S)
            if cells:
                txt = ' | '.join(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c))).strip() for c in cells)
                rows.append(('TABLE', txt))
            else:
                txt = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', part))).strip()
                if txt:
                    rows.append(('TEXT', txt))
        key = title or 'untitled'
        n = 2
        while key in out:
            key = f'{title} ({n})'
            n += 1
        out[key] = rows
    return out


def main(old_path, new_path):
    old, new = cards(old_path), cards(new_path)
    added = [k for k in new if k not in old]
    removed = [k for k in old if k not in new]
    flagged = 0
    for k in removed:
        print(f'\n### REMOVED CARD: {k}')
    for k in added:
        print(f'\n### NEW CARD: {k}')
        for kind, txt in new[k]:
            print(f'  + {txt}')
    for k in new:
        if k not in old or old[k] == new[k]:
            continue
        print(f'\n### CHANGED: {k}')
        a = [f'{kind}: {t}' for kind, t in old[k]]
        b = [f'{kind}: {t}' for kind, t in new[k]]
        for line in difflib.unified_diff(a, b, lineterm='', n=0):
            if line.startswith(('---', '+++', '@@')):
                continue
            mark = ''
            if line[1:].startswith('TABLE') and line[0] in '+-':
                mark = '   <-- table text changed: compare with the printed manual'
                flagged += 1
            print(f'  {line}{mark}')
    print(f'\nSummary: {len(added)} new, {len(removed)} removed, '
          f'{sum(1 for k in new if k in old and old[k] != new[k])} changed cards; '
          f'{flagged} table lines flagged.')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
