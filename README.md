# ⬢ Zylodux PhBot Tools

A growing collection of phBot plugins by Zylodux. Install everything from a single panel,
get updates automatically, and spend less time managing your bot.

> 🚧 This project is under active development. New plugins and features are added regularly.

---

## 📦 Zylodux Plugin Manager

The core tool that manages every Zylodux plugin from one place.

- **One panel:** Install or update any plugin with a single click
- **Automatic updates:** New versions are installed for you in the background
- **In-game notifications:** Get notified in game when an update arrives
- **Safe:** Only installs verified files from the official Zylodux repository

---

## 🚀 Installation

### 1. Download the file
Open the [Releases](https://github.com/Zylodux/PhBot-Tools/releases) page and download
**ZyloduxPluginManager.py** from the latest release.

### 2. Put it in the Plugins folder
Open the folder where phBot is installed. Inside it there is a folder named **`Plugins`**.
Copy the downloaded file into that folder.

```
phBot/
└── Plugins/
    └── ZyloduxPluginManager.py   ← here
```

> If there is no `Plugins` folder, create one with that exact name inside the phBot folder.

### 3. Start phBot
If phBot was already running, close it and start it again. You should see this line in the log:

```
[ZyloduxPluginManager] v1.1.0 loaded - Made By Zylodux
```

### 4. Install plugins
In phBot, go to the **Plugins** section and open the **Zylodux Plugins** tab.

- The list loads automatically. If it doesn't, press **↻ Check for updates**.
- Select a plugin from the list and press **Install / Update**.
- Press **Update all** to update every installed plugin at once.

### 5. Apply the changes
Reload plugins in phBot or restart phBot so newly installed or updated plugins take effect.

### List markers

| Icon | Meaning |
|:---:|---|
| ✅ | Installed and up to date |
| 🆕 | Update available |
| 📥 | Not installed |
| 🚀 | Your local version is newer than the release |
| ⚡ | Core plugin |

If the emoji icons don't display correctly on your system, untick **Emoji icons** in the panel to
switch to simple symbols (● ↑ ○ ◆ ★).

### Automatic updates
The **Automatic updates** box in the panel is enabled by default. The manager checks for updates
when phBot starts and every 10 minutes after that, updates your installed plugins and shows an
in-game notice. It never installs plugins you don't already have. Untick the box to turn it off.

### Troubleshooting
- **The tab doesn't show up:** Make sure the file sits directly in the `Plugins` folder and is named
  exactly `ZyloduxPluginManager.py` (no `.txt` or `(1)` at the end).
- **"Sync failed":** Check your internet connection. A firewall or antivirus may be blocking phBot
  from reaching GitHub.
- **Updated but nothing changed:** Reload plugins or restart phBot.

---

## 🗺️ Roadmap

### 📲 Telegram Integration
- Monitor your bot from your phone
- Instant alerts: character died, disconnected, inventory full and more
- One shared setting used by every Zylodux plugin

### 💬 Discord Integration
- Bot notifications in your Discord channel
- Community server for support, announcements and suggestions

### 🧙 Character Config Templates
- Ready-made setting templates for Wizard, Warrior and other builds
- Apply to a new character with one click
- Automatic backup and restore

### ⚙️ Automation
- Plugins that automate routine in-game tasks
- Per-character plugin management
- Many more handy phBot tools

Have a suggestion? Reach out on Discord.

---

## 🛠️ For Developers

### Publishing a new plugin or update

1. Put the plugin in the `plugins/` folder. The file must contain a `pVersion = '1.0.0'` line.
2. Bump `pVersion` for every update (e.g. `1.0.0` → `1.0.1`).
3. Optionally add a display name and description in `plugins.json`.
4. Run from the repository root:

   ```
   python tools/build_manifest.py
   ```

5. Commit and push the changed files together with `manifest.json`.

---

## 📞 Contact

- Discord: **zylodux**
- GitHub: [Zylodux](https://github.com/Zylodux)

<p align="center"><b>Made By Zylodux</b></p>
