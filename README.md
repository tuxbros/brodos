<div align="center">

<img src="data/brodos.svg" alt="BroDOS icon" width="96" height="96">

<h1>BroDOS</h1>

<p><strong>Clean GTK4 and libadwaita DOSBox game launcher.</strong><br>
A small Tux Bros app for Debian and Xfce.</p>

<p>
<img src="https://img.shields.io/badge/Debian%20%2F%20Xfce-0f766e?style=flat-square&logo=debian&logoColor=white" alt="Debian / Xfce">
<img src="https://img.shields.io/badge/Python%203%20%C2%B7%20GTK%204-6d28d9?style=flat-square&logo=python&logoColor=white" alt="Python 3 · GTK 4">
<a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0ea5e9?style=flat-square" alt="License: MIT"></a>
<img src="https://img.shields.io/badge/by-Tux%20Bros-334155?style=flat-square" alt="by: Tux Bros">
</p>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="screenshots/dark.png" alt="BroDOS in the Dark theme" width="360"><br>
      <b>Dark</b> · teal &amp; purple (default)
    </td>
    <td align="center" width="50%">
      <img src="screenshots/winter.png" alt="BroDOS in the Icy Winter theme" width="360"><br>
      <b>Icy Winter</b> · cool and bright
    </td>
  </tr>
</table>

</div>

## Highlights

- Automatically scans a games folder and ranks each folder's main executable
- Per-game speed presets (Classic, Fast, Max) and Window or Fullscreen toggle
- Per-game executable selector when a folder contains multiple binaries
- Dark and Icy Winter themes plus an optional English and German toggle

## Quick start

```sh
sudo apt install ./brodos_1.0.0_all.deb
```

<details>
<summary><b>Requirements</b></summary>

<br>

- `python3`
- `python3-gi`
- `gir1.2-gtk-4.0`
- `gir1.2-adw-1`
- `dosbox`

</details>

<details>
<summary><b>Build from source</b></summary>

<br>

```sh
./build.sh
./src/brodos --version
```

</details>

---

<p align="center">Made with ❄️ by <b>Tux Bros</b> · <a href="LICENSE">MIT License</a></p>
