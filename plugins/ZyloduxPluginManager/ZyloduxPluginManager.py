# -*- coding: utf-8 -*-
"""
Zylodux Plugin Manager
======================

Installs, verifies and keeps phBot plugins from the Zylodux/PhBot-Tools
repository up to date.

    * Release index : manifest.json in the repository root
    * Integrity     : every package is checked against its SHA-256 digest
    * Safe writes   : packages are written to a staging file, then swapped in
    * Auto update   : installed plugins are refreshed in the background

Author : Zylodux
Repo   : https://github.com/Zylodux/PhBot-Tools
"""

from phBot import *
import QtBind
import phBotChat

import hashlib
import json
import os
import re
import textwrap
import threading
import time
import urllib.parse
import urllib.request
import webbrowser


pName = 'ZyloduxPluginManager'
pVersion = '1.3.0'


# =============================================================================
#  Configuration
# =============================================================================

class Config:
    OWNER = 'Zylodux'
    REPOSITORY = 'PhBot-Tools'
    BRANCH = 'main'

    RAW_HOST = 'raw.githubusercontent.com'
    RAW_BASE = 'https://%s/%s/%s/' % (RAW_HOST, OWNER, REPOSITORY)
    INDEX_URL = RAW_BASE + BRANCH + '/manifest.json'

    INDEX_SCHEMA = 1
    REQUEST_TIMEOUT = 15
    INDEX_SIZE_LIMIT = 1024 * 1024
    PACKAGE_SIZE_LIMIT = 5 * 1024 * 1024
    SYNC_INTERVAL = 10 * 60

    GITHUB_URL = 'https://github.com/%s/%s' % (OWNER, REPOSITORY)
    DISCORD_HANDLE = 'zylodux'
    DISCORD_URL = ''             # Discord server invite or profile link.

    SETTINGS_FILE = pName + '.json'
    NOTICE_PREFIX = '[Zylodux]'


class Theme:
    BRAND = '#4f8cff'
    ACCENT = '#7aa7ff'
    TEXT_DIM = '#9aa0ac'
    OK = '#2ecc71'
    BUSY = '#f5a623'
    FAIL = '#e74c3c'


class Status:
    MISSING = 'missing'
    OUTDATED = 'outdated'
    LATEST = 'latest'
    AHEAD = 'ahead'


class Icons:
    CORE = u'\u26a1'                       # high voltage
    STATUS = {
        Status.LATEST: u'\u2705',          # check mark button
        Status.OUTDATED: u'\U0001f195',    # NEW button
        Status.MISSING: u'\U0001f4e5',     # inbox tray
        Status.AHEAD: u'\U0001f680',       # rocket
    }
    LEGEND = u'%s Core&nbsp;&nbsp; %s Up to date&nbsp;&nbsp; %s Update&nbsp;&nbsp; %s Not installed&nbsp;&nbsp; %s Local newer' % (
        CORE, STATUS[Status.LATEST], STATUS[Status.OUTDATED], STATUS[Status.MISSING], STATUS[Status.AHEAD])


# =============================================================================
#  Utilities
# =============================================================================

