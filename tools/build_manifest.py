# -*- coding: utf-8 -*-
"""Regenerates manifest.json and the plugin table in README.md.

Usage (from the repo root):
    python tools/build_manifest.py

Layout expected for every plugin:
    plugins/<PluginId>/<PluginId>.py    must contain:  pVersion = 'x.y.z'
    plugins/<PluginId>/changelog.md     must contain:  ## vx.y.z

Display name, description and the core flag come from plugins.json.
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
README_PATH = os.path.join(ROOT, 'README.md')

TABLE_START = '<!-- PLUGIN_TABLE_START -->'
TABLE_END = '<!-- PLUGIN_TABLE_END -->'

VERSION_RE = re.compile(r'^\s*pVersion\s*=\s*[\'"]([^\'"]+)[\'"]', re.MULTILINE)
ID_RE = re.compile(r'^[A-Za-z0-9_-]+$')


def read_json(path, default):
    if not os.path.isfile(path):
        return default
    with open(path, 'r', encoding='utf-8') as handle:
        return json.load(handle)


def release_notes(changelog, version):
    """Returns the body of the '## v<version>' section, or None."""
    pattern = re.compile(r'^##\s+v?%s\s*$' % re.escape(version), re.MULTILINE)
    match = pattern.search(changelog)
    if not match:
        return None
    rest = changelog[match.end():]
    following = re.search(r'^##\s', rest, re.MULTILINE)
    return (rest[:following.start()] if following else rest).strip()


def collect(errors):
    meta = read_json(META_PATH, {})
    previous = {p['id']: p for p in read_json(MANIFEST_PATH, {}).get('plugins', [])}
    entries = []

    for plugin_id in sorted(os.listdir(PLUGINS_DIR)):
        folder = os.path.join(PLUGINS_DIR, plugin_id)
        if not os.path.isdir(folder) or plugin_id.startswith(('.', '_')):
            continue
        if not ID_RE.match(plugin_id):
            errors.append('%s: folder name may only contain letters, digits, _ and -' % plugin_id)
            continue

        source_path = os.path.join(folder, plugin_id + '.py')
        changelog_path = os.path.join(folder, 'changelog.md')
        if not os.path.isfile(source_path):
            errors.append('%s: %s.py is missing' % (plugin_id, plugin_id))
            continue

        with open(source_path, 'rb') as handle:
            data = handle.read()
        found = VERSION_RE.search(data.decode('utf-8-sig', 'replace'))
        if not found:
            errors.append("%s: pVersion = '1.0.0' line is missing" % plugin_id)
            continue
        version = found.group(1).strip()
        digest = hashlib.sha256(data).hexdigest()

        old = previous.get(plugin_id)
        if old and old.get('sha256') != digest and old.get('version') == version:
            errors.append('%s: code changed but pVersion is still %s, bump it' % (plugin_id, version))

        notes = None
        if os.path.isfile(changelog_path):
            with open(changelog_path, 'r', encoding='utf-8') as handle:
                notes = release_notes(handle.read(), version)
        if not notes:
            errors.append('%s: changelog.md has no "## v%s" section' % (plugin_id, version))
            continue

        info = meta.get(plugin_id, {})
        entries.append({
            'id': plugin_id,
            'name': info.get('name', plugin_id),
            'description': info.get('description', ''),
            'core': bool(info.get('core', False)),
            'version': version,
            'install_path': plugin_id + '.py',
            'download_url': 'https://raw.githubusercontent.com/%s/%s/%s/plugins/%s/%s.py' % (
                OWNER, REPO, BRANCH, plugin_id, plugin_id),
            'sha256': digest,
            'changelog': notes,
        })
    return entries


def update_readme(entries):
    with open(README_PATH, 'r', encoding='utf-8') as handle:
        readme = handle.read()
    if TABLE_START not in readme or TABLE_END not in readme:
        print('README.md has no plugin table markers, table skipped.')
        return

    rows = ['| Plugin | Version | Description |', '|---|---:|---|']
    for entry in sorted(entries, key=lambda e: (not e['core'], e['name'].lower())):
        name = entry['name'] + (u' ⚡' if entry['core'] else '')
        rows.append('| [%s](plugins/%s/) | %s | %s |' % (
            name, entry['id'], entry['version'], entry['description'].replace('|', '\\|')))

    head, rest = readme.split(TABLE_START, 1)
    tail = rest.split(TABLE_END, 1)[1]
    readme = head + TABLE_START + '\n' + '\n'.join(rows) + '\n' + TABLE_END + tail
    with open(README_PATH, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(readme)


def main():
    errors = []
    entries = collect(errors)
    if errors:
        print('Nothing was written:')
        for error in errors:
            print('  - ' + error)
        sys.exit(1)

    with open(MANIFEST_PATH, 'w', encoding='utf-8', newline='\n') as handle:
        json.dump({'schema_version': 1, 'plugins': entries}, handle, indent=2, ensure_ascii=False)
        handle.write('\n')
    update_readme(entries)

    for entry in entries:
        print('%-30s v%-10s %s' % (entry['id'], entry['version'], entry['sha256'][:12]))
    print('manifest.json and README.md updated (%d plugins).' % len(entries))


if __name__ == '__main__':
    main()
