# -*- coding: utf-8 -*-
"""Regenerates manifest.json from the files in plugins/.

Usage (from the repo root):
    python tools/build_manifest.py

For every plugins/*.py file it reads pVersion from the code, computes the
SHA-256 and writes the entry. Display name, description and the core flag
come from plugins.json (optional per plugin).
"""

import hashlib
import json
import os
import re
import sys

OWNER = 'Zylodux'
REPO = 'PhBot-Tools'
BRANCH = 'main'

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGINS_DIR = os.path.join(ROOT, 'plugins')
META_PATH = os.path.join(ROOT, 'plugins.json')
MANIFEST_PATH = os.path.join(ROOT, 'manifest.json')
VERSION_RE = re.compile(r'^\s*pVersion\s*=\s*[\'"]([^\'"]+)[\'"]', re.MULTILINE)


def main():
    meta = {}
    if os.path.isfile(META_PATH):
        with open(META_PATH, 'r', encoding='utf-8') as meta_file:
            meta = json.load(meta_file)

    old = {}
    if os.path.isfile(MANIFEST_PATH):
        with open(MANIFEST_PATH, 'r', encoding='utf-8') as manifest_file:
            old = {p['id']: p for p in json.load(manifest_file).get('plugins', [])}

    entries = []
    errors = []
    for file_name in sorted(os.listdir(PLUGINS_DIR)):
        if not file_name.endswith('.py'):
            continue
        plugin_id = file_name[:-3]
        if not re.match(r'^[A-Za-z0-9_-]+$', plugin_id):
            errors.append('%s: file name may only contain letters, digits, _ and -' % file_name)
            continue
        with open(os.path.join(PLUGINS_DIR, file_name), 'rb') as plugin_file:
            data = plugin_file.read()
        match = VERSION_RE.search(data.decode('utf-8-sig', 'replace'))
        if not match:
            errors.append("%s: pVersion = '1.0.0' line is missing" % file_name)
            continue
        version = match.group(1).strip()
        digest = hashlib.sha256(data).hexdigest()

        previous = old.get(plugin_id)
        if previous and previous.get('sha256') != digest and previous.get('version') == version:
            errors.append('%s: code changed but pVersion is still %s, bump it' % (file_name, version))

        info = meta.get(plugin_id, {})
        entries.append({
            'id': plugin_id,
            'name': info.get('name', plugin_id),
            'description': info.get('description', ''),
            'core': bool(info.get('core', plugin_id == 'ZyloduxPluginManager')),
            'version': version,
            'install_path': file_name,
            'download_url': 'https://raw.githubusercontent.com/%s/%s/%s/plugins/%s' % (
                OWNER, REPO, BRANCH, file_name),
            'sha256': digest,
        })

    if errors:
        print('manifest.json was NOT written:')
        for error in errors:
            print('  - ' + error)
        sys.exit(1)

    with open(MANIFEST_PATH, 'w', encoding='utf-8', newline='\n') as manifest_file:
        json.dump({'schema_version': 1, 'plugins': entries}, manifest_file, indent=2, ensure_ascii=False)
        manifest_file.write('\n')
    for entry in entries:
        print('%-30s v%-10s %s' % (entry['id'], entry['version'], entry['sha256'][:12]))
    print('manifest.json updated (%d plugins).' % len(entries))


if __name__ == '__main__':
    main()