def escape_html(value):
    return (str(value)
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;'))


def colored(text, color, bold=False, pad_to=0):
    body = escape_html(text) + '&nbsp;' * max(0, pad_to - len(str(text)))
    if bold:
        body = '<b>%s</b>' % body
    return '<font color="%s">%s</font>' % (color, body)


def version_key(value):
    """'1.10.2-beta' -> (1, 10, 2, 0) so versions compare numerically."""
    numbers = []
    for chunk in re.split(r'[._+-]', str(value or '0').strip()):
        digits = re.match(r'\d+', chunk)
        numbers.append(int(digits.group(0)) if digits else 0)
    return tuple(numbers + [0] * (3 - len(numbers)))


def plugins_directory():
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.basename(here).lower() == pName.lower():
        return os.path.dirname(here)
    return here


def announce(message):
    text = '%s %s' % (Config.NOTICE_PREFIX, message)
    log(text)
    try:
        phBotChat.ClientNotice(text)
    except Exception as error:
        log('[%s] Notice failed: %s' % (pName, error))


# =============================================================================
#  Settings
# =============================================================================

class Settings:
    DEFAULTS = {'auto_update': True}

    def __init__(self):
        self.path = os.path.join(plugins_directory(), Config.SETTINGS_FILE)
        self.values = dict(self.DEFAULTS)
        self.load()

    def load(self):
        try:
            with open(self.path, 'r', encoding='utf-8') as handle:
                stored = json.load(handle)
        except Exception:
            return
        if isinstance(stored, dict):
            for key, default in self.DEFAULTS.items():
                if isinstance(stored.get(key), type(default)):
                    self.values[key] = stored[key]

    def save(self):
        try:
            with open(self.path, 'w', encoding='utf-8') as handle:
                json.dump(self.values, handle, indent=2)
        except Exception as error:
            log('[%s] Could not save settings: %s' % (pName, error))

    def get(self, key):
        return self.values[key]

    def set(self, key, value):
        self.values[key] = value
        self.save()


# =============================================================================
#  Network
# =============================================================================

class ReleaseClient:
    """Fetches files from the trusted repository only."""

    @staticmethod
    def ensure_trusted(url):
        url = str(url or '').strip()
        parts = urllib.parse.urlparse(url)
        if parts.scheme != 'https' or parts.netloc.lower() != Config.RAW_HOST:
            raise ValueError('Untrusted download host')
        if not url.lower().startswith(Config.RAW_BASE.lower()):
            raise ValueError('Download is outside %s/%s' % (Config.OWNER, Config.REPOSITORY))
        return url

    @classmethod
    def fetch(cls, url, size_limit):
        cls.ensure_trusted(url)
        joiner = '&' if '?' in url else '?'
        request = urllib.request.Request(
            '%s%sts=%d' % (url, joiner, int(time.time() * 1000)),
            headers={
                'User-Agent': '%s/%s' % (pName, pVersion),
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache',
            }
        )
        with urllib.request.urlopen(request, timeout=Config.REQUEST_TIMEOUT) as response:
            cls.ensure_trusted(response.geturl())
            declared = response.headers.get('Content-Length')
            if declared and int(declared) > size_limit:
                raise ValueError('File exceeds size limit')
            payload = response.read(size_limit + 1)
        if len(payload) > size_limit:
            raise ValueError('File exceeds size limit')
        return payload


# =============================================================================
#  Packages
# =============================================================================

class Package:
    """One plugin entry from the release index."""

    ID_PATTERN = re.compile(r'^[A-Za-z0-9_-]+$')
    VERSION_PATTERN = re.compile(r'^[0-9A-Za-z._+-]+$')
    DIGEST_PATTERN = re.compile(r'^[0-9a-f]{64}$')
    SOURCE_VERSION = re.compile(r'^\s*pVersion\s*=\s*[\'"]([^\'"]+)[\'"]', re.MULTILINE)

    def __init__(self, entry):
        if not isinstance(entry, dict):
            raise ValueError('Malformed package entry')

        self.id = str(entry.get('id', '')).strip()
        if not self.ID_PATTERN.match(self.id):
            raise ValueError('Invalid package id: %r' % self.id)

        self.version = str(entry.get('version', '')).strip()
        if not self.VERSION_PATTERN.match(self.version):
            raise ValueError('Invalid version for ' + self.id)

        self.sha256 = str(entry.get('sha256', '')).strip().lower()
        if not self.DIGEST_PATTERN.match(self.sha256):
            raise ValueError('Invalid SHA-256 for ' + self.id)

        self.core = entry.get('core', False)
        if not isinstance(self.core, bool):
            raise ValueError('Invalid core flag for ' + self.id)

        self.title = str(entry.get('name') or self.id)
        self.summary = str(entry.get('description') or '').strip()
        self.notes = str(entry.get('changelog') or '').strip()[:4000]
        self.url = ReleaseClient.ensure_trusted(entry.get('download_url'))
        self.path = self._resolve_path(entry.get('install_path'))

    # -- location ------------------------------------------------------------

    def _resolve_path(self, relative):
        if self.id == pName:
            return os.path.abspath(__file__)

        relative = str(relative or '').strip()
        if not relative or os.path.isabs(relative):
            raise ValueError('Invalid install path for ' + self.id)

        root = os.path.abspath(plugins_directory())
        target = os.path.abspath(os.path.join(root, relative.replace('/', os.sep)))
        if os.path.commonpath([os.path.normcase(root), os.path.normcase(target)]) != os.path.normcase(root) \
                or os.path.normcase(target) == os.path.normcase(root):
            raise ValueError('Install path escapes the Plugins folder: ' + self.id)
        return target

    # -- local state ---------------------------------------------------------

    def local_version(self):
        """None when missing, '' when present but unversioned."""
        if not os.path.isfile(self.path):
            return None
        try:
            with open(self.path, 'rb') as handle:
                source = handle.read(512 * 1024).decode('utf-8-sig', 'replace')
        except Exception:
            return ''
        found = self.SOURCE_VERSION.search(source)
        return found.group(1).strip() if found else ''

    def status(self):
        local = self.local_version()
        if local is None:
            return Status.MISSING
        if not local:
            return Status.OUTDATED
        if version_key(local) < version_key(self.version):
            return Status.OUTDATED
        if version_key(local) > version_key(self.version):
            return Status.AHEAD
        return Status.LATEST

    def can_auto_update(self):
        """Only installed, versioned, older copies are replaced unattended."""
        return self.status() == Status.OUTDATED and bool(self.local_version())

    def release_tag(self):
        return '%s@%s' % (self.id, self.version)

    # -- install -------------------------------------------------------------

    def install(self):
        payload = ReleaseClient.fetch(self.url, Config.PACKAGE_SIZE_LIMIT)
        if hashlib.sha256(payload).hexdigest() != self.sha256:
            raise ValueError('%s failed integrity check' % self.id)

        folder = os.path.dirname(self.path)
        if not os.path.isdir(folder):
            os.makedirs(folder)

        staging = self.path + '.download'
        try:
            with open(staging, 'wb') as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(staging, self.path)
        finally:
            if os.path.exists(staging):
                try:
                    os.remove(staging)
                except Exception:
                    pass


class Catalog:
    def __init__(self):
        self.packages = []

    def sync(self):
        raw = ReleaseClient.fetch(Config.INDEX_URL, Config.INDEX_SIZE_LIMIT)
        index = json.loads(raw.decode('utf-8-sig'))
        if not isinstance(index, dict) or index.get('schema_version') != Config.INDEX_SCHEMA:
            raise ValueError('Unsupported release index')
        entries = index.get('plugins')
        if not isinstance(entries, list):
            raise ValueError('Release index has no plugin list')

        packages, seen = [], set()
        for entry in entries:
            package = Package(entry)
            if package.id in seen:
                raise ValueError('Duplicate package: ' + package.id)
            seen.add(package.id)
            packages.append(package)

        packages.sort(key=lambda item: (not item.core, item.title.lower()))
        self.packages = packages

    def by_status(self, status):
        return [package for package in self.packages if package.status() == status]

    def counts(self):
        result = {Status.MISSING: 0, Status.OUTDATED: 0, Status.LATEST: 0, Status.AHEAD: 0}
        for package in self.packages:
            result[package.status()] += 1
        return result


# =============================================================================
#  Interface
# =============================================================================

class Panel:
    WIDTH = 716
    DETAIL_X = 472
    DETAIL_CHARS = 38

    def __init__(self):
        self.handle = QtBind.init(__name__, 'Zylodux Plugins')
        self.rows = {}
        self.focused = None
        self._build()

    def _label(self, html, x, y):
        return QtBind.createLabel(self.handle, html, x, y)

    def _divider(self, x, y, width, height=1):
        QtBind.createLineEdit(self.handle, '', x, y, width, height)

    def _build(self):
        g, dx = self.handle, self.DETAIL_X

        # Header
        self._label(u'<font color="%s" size="4"><b>⬢ Zylodux Plugin Manager</b></font>' % Theme.BRAND, 12, 6)
        self._label(colored('v' + pVersion, Theme.TEXT_DIM), 290, 12)
        QtBind.createButton(g, 'on_github', 'GitHub', 400, 6)
        QtBind.createButton(g, 'on_discord', 'Discord', 490, 6)
        self._label(colored('Made By Zylodux', Theme.BRAND, bold=True), 600, 11)
        self._divider(12, 30, self.WIDTH)

        # Package list
        self._label(colored('PLUGINS', Theme.BRAND, bold=True), 12, 43)
        self._label('<font color="%s">%s</font>' % (Theme.BUSY, Icons.LEGEND), 12, 62)
        self.list = QtBind.createList(g, 12, 84, 430, 170)
        self._divider(455, 43, 1, 211)

        # Status
        self._label(colored('STATUS', Theme.BRAND, bold=True), dx, 43)
        self.status_label = self._label(colored('Idle', Theme.OK, bold=True, pad_to=40), dx, 66)
        self.summary_label = self._label(colored('Waiting for first sync.', Theme.TEXT_DIM, pad_to=48), dx, 91)
        self._label(colored('Source', Theme.ACCENT, bold=True), dx, 115)
        self._label(colored('%s/%s' % (Config.OWNER, Config.REPOSITORY), Theme.TEXT_DIM), dx, 135)

        # Details
        self.detail_header = self._label(colored('DETAILS', Theme.BRAND, bold=True, pad_to=16), dx, 163)
        self.detail_title = self._label('', dx, 183)
        self.detail_version = self._label('', dx, 203)
        self.detail_lines = [self._label('', dx, y) for y in (223, 239, 255)]
        self.show_details(None)

        # Actions
        QtBind.createButton(g, 'on_sync', u'↻  Check for updates', 12, 270)
        QtBind.createButton(g, 'on_install_selected', 'Install / Update', 160, 270)
        QtBind.createButton(g, 'on_update_all', 'Update all', 300, 270)
        QtBind.createButton(g, 'on_whats_new', "What's new", 375, 270)
        self.auto_box = QtBind.createCheckBox(g, 'on_auto_toggle', 'Automatic updates', dx, 274)

        self._divider(12, 310, self.WIDTH)
        self._label(colored('Packages are verified with SHA-256 before they replace any file. '
                            'Reload plugins or restart phBot to apply updates.', Theme.TEXT_DIM), 12, 322)

    # -- status --------------------------------------------------------------

    def set_status(self, text, color=Theme.TEXT_DIM):
        try:
            QtBind.setText(self.handle, self.status_label, colored(text, color, bold=True, pad_to=40))
        except Exception:
            pass

    def set_summary(self, text):
        try:
            QtBind.setText(self.handle, self.summary_label, colored(text, Theme.TEXT_DIM, pad_to=48))
        except Exception:
            pass

    def set_auto(self, enabled):
        QtBind.setChecked(self.handle, self.auto_box, enabled)

    # -- list ----------------------------------------------------------------

    def row_text(self, package):
        text = u'%s  %s' % (Icons.STATUS[package.status()], package.title)
        if package.core:
            text += u'  ' + Icons.CORE
        return text

    def render(self, catalog):
        QtBind.clear(self.handle, self.list)
        self.rows = {}
        for package in catalog.packages:
            text = self.row_text(package)
            self.rows[text] = package
            QtBind.append(self.handle, self.list, text)

        self.focused = None
        self.show_details(None)
        if not catalog.packages:
            self.set_summary('No plugins published yet.')
            return
        counts = catalog.counts()
        self.set_summary('%d plugins | %d updates | %d not installed' % (
            len(catalog.packages), counts[Status.OUTDATED], counts[Status.MISSING]))

    def selected_package(self):
        return self.rows.get(QtBind.text(self.handle, self.list))

    def track_selection(self):
        package = self.selected_package()
        if package is not self.focused:
            self.focused = package
            self.show_details(package)

    # -- details -------------------------------------------------------------

    def show_details(self, package):
        g, width = self.handle, self.DETAIL_CHARS
        if package is None:
            QtBind.setText(g, self.detail_header, colored('DETAILS', Theme.BRAND, bold=True, pad_to=16))
            QtBind.setText(g, self.detail_title, colored('Nothing selected', Theme.ACCENT, bold=True, pad_to=width))
            QtBind.setText(g, self.detail_version, colored('Pick a plugin from the list.', Theme.TEXT_DIM, pad_to=width))
            for line in self.detail_lines:
                QtBind.setText(g, line, colored('', Theme.TEXT_DIM, pad_to=width))
            return

        state, local = package.status(), package.local_version()
        version_text = {
            Status.MISSING: 'Not installed | Release %s' % package.version,
            Status.OUTDATED: 'Installed %s | Release %s' % (local or '?', package.version),
            Status.AHEAD: 'Local %s | Release %s' % (local, package.version),
            Status.LATEST: 'Version %s | Up to date' % package.version,
        }[state]

        lines = textwrap.wrap(package.summary or 'No description.', width=29)[:3]
        lines += [''] * (3 - len(lines))

        header = (Icons.CORE + u' CORE PLUGIN') if package.core else 'DETAILS'
        QtBind.setText(g, self.detail_header, colored(header, Theme.BUSY if package.core else Theme.BRAND,
                                                      bold=True, pad_to=16))
        QtBind.setText(g, self.detail_title, colored(package.title, Theme.ACCENT, bold=True, pad_to=width))
        QtBind.setText(g, self.detail_version, colored(version_text, Theme.TEXT_DIM, pad_to=width))
        for label, text in zip(self.detail_lines, lines):
            QtBind.setText(g, label, colored(text, Theme.TEXT_DIM, pad_to=width))


# =============================================================================
#  Controller
# =============================================================================

class Manager:
    def __init__(self):
        self.settings = Settings()
        self.catalog = Catalog()
        self.panel = Panel()
        self.panel.set_auto(self.settings.get('auto_update'))

        self._lock = threading.Lock()
        self._started = False
        self._last_sync = 0.0
        self._announced = set()
        self._auto_failures = set()

    # -- threading -----------------------------------------------------------

    def _run(self, job, *args):
        if not self._lock.acquire(blocking=False):
            return False

        def runner():
            try:
                job(*args)
            finally:
                self._lock.release()

        threading.Thread(target=runner, daemon=True).start()
        return True

    @property
    def busy(self):
        return self._lock.locked()

    # -- sync ----------------------------------------------------------------

    def request_sync(self, interactive):
        self._last_sync = time.time()
        if not self._run(self._sync_job, interactive) and interactive:
            self.panel.set_status('Busy, try again shortly', Theme.BUSY)

    def _sync_job(self, interactive):
        try:
            if interactive:
                self.panel.set_status('Checking for updates...', Theme.BUSY)
            self.catalog.sync()
            if not interactive:
                if self.settings.get('auto_update'):
                    self._apply_auto_updates()
                self._announce_updates()
            self.panel.render(self.catalog)
            if interactive:
                self.panel.set_status('Catalog up to date', Theme.OK)
        except Exception as error:
            log('[%s] Sync failed: %s' % (pName, error))
            if interactive:
                self.panel.set_status('Sync failed', Theme.FAIL)
                self.panel.set_summary(str(error))

    def _apply_auto_updates(self):
        updated = []
        for package in self.catalog.packages:
            if not package.can_auto_update() or package.release_tag() in self._auto_failures:
                continue
            try:
                package.install()
                updated.append('%s v%s' % (package.title, package.version))
                print_changelog(package)
            except Exception as error:
                self._auto_failures.add(package.release_tag())
                log('[%s] Auto update failed for %s: %s' % (pName, package.id, error))
        if updated:
            announce('Updated %s. Reload plugins or restart phBot to apply.' % ', '.join(updated))

    def _announce_updates(self):
        fresh = [p for p in self.catalog.by_status(Status.OUTDATED) if p.release_tag() not in self._announced]
        if not fresh:
            return
        names = ['%s v%s' % (p.title, p.version) for p in fresh[:3]]
        if len(fresh) > 3:
            names.append('+%d more' % (len(fresh) - 3))
        announce('Update available: %s. See the Zylodux Plugins tab.' % ', '.join(names))
        self._announced.update(p.release_tag() for p in fresh)

    # -- install -------------------------------------------------------------

    def request_install(self, packages):
        if not packages:
            self.panel.set_status('Nothing to update', Theme.OK)
            return
        if not self._run(self._install_job, packages):
            self.panel.set_status('Busy, try again shortly', Theme.BUSY)

    def _install_job(self, packages):
        done = []
        try:
            for package in packages:
                self.panel.set_status('Installing %s...' % package.title, Theme.BUSY)
                package.install()
                done.append(package.id)
            self.panel.set_status('Installed %d plugin(s)' % len(done), Theme.OK)
            log('[%s] Installed: %s' % (pName, ', '.join(done)))
        except Exception as error:
            log('[%s] Install failed: %s' % (pName, error))
            self.panel.set_status('Install failed', Theme.FAIL)
        finally:
            self.panel.render(self.catalog)
            if done:
                self.panel.set_summary('Reload plugins or restart phBot to apply.')

    # -- tick ----------------------------------------------------------------

    def tick(self):
        if not self._started:
            self._started = True
            self.request_sync(interactive=False)
        elif not self.busy and time.time() - self._last_sync >= Config.SYNC_INTERVAL:
            self.request_sync(interactive=False)
        self.panel.track_selection()


manager = Manager()


# =============================================================================
#  phBot callbacks
# =============================================================================

def on_sync():
    manager.request_sync(interactive=True)


def on_install_selected():
    package = manager.panel.selected_package()
    if package is None:
        manager.panel.set_status('Select a plugin first', Theme.BUSY)
    elif package.status() in (Status.LATEST, Status.AHEAD):
        manager.panel.set_status('Already up to date', Theme.OK)
    else:
        manager.request_install([package])


def print_changelog(package):
    log('[%s] ---- %s v%s ----' % (pName, package.title, package.version))
    for line in (package.notes or 'No release notes.').splitlines():
        line = line.strip().replace('**', '').replace('`', '')
        if not line:
            continue
        if line.startswith('#'):
            log('  [%s]' % line.lstrip('#').strip())
        else:
            log('    ' + line)


def on_whats_new():
    package = manager.panel.selected_package()
    if package is None:
        manager.panel.set_status('Select a plugin first', Theme.BUSY)
        return
    print_changelog(package)
    manager.panel.set_status("Release notes written to the log", Theme.OK)


def on_update_all():
    manager.request_install(manager.catalog.by_status(Status.OUTDATED))


def on_auto_toggle(checked):
    manager.settings.set('auto_update', bool(checked))
    manager.panel.set_status('Automatic updates %s' % ('on' if checked else 'off'), Theme.OK)


def open_link(url, name):
    try:
        webbrowser.open(url)
        manager.panel.set_status('Opening %s...' % name, Theme.OK)
    except Exception as error:
        log('[%s] Could not open %s: %s' % (pName, name, error))
        manager.panel.set_status('Could not open %s' % name, Theme.FAIL)


def on_github():
    open_link(Config.GITHUB_URL, 'GitHub')


def on_discord():
    if Config.DISCORD_URL:
        open_link(Config.DISCORD_URL, 'Discord')
    else:
        manager.panel.set_status('Discord: %s' % Config.DISCORD_HANDLE, Theme.ACCENT)
        log('[%s] Discord: %s' % (pName, Config.DISCORD_HANDLE))


def event_loop():
    manager.tick()


log('[%s] v%s loaded - Made By Zylodux' % (pName, pVersion))
