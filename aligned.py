"""Conservative borderless table recognition using whole words and recurring alignment."""
from statistics import median


def _rows(page):
    words = page.dedupe_chars().extract_words(x_tolerance=2, y_tolerance=3)
    lines = []
    for w in sorted(words, key=lambda w: ((w["top"] + w["bottom"])/2, w["x0"])):
        y = (w["top"] + w["bottom"])/2
        if lines and abs(y-lines[-1][0]) <= 3:
            lines[-1][1].append(w)
        else:
            lines.append((y, [w]))
    out = []
    for y, words in lines:
        height = median(w["bottom"]-w["top"] for w in words)
        gap = max(7, height*0.85)
        chunks = []
        for w in sorted(words, key=lambda w: w["x0"]):
            if chunks and w["x0"]-chunks[-1][1] < gap:
                x0, x1, value = chunks[-1]
                chunks[-1] = (x0,max(x1,w["x1"]),value+" "+w["text"])
            else:
                chunks.append((w["x0"],w["x1"],w["text"]))
        out.append((y, height, chunks))
    return out


def _match(a,b):
    if len(a)!=len(b) or len(a)<2:
        return False
    # A column may be left-aligned or right-aligned (e.g. numeric values).
    return all(min(abs(x[0]-y[0]),abs(x[1]-y[1]))<=4 for x,y in zip(a,b))


def _numeric(s):
    return any(c.isdigit() for c in s) and all(c.isdigit() or c in ".,-+%$€£₩ ()" for c in s)


def extract_aligned(page):
    """Return grids and a count of unassigned text lines, not a confidence score.

    Require at least three consecutive, aligned, populated rows. This recognizes
    regular single-line tables; it does not infer missing/wrapped cells blindly.
    """
    rows=_rows(page)
    runs=[]
    start=0
    while start < len(rows):
        y,h,anchor=rows[start]
        if len(anchor)<2:
            start+=1
            continue
        end=start+1
        while end<len(rows):
            prev=rows[end-1]
            cur=rows[end]
            if cur[0]-prev[0]>max(36,4*max(prev[1],cur[1])):
                break
            if not _match(anchor,cur[2]):
                break
            end+=1
        if end-start>=3:
            grid=[[c[2] for c in row[2]] for row in rows[start:end]]
            # Avoid interpreting repeated multi-column prose as a table.
            # Text-only tables remain possible when cells are short.
            short=sum(len(v.split())<=5 for r in grid for v in r)
            if any(_numeric(v) for r in grid for v in r) or short >= .85*sum(map(len,grid)):
                runs.append((start,end,grid))
                start=end
                continue
        start+=1
    # A sparse or irregular row may be left outside a detected region. Never
    # claim all source text was converted; expose the omitted lines to reviewers.
    used={i for a,b,_ in runs for i in range(a,b)}
    outside=[" | ".join(c[2] for c in row[2]) for i,row in enumerate(rows) if i not in used]
    return [g for _,_,g in runs], outside
