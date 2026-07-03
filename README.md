<div align="center">
  <h1>🌌 Aether Buddy</h1>
  <p><b>Dein smarter, minimalistischer Desktop-Assistent für Windows.</b></p>
</div>

---

Aether Buddy ist ein modernes, in Python (mit CustomTkinter) geschriebenes Desktop-Widget. Er "schwebt" auf deinem Desktop, sieht verdammt gut aus (Deep Space Aesthetic) und bündelt die wichtigsten Power-User-Tools in einem einzigen, aufgeräumten Interface. 

**Das Besondere:** Dieses Projekt ist modular als solide Basis aufgebaut und absichtlich so konzipiert, dass du eigene Befehle, Tools und Skripte extrem einfach ergänzen kannst!

## ✨ Features

- **Minimalistisches Widget-Design:** Keine Windows-Rahmen (Borderless), frei verschiebbar, "schwebt" immer auf deinem Desktop. Pitch-Black / Neon-Blue Farbschema.
- **Screen-Recorder:** Nimm deinen Bildschirm im Hintergrund als `.avi`-Datei auf, komplett ohne Ruckeln durch Multithreading.
- **Screenshot-Tool:** Perfekte Fullscreen-Captures auf Knopfdruck, sauber in deinem Bilder-Ordner abgelegt.
- **Color-Picker:** Ein eingebautes Overlay, mit dem du jede Farbe auf dem Bildschirm per Klick als HEX-Code direkt in die Zwischenablage kopierst.
- **NLP-Kommando-Parser (Terminal):** Tippe natürliche Befehle ein wie *"Öffne YouTube"*, *"Was ist das Wetter in Berlin?"* oder *"Übersetze Hallo nach Englisch"*. Die Regex-basierte Engine erkennt Intent und Parameter.
- **Todo & Notes:** Lokale, persistente Notizen, die direkt in einer `json` gespeichert werden.

## 🚀 Installation & Nutzung

Du kannst entweder den Source Code ausführen oder das Projekt selbst als `.exe` kompilieren.

### Voraussetzungen (Für Entwickler)
```bash
pip install customtkinter opencv-python numpy pillow darkdetect
```

### Starten
```bash
python main.py
```

### Eigene Executable bauen
Das Projekt enthält ein Build-Skript (PyInstaller) sowie ein Inno Setup-Skript, um einen professionellen Windows-Installer zu bauen.
1. Führe `python build.py` aus.
2. Nutze *Inno Setup* mit der generierten `installer.iss`.

## 🛠 Ausbaufähigkeit (Built to be expanded)

Aether Buddy ist nicht als abgeschlossenes Projekt gedacht, sondern als dein **persönliches Framework**. 

Die Architektur in `main.py` ist so strukturiert, dass du innerhalb von Minuten neue Module hinzufügen kannst:
- **Neue UI-Tools:** Kopiere einfach eine der Tool-Methoden (z.B. `open_color_picker`) und hänge sie in die Sidebar.
- **Neue Chat-Kommandos:** Das NLP-System (in der `process_input` Methode) basiert auf simplen Regex-Patterns. Füge neue `(pattern, action)`-Tupel hinzu, um Aether Buddy mit APIs (ChatGPT, Smart Home, Spotify) zu verknüpfen.

Fühl dich frei, das Repository zu forken und Aether Buddy zu *deinem* perfekten Assistenten zu machen. Pull Requests mit coolen neuen Tools sind immer willkommen!

---
*Gebaut mit Python & CustomTkinter.*
