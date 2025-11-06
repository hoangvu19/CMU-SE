#!/usr/bin/env python3
"""
Merge `data/questions_clean.json` into `data/questions.json` with deduplication.

Dedupe key: normalized question text + choices (if MCQ). New IDs continue from
the max id in the canonical file (or start at 1).

Run from repo root: python tools/merge_clean_to_canon.py --mode append
Modes:
  append  - add only new questions
  overwrite - replace canonical with cleaned file (use with caution)
"""
import json
import re
from pathlib import Path
import argparse


def normalize_text(s: str) -> str:
    if s is None:
        return ''
    s = s.lower()
    s = re.sub(r'\s+', ' ', s)
    s = re.sub(r"[^a-z0-9\s]", '', s)
    s = s.strip()
    return s


def key_for(q: dict) -> str:
    qtext = normalize_text(q.get('question', ''))
    if q.get('type') == 'mcq':
        choices = q.get('choices', [])
        choices_norm = '|'.join([normalize_text(c) for c in choices])
        return f"mcq::{qtext}::{choices_norm}"
    else:
        return f"short::{qtext}"


def load_json(path: Path):
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding='utf-8'))


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def merge(mode: str):
    base = Path('data')
    clean_p = base / 'questions_clean.json'
    canon_p = base / 'questions.json'

    clean = load_json(clean_p)
    canon = load_json(canon_p)

    if mode == 'overwrite':
        # simply write cleaned file to canonical
        for i, q in enumerate(clean, start=1):
            q['id'] = i
        save_json(canon_p, clean)
        print(f'Overwrote {canon_p} with {len(clean)} items from {clean_p}')
        return

    # append mode with dedupe
    existing_keys = {key_for(q): q for q in canon}
    next_id = 1
    if canon:
        max_id = max((q.get('id') or 0) for q in canon)
        next_id = max_id + 1

    added = 0
    for q in clean:
        k = key_for(q)
        if k in existing_keys:
            continue
        q['id'] = next_id
        next_id += 1
        canon.append(q)
        existing_keys[k] = q
        added += 1

    save_json(canon_p, canon)
    print(f'Appended {added} new questions to {canon_p} (total now {len(canon)})')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['append', 'overwrite'], default='append')
    args = parser.parse_args()
    merge(args.mode)


if __name__ == '__main__':
    main()
