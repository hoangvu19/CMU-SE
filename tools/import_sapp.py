#!/usr/bin/env python3
"""
Improved importer for SAPP exam text.

This script reads data/import_raw.txt and attempts to split the file into
individual question blocks using numbered question markers (e.g. "1. (0.200 point)").
It then parses each block for MCQ choices (A-D) and optional answer markers
or explicit "Đáp án / Answer" lines. Results are written to
data/questions_clean.json.

This is still best-effort: if the pasted text lacks clear numbering or
line breaks, some questions may need manual cleanup.
"""

import re
import json
from pathlib import Path


def find_question_blocks(text):
    # Normalize common separators and ensure question numbers are at line starts
    text = text.replace('\r\n', '\n')
    # Insert newline before question numbers like '1. (' or '12. ('
    text = re.sub(r"(?m)(?<!\n)(\s*)(\d+)\.\s*\(", r"\n\2.(", text)

    # Capture blocks starting with a number+dot until the next number+dot or EOF.
    pattern = re.compile(r'(?ms)^(\s*\d+\..*?)(?=^\s*\d+\.|\Z)', re.MULTILINE)
    blocks = [m.group(1).strip() for m in pattern.finditer(text)]
    # Fallback: if no blocks found, return the whole text as one block
    if not blocks:
        return [text.strip()]
    return blocks


def extract_choices_and_answer(lines):
    choices = []
    answer_idx = None
    # Look for lines that start with A. B. C. D. or *A. etc.
    for ln in lines:
        ln_strip = ln.strip()
        m = re.match(r"^\*?([A-Da-d])\.\s*(.*)$", ln_strip)
        if m:
            label = m.group(1).upper()
            text = m.group(2).strip()
            idx = ord(label) - 65
            # Ensure choices list length
            while len(choices) <= idx:
                choices.append('')
            choices[idx] = text
            # mark as answer if the original line contains a star before/near the label
            if '*' in ln:
                answer_idx = idx

    # If choices found but some are empty, compress contiguous choices
    choices = [c for c in choices if c]
    return choices, answer_idx


def parse_block(block):
    # Split block into lines and look for A-D choices and an answer line
    lines = [l.rstrip() for l in block.splitlines() if l.strip()]
    if not lines:
        return None

    # The first line usually contains the question number and possibly the question text
    # Remove leading question number like '1.' from first line for question text
    first = re.sub(r'^\s*\d+\.\s*', '', lines[0])
    q_lines = [first]
    tail = lines[1:]

    # If the block contains many choices on the same line, split them
    expanded = []
    for ln in tail:
        # split when patterns like 'A. ... B. ... C. ...' appear in a single line
        if re.search(r'\bA\.|\bB\.|\bC\.|\bD\.', ln):
            parts = re.split(r'(?=[A-Da-d]\.\s)', ln)
            expanded.extend([p.strip() for p in parts if p.strip()])
        else:
            expanded.append(ln)

    # Extract choices and possible answer marker
    # If splitting produced lone '*' tokens (star on its own line), merge them
    merged = []
    i = 0
    while i < len(expanded):
        cur = expanded[i]
        if cur.strip() == '*' and i + 1 < len(expanded):
            merged.append('*' + expanded[i + 1])
            i += 2
        else:
            merged.append(cur)
            i += 1
    expanded = merged

    choices, answer_idx = extract_choices_and_answer(expanded)

    # Try to locate an explicit answer line like 'Đáp án: B' or 'Answer: C'
    short_answer = ''
    for ln in expanded:
        m = re.match(r'^(?:Đáp án|Answer)\s*[:\-]?\s*(.*)$', ln, flags=re.I)
        if m:
            val = m.group(1).strip()
            if re.match(r'^[A-Da-d]$', val):
                answer_idx = ord(val.upper()) - 65
            else:
                short_answer = val

    # Any non-choice lines after the first that are not choices are appended to question text
    for ln in expanded:
        if not re.match(r'^\*?[A-Da-d]\.\s*', ln) and not re.match(r'^(?:Đáp án|Answer)\b', ln, flags=re.I):
            q_lines.append(ln)

    qtext = ' '.join(q_lines).strip()
    if choices:
        return {
            'type': 'mcq',
            'question': qtext,
            'choices': choices,
            'answer': (answer_idx if answer_idx is not None else None),
            'shortAnswer': short_answer or None,
        }
    else:
        return {'type': 'short', 'question': qtext, 'shortAnswer': short_answer}


def main():
    src = Path('data') / 'import_raw.txt'
    if not src.exists():
        print('Place the raw exam text into', src, 'and re-run this script.')
        return
    text = src.read_text(encoding='utf-8')
    blocks = find_question_blocks(text)
    out = []
    idc = 1
    ambiguous = 0
    for b in blocks:
        parsed = parse_block(b)
        if not parsed:
            continue
        parsed['id'] = idc
        idc += 1
        if parsed.get('type') == 'mcq' and parsed.get('answer') is None:
            ambiguous += 1
        out.append(parsed)

    target = Path('data') / 'questions_clean.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f'Wrote {len(out)} questions to {target} (ambiguous MCQ without marked answer: {ambiguous})')


if __name__ == '__main__':
    main()
