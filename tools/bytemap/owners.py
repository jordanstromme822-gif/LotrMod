"""Owner of a page line (shared by page_cards.py and change_report.py; rom-writes.js has the same rule in JS):
a comment on the line itself naming a version (vNNN) or a tool (tools/...); else the comment block above it, read from
its first line down, so a block's headline (not a note at its end) names the feature."""
import re
NAME = re.compile(r'//.*?\b(v\d{2,3}[a-z]?\b[^.;]{0,80}|tools/[\w/.-]+)')
NAME_CONT = re.compile(r'\b(v\d{2,3}[a-z]?\b[^.;]{0,80}|tools/[\w/.-]+)')
IS_COMMENT = re.compile(r'\s*//')

def owner(src, i):
    """src = page lines, i = 0-based line index."""
    m = NAME.search(src[i]) if i < len(src) else None
    if m: return m.group(1).strip()
    j = i - 1
    while j >= 0 and j > i - 400:
        if IS_COMMENT.match(src[j]):
            top = j
            while top > 0 and IS_COMMENT.match(src[top - 1]): top -= 1
            for k in range(top, j + 1):
                m = NAME_CONT.search(src[k].split('//', 1)[1])
                if m: return m.group(1).strip()
            j = top - 1; continue
        j -= 1
    return 'line %d' % (i + 1)
