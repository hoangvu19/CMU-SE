#!/usr/bin/env python3
"""
Check synchronization between raw import text and parsed JSON files.

Outputs counts and simple mismatch diagnostics to help verify the import.
"""
import re
import json
from pathlib import Path


def load_text(p: Path):
    if not p.exists():
        return ''
    return p.read_text(encoding='utf-8')


def load_json(p: Path):
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except Exception as e:
        print(f'Failed to parse JSON from {p}: {e}')
        return None


def main():
    base = Path('data')
    raw = base / 'import_raw.txt'
    clean = base / 'questions_clean.json'
    canon = base / 'questions.json'

    raw_text = load_text(raw)
    clean_json = load_json(clean) or []
    canon_json = load_json(canon)

    qnum_count = len(re.findall(r'^\s*\d+\.', raw_text, flags=re.M))
    starred_choices = len(re.findall(r'(?m)^\s*\*[A-Da-d]\.\s', raw_text))
    inline_star_marks = len(re.findall(r'\*\s?[A-Da-d]\.', raw_text))

    parsed_count = len(clean_json)
    mcq_count = sum(1 for q in clean_json if q.get('type') == 'mcq')
    mcq_with_answer = sum(1 for q in clean_json if q.get('type') == 'mcq' and q.get('answer') is not None)
    mcq_ambiguous = mcq_count - mcq_with_answer

    canon_count = len(canon_json) if isinstance(canon_json, list) else 0

    print('SYNC REPORT')
    print('----------')
    print(f'raw import file: {raw} (exists={raw.exists()})')
    print(f'question-number markers found in raw text: {qnum_count}')
    print(f'lines starting with "*A.|*B.|*C.|*D.": {starred_choices}')
    print(f'inline star patterns (e.g. "* A."): {inline_star_marks}')
    print()
    print(f'parsed file: {clean} (exists={clean.exists()})')
    print(f'parsed question count: {parsed_count}')
    print(f' parsed MCQs: {mcq_count}')
    print(f' MCQs with detected answer: {mcq_with_answer}')
    print(f' MCQs ambiguous (no detected answer): {mcq_ambiguous}')
    print()
    print(f'app dataset: {canon} (exists={canon.exists()})')
    print(f' canonical dataset question count: {canon_count}')

    # Quick sanity checks
    if qnum_count and parsed_count:
        if parsed_count >= qnum_count:
            print('\nNote: parsed_count >= question-number markers; seems OK or parser split more aggressively.')
        else:
            print('\nWarning: fewer parsed questions than numbered markers in raw text -- parser may have missed items.')

    if starred_choices and mcq_with_answer == 0:
        print('\nObservation: raw has explicit starred choices but parsed MCQs have no detected answers. Parser may have stripped stars during splitting.')


if __name__ == '__main__':
    main()
