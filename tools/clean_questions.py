import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data' / 'questions.json'
OUT = Path(__file__).resolve().parent.parent / 'data' / 'questions_clean.json'

def normalize(s):
    if s is None: return ''
    s = re.sub(r"\s+", " ", s.strip()).lower()
    return s

def is_short_match(short, choices):
    if not short: return False
    ns = normalize(short)
    for c in choices:
        if normalize(c) == ns:
            return True
    return False

def is_long_explanation(s):
    if not s: return False
    if '\n' in s: return True
    if len(s.split()) > 30: return True
    # also consider presence of punctuation and multiple sentences
    if '.' in s and len(s) > 80:
        return True
    return False

def main():
    j = json.loads(DATA.read_text(encoding='utf-8'))
    out = []
    next_id = max([q.get('id',0) for q in j]) + 1
    moved = 0
    removed_short = 0
    for q in j:
        q = dict(q)  # copy
        if q.get('type') == 'mcq':
            short = q.get('shortAnswer')
            choices = q.get('choices') or []
            # If short exactly matches a choice, remove to avoid duplication
            if is_short_match(short, choices):
                q.pop('shortAnswer', None)
                removed_short += 1
            else:
                # If it's a long explanation, move it to a new short question
                if is_long_explanation(short):
                    newq = {
                        'id': next_id,
                        'type': 'short',
                        'question': q.get('question') + ' (Giải thích / Đáp án chi tiết)',
                        'shortAnswer': short
                    }
                    next_id += 1
                    out.append(q)
                    out.append(newq)
                    moved += 1
                    # remove the explanation from original mcq
                    q.pop('shortAnswer', None)
                    continue
        out.append(q)

    # write out and print summary
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Wrote {OUT} ({len(out)} questions). moved_explanations={moved}, removed_short_matches={removed_short}')

if __name__ == '__main__':
    main()
