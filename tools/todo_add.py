"""Add an item to the admin To-do list (admin/todo.json).

Run by the "To-do add" workflow, which the Add box on /admin/todo.html starts.
Usage: todo_add.py SECTION_NAME TEXT [NOTE]
Ids are never reused, so checkmarks saved in a browser stay on the right item.
"""
import json
import os
import sys

PATH = os.path.join(os.path.dirname(__file__), '..', 'admin', 'todo.json')


def main():
    section, text = sys.argv[1].strip(), ' '.join(sys.argv[2].split())
    note = ' '.join(sys.argv[3].split()) if len(sys.argv) > 3 else ''
    if not text:
        sys.exit('Empty to-do')
    with open(PATH, encoding='utf-8') as f:
        data = json.load(f)
    secs = data['sections']
    sec = next((s for s in secs if s['name'].lower() == section.lower()), None)
    if sec is None:
        sec = next(s for s in secs if s['name'] == 'Ideas for later')
    if any(it['t'] == text for it in sec['items']):
        print('Already on the list')
        return
    used = {it['id'] for s in secs for it in s['items']}
    n = len(sec['items'])
    while f"{sec['id']}{n}" in used:
        n += 1
    item = {'id': f"{sec['id']}{n}", 't': text[:500]}
    if note:
        item['n'] = note[:1000]
    sec['items'].append(item)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('Added', item['id'], 'to', sec['name'])


if __name__ == '__main__':
    main()
