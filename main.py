"""
Aether Buddy – Your Personal Desktop Companion
Version 2.0 | Ultra-Clean Minimalist Design
"""
import os, sys, json, re, shutil, ctypes, platform, threading, time, subprocess, webbrowser, random
from ctypes import wintypes
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, colorchooser
import customtkinter as ctk
from PIL import Image, ImageGrab, ImageTk
import cv2, numpy as np

# ─────────────────────────────────────────────────────────────
#  Constants & Paths
# ─────────────────────────────────────────────────────────────
IS_WINDOWS   = platform.system() == "Windows"
USER_PROFILE = os.environ.get("USERPROFILE", str(Path.home()))
APP_DIR      = os.path.dirname(os.path.abspath(__file__))
DATA_FILE    = os.path.join(APP_DIR, "aether_data.json")
VIDEO_DIR    = os.path.join(USER_PROFILE, "Videos", "Aether_Recordings")
SHOT_DIR     = os.path.join(USER_PROFILE, "Pictures", "Aether_Screenshots")

# ─── Colour palette ───────────────────────────────────────────
BG       = "#07080f"   # near-black base
PANEL    = "#0f1117"   # card bg
BORDER   = "#1c1f2e"   # subtle borders
MUTED    = "#3b4058"   # muted accents
TEXT_DIM = "#6b7494"   # dim labels
TEXT     = "#cdd6f4"   # main text
ACCENT   = "#8aadf4"   # soft blue accent
GREEN    = "#a6e3a1"   # status green
RED      = "#f38ba8"   # recording red / danger
YELLOW   = "#f9e2af"   # warn

# ─────────────────────────────────────────────────────────────
#  Data helpers
# ─────────────────────────────────────────────────────────────
_defaults = {"notes": "", "todos": []}

def load_data():
    try:
        if os.path.exists(DATA_FILE):
            return {**_defaults, **json.load(open(DATA_FILE, encoding="utf-8"))}
    except Exception:
        pass
    return dict(_defaults)

def save_data(d):
    try:
        json.dump(d, open(DATA_FILE, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    except Exception:
        pass

# ─────────────────────────────────────────────────────────────
#  Windows API helpers
# ─────────────────────────────────────────────────────────────
if IS_WINDOWS:
    class _RBINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD),
                    ("i64Size", ctypes.c_int64),
                    ("i64NumItems", ctypes.c_int64)]

def recycle_size():
    if not IS_WINDOWS:
        return 0
    try:
        r = _RBINFO(); r.cbSize = ctypes.sizeof(_RBINFO)
        ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(r))
        return r.i64Size
    except Exception:
        return 0

def empty_recycle():
    try:
        ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7)
        return True
    except Exception:
        return False

def clean_dir(path):
    freed = 0
    for root, dirs, files in os.walk(path, topdown=False):
        for f in files:
            fp = os.path.join(root, f)
            try:
                freed += os.path.getsize(fp)
                os.chmod(fp, 0o777); os.remove(fp)
            except Exception:
                pass
        for d in dirs:
            try: shutil.rmtree(os.path.join(root, d))
            except Exception: pass
    return freed

def fmt_bytes(n):
    for u in ("B","KB","MB","GB"):
        if n < 1024: return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"

def vol_key(action):
    k = {"+": 0xAF, "-": 0xAE, "m": 0xAD}.get(action, 0xAD)
    ctypes.windll.user32.keybd_event(k,0,0,0)
    ctypes.windll.user32.keybd_event(k,0,2,0)

# ─────────────────────────────────────────────────────────────
#  Screen Recorder
# ─────────────────────────────────────────────────────────────
class ScreenRecorder:
    def __init__(self):
        self._thread   = None
        self._stop_evt = threading.Event()
        self.recording = False
        self.save_path  = ""
        self.elapsed    = 0
        self._timer_cb  = None  # assigned externally

    def start(self):
        Path(VIDEO_DIR).mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.save_path = os.path.join(VIDEO_DIR, f"Aether_{ts}.avi")
        self._stop_evt.clear()
        self.recording = True
        self.elapsed   = 0
        self._thread   = threading.Thread(target=self._record_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_evt.set()
        self.recording = False
        if self._thread:
            self._thread.join(timeout=4)

    def _record_loop(self):
        sw = ctypes.windll.user32.GetSystemMetrics(0)
        sh = ctypes.windll.user32.GetSystemMetrics(1)
        fps = 12
        fourcc = cv2.VideoWriter_fourcc(*"MJPG")
        out = cv2.VideoWriter(self.save_path, fourcc, fps, (sw, sh))
        frame_time = 1.0 / fps
        t0 = time.time()
        while not self._stop_evt.is_set():
            frame_start = time.time()
            img  = ImageGrab.grab()
            frame= cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
            out.write(frame)
            self.elapsed = int(time.time() - t0)
            sleep = frame_time - (time.time() - frame_start)
            if sleep > 0: time.sleep(sleep)
        out.release()

# ─────────────────────────────────────────────────────────────
#  NLP Command Parser
# ─────────────────────────────────────────────────────────────
def parse_intent(query: str):
    q = query.lower().strip()

    def capture(patterns, text):
        for p in patterns:
            m = re.search(p, text, re.IGNORECASE)
            if m:
                return m.group(1).strip()
        return None

    # YouTube
    val = capture([
        r"mach auf youtube (.+?) an$", r"mach (.+?) auf youtube an",
        r"spiel(?:e)? (.+?) (?:auf|bei) youtube", r"youtube (.+)", r"yt (.+)"
    ], q)
    if val:
        return "youtube", capture([r"mach auf youtube (.+?) an$", r"mach (.+?) auf youtube an",
            r"spiel(?:e)? (.+?) (?:auf|bei) youtube", r"youtube (.+)", r"yt (.+)"], query) or val

    # Translate
    m = re.search(r"(?:übersetze|was heißt|übersetz) (.+?) (?:auf|ins?) ([a-zA-Zäöü]+)", q)
    if m:
        return "translate", {"text": m.group(1).strip(), "lang": m.group(2).strip()}

    # Wikipedia
    val = capture([r"wiki(?:pedia)? (.+)"], q)
    if val:
        return "wikipedia", val

    # Amazon
    val = capture([r"(?:suche auf amazon nach|kauf(?:e)? .+? auf amazon|amazon) (.+)"], q)
    if val:
        return "amazon", val

    # Weather
    val = capture([r"wetter (?:in|für|bei) ([a-zA-Zäöü -]+)"], q)
    if val:
        return "weather", val

    # Open URL
    m = re.search(r"(?:öffne|gehe auf|open) ([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", q)
    if m:
        return "open_url", m.group(1)

    # Reddit
    val = capture([r"reddit (.+)"], q)
    if val:
        return "reddit", val

    # Calc
    val = capture([r"(?:calc|rechne|berechne) (.+)"], q)
    if val:
        return "calc", val

    # Clean
    if q in ("clean", "bereinige", "bereinigen", "temp löschen"):
        return "clean", None

    # Disk
    if any(x in q for x in ("speicher", "festplatte", "disk", "space", "freier")):
        return "disk", None

    # Power
    if any(x in q for x in ("shutdown", "herunterfahren")):
        return "shutdown", None
    if any(x in q for x in ("restart", "neustart")):
        return "restart", None
    if any(x in q for x in ("sleep", "ruhezustand", "standby")):
        return "sleep", None

    # Help
    if q in ("hilfe", "help", "?", "befehle", "was kannst du"):
        return "help", None

    # Joke
    if any(x in q for x in ("witz", "joke", "witze")):
        return "joke", None

    # App launch
    m = re.search(r"(?:öffne|starte|open|app) (.+)", q)
    if m:
        return "app", m.group(1).strip()

    # Google search prefix
    m = re.search(r"(?:google|suche nach|suche) (.+)", q)
    if m:
        return "google", m.group(1).strip()

    return "fallback", query

LANG_MAP = {
    "englisch": "en", "english": "en", "spanisch": "es", "spanish": "es",
    "französisch": "fr", "french": "fr", "deutsch": "de", "german": "de",
    "italienisch": "it", "türkisch": "tr", "russian": "ru", "japanisch": "ja",
}
APP_MAP = {
    "notepad": "notepad.exe", "rechner": "calc.exe", "calc": "calc.exe",
    "paint": "mspaint.exe", "cmd": "cmd.exe", "powershell": "powershell.exe",
    "taskmgr": "taskmgr.exe", "taskmanager": "taskmgr.exe",
    "explorer": "explorer.exe", "chrome": "chrome.exe",
    "edge": "msedge.exe", "spotify": "spotify.exe",
    "discord": "discord.exe", "steam": "steam.exe",
    "regedit": "regedit.exe", "mspaint": "mspaint.exe",
}
JOKES = [
    "Warum können Programmierer keinen Kaffee machen? Weil sie NoEspresso kennen!",
    "Was sagt ein Bit zum anderen? Wir hängen so zusammen!",
    "Wie nennt man einen Pilz, der einem die Tür aufhält? Ein echter Gentleman – oder Türhüter!",
    "Treffen sich zwei WLAN-Router. Sagt der eine: 'Ich kenn dich nicht.' Sagt der andere: 'Ich auch nicht – schlechtes Signal!'",
    "Warum hat der PC Hunger? Weil er zu viele Cookies hat!",
    "404 – Witz nicht gefunden. Bitte versuche es später erneut.",
]

# ─────────────────────────────────────────────────────────────
#  Main Application
# ─────────────────────────────────────────────────────────────
class AetherBuddy(ctk.CTk):

    # ── init ─────────────────────────────────────────────────
    def __init__(self):
        super().__init__()
        self.app_data       = load_data()
        self.clipboard_hist = []
        self._last_clip     = ""
        self._save_timer    = None
        self._is_topmost    = True
        self._recorder      = ScreenRecorder()
        self._rec_timer_id  = None
        self._drag          = {"x": 0, "y": 0}

        # dirs
        Path(VIDEO_DIR).mkdir(parents=True, exist_ok=True)
        Path(SHOT_DIR).mkdir(parents=True, exist_ok=True)

        # CTk setup
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        self._setup_window()
        self._build_ui()
        self.select_tab("chat")
        self._poll_clipboard()

    # ── window geometry ──────────────────────────────────────
    def _setup_window(self):
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.97)
        self.configure(fg_color=BG)

        W, H = 340, self.winfo_screenheight() - 48
        X    = self.winfo_screenwidth() - W
        self.geometry(f"{W}x{H}+{X}+0")
        self.resizable(False, False)

    # ── drag helpers ─────────────────────────────────────────
    def _drag_start(self, e):
        self._drag = {"x": e.x, "y": e.y}
    def _drag_move(self, e):
        self.geometry(f"+{self.winfo_x()+e.x-self._drag['x']}+{self.winfo_y()+e.y-self._drag['y']}")

    # ═══════════════════════════════════════════════════════
    #  UI Builder
    # ═══════════════════════════════════════════════════════
    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_nav()
        self._build_content()

    # ── HEADER ───────────────────────────────────────────────
    def _build_header(self):
        hdr = ctk.CTkFrame(self, height=44, fg_color=PANEL, corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.bind("<Button-1>",  self._drag_start)
        hdr.bind("<B1-Motion>", self._drag_move)

        # Pulse dot (status indicator)
        self._dot = tk.Canvas(hdr, width=10, height=10, bg=PANEL, highlightthickness=0)
        self._dot.place(x=14, y=17)
        self._dot.create_oval(1,1,9,9, fill=GREEN, outline="")

        lbl = ctk.CTkLabel(hdr, text="AETHER BUDDY", font=ctk.CTkFont("Helvetica", 12, "bold"),
                           text_color=TEXT, anchor="w")
        lbl.place(x=34, y=13)
        lbl.bind("<Button-1>",  self._drag_start)
        lbl.bind("<B1-Motion>", self._drag_move)
        hdr.bind("<Button-1>",  self._drag_start)
        hdr.bind("<B1-Motion>", self._drag_move)

        # Control buttons (right side)
        for text, cmd, x_off in [("✕", self.destroy, 14),
                                  ("—", self._minimize, 44),
                                  ("⊕", self._toggle_pin, 74)]:
            b = ctk.CTkButton(hdr, text=text, width=24, height=24, corner_radius=6,
                              fg_color="transparent", text_color=TEXT_DIM,
                              hover_color=BORDER, font=ctk.CTkFont(size=12),
                              command=cmd)
            b.place(relx=1, x=-x_off, y=10)

    # ── NAV ──────────────────────────────────────────────────
    def _build_nav(self):
        nav = ctk.CTkFrame(self, height=38, fg_color=PANEL, corner_radius=0)
        nav.grid(row=1, column=0, sticky="ew")

        self._tab_btns = {}
        tabs = [("chat","💬"), ("clip","📋"), ("notes","📝"), ("tools","⚡")]
        nav.grid_columnconfigure(list(range(len(tabs))), weight=1)

        # Underline indicator
        self._underline = tk.Canvas(nav, width=340, height=2,
                                    bg=PANEL, highlightthickness=0)
        self._underline.place(x=0, y=35)
        self._ul_rect = self._underline.create_rectangle(0,0,85,2, fill=ACCENT, outline="")

        for i, (key, icon) in enumerate(tabs):
            b = ctk.CTkButton(nav, text=f"{icon}  {key.upper()}", height=36,
                              corner_radius=0, fg_color="transparent",
                              text_color=TEXT_DIM, hover_color=BORDER,
                              font=ctk.CTkFont(size=11, weight="bold"),
                              command=lambda k=key: self.select_tab(k))
            b.grid(row=0, column=i, sticky="ew")
            self._tab_btns[key] = (b, i)

    def select_tab(self, key):
        # hide all
        for f in (self._frame_chat, self._frame_clip,
                  self._frame_notes, self._frame_tools):
            f.grid_forget()

        # reset button colours
        for k, (btn, _) in self._tab_btns.items():
            btn.configure(text_color=TEXT_DIM if k != key else TEXT)

        # move underline
        idx = self._tab_btns[key][1]
        seg = 340 // 4
        x0, x1 = idx*seg, idx*seg+seg
        self._underline.coords(self._ul_rect, x0, 0, x1, 2)

        # show tab
        frames = {"chat":  self._frame_chat, "clip": self._frame_clip,
                  "notes": self._frame_notes, "tools": self._frame_tools}
        frames[key].grid(row=2, column=0, sticky="nsew", padx=12, pady=10)

        if key == "clip":
            self._refresh_clip_ui()

    # ── CONTENT AREA ─────────────────────────────────────────
    def _build_content(self):
        self._frame_chat  = self._make_frame()
        self._frame_clip  = self._make_frame()
        self._frame_notes = self._make_frame()
        self._frame_tools = self._make_frame()

        self._build_chat_tab()
        self._build_clip_tab()
        self._build_notes_tab()
        self._build_tools_tab()

    def _make_frame(self):
        f = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        f.grid_columnconfigure(0, weight=1)
        f.grid_rowconfigure(0, weight=1)
        return f

    # ═══════════════════════════════════════════════════════
    #  TAB 1 – Chat / Assistant
    # ═══════════════════════════════════════════════════════
    def _build_chat_tab(self):
        f = self._frame_chat
        f.grid_rowconfigure(0, weight=1)
        f.grid_rowconfigure(1, weight=0)

        # Scroll box
        self._chat_scroll = ctk.CTkScrollableFrame(f, fg_color=PANEL, corner_radius=10,
                                                    scrollbar_button_color=BORDER,
                                                    scrollbar_button_hover_color=MUTED)
        self._chat_scroll.grid(row=0, column=0, sticky="nsew", pady=(0,8))
        self._chat_scroll.grid_columnconfigure(0, weight=1)

        # Input row
        inp = ctk.CTkFrame(f, fg_color="transparent")
        inp.grid(row=1, column=0, sticky="ew")
        inp.grid_columnconfigure(0, weight=1)

        self._chat_entry = ctk.CTkEntry(inp, placeholder_text="Schreib mir was…",
                                        fg_color=PANEL, border_color=BORDER,
                                        text_color=TEXT, corner_radius=10,
                                        font=ctk.CTkFont(size=12))
        self._chat_entry.grid(row=0, column=0, sticky="ew", padx=(0,6))
        self._chat_entry.bind("<Return>", lambda _: self._send_msg())

        send_btn = ctk.CTkButton(inp, text="➔", width=38, height=38, corner_radius=10,
                                 fg_color=ACCENT, text_color=BG, hover_color="#6a9de8",
                                 font=ctk.CTkFont(size=14, weight="bold"),
                                 command=self._send_msg)
        send_btn.grid(row=0, column=1)

        # Welcome bubble
        self._add_bubble("Aether", "Hey! Ich bin Aether Buddy.\nSchreib 'hilfe' für alle Befehle.", False)

    def _add_bubble(self, sender, text, is_user):
        row = ctk.CTkFrame(self._chat_scroll, fg_color="transparent")
        row.pack(fill="x", pady=3)

        bg  = ACCENT if is_user else PANEL
        clr = BG    if is_user else TEXT
        side = "right" if is_user else "left"
        pad  = (50,4) if is_user else (4,50)

        bubble = ctk.CTkFrame(row, fg_color=bg, corner_radius=14)
        bubble.pack(side=side, padx=pad)

        ctk.CTkLabel(bubble, text=text, font=ctk.CTkFont(size=12),
                     text_color=clr, justify="left", wraplength=200).pack(padx=12, pady=8)

        try:
            self._chat_scroll._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    def _send_msg(self):
        msg = self._chat_entry.get().strip()
        if not msg: return
        self._add_bubble("Du", msg, True)
        self._chat_entry.delete(0, "end")
        threading.Thread(target=self._handle_cmd, args=(msg,), daemon=True).start()

    def _handle_cmd(self, query):
        time.sleep(0.05)
        intent, data = parse_intent(query)

        def reply(txt):
            self.after(0, lambda: self._add_bubble("Aether", txt, False))

        if intent == "youtube":
            url = f"https://www.youtube.com/results?search_query={str(data).replace(' ', '+')}"
            webbrowser.open(url)
            reply(f"Suche '{data}' auf YouTube 🎵")

        elif intent == "translate":
            lang_code = LANG_MAP.get(data["lang"].lower(), "en")
            url = (f"https://translate.google.com/?sl=auto&tl={lang_code}"
                   f"&text={data['text'].replace(' ','%20')}&op=translate")
            webbrowser.open(url)
            reply(f"Übersetze '{data['text']}' ins {data['lang']} 🌍")

        elif intent == "wikipedia":
            webbrowser.open(f"https://de.wikipedia.org/wiki/Special:Search?search={str(data).replace(' ','+')}")
            reply(f"Wikipedia: '{data}' geöffnet 📖")

        elif intent == "amazon":
            webbrowser.open(f"https://www.amazon.de/s?k={str(data).replace(' ','+')}")
            reply(f"Amazon-Suche: '{data}' 🛒")

        elif intent == "reddit":
            webbrowser.open(f"https://www.reddit.com/search/?q={str(data).replace(' ','+')}")
            reply(f"Reddit-Suche: '{data}' geöffnet 🔍")

        elif intent == "weather":
            webbrowser.open(f"https://www.google.com/search?q=wetter+{str(data).replace(' ','+')}")
            reply(f"Wetter für '{data}' gesucht ☀️")

        elif intent == "open_url":
            url = f"https://{data}" if not str(data).startswith("http") else data
            webbrowser.open(url)
            reply(f"Öffne {data} im Browser 🌐")

        elif intent == "google":
            webbrowser.open(f"https://www.google.com/search?q={str(data).replace(' ','+')}")
            reply(f"Google: '{data}' 🔍")

        elif intent == "calc":
            safe = set("0123456789+-*/(). ")
            try:
                if all(c in safe for c in str(data)):
                    result = eval(str(data))
                    reply(f"= {result} 🔢")
                else:
                    reply("Nur Zahlen & Operatoren erlaubt.")
            except Exception:
                reply("Ungültige Formel.")

        elif intent == "clean":
            reply("Bereinigung läuft…")
            sys_t = os.path.join(os.environ.get("SystemRoot","C:\\Windows"), "Temp")
            usr_t = os.environ.get("TEMP","")
            freed = clean_dir(sys_t) + (clean_dir(usr_t) if usr_t else 0)
            reply(f"Fertig! {fmt_bytes(freed)} freigegeben 🧹")

        elif intent == "disk":
            try:
                t, u, fr = shutil.disk_usage("C:\\")
                reply(f"Laufwerk C:\n• Gesamt: {fmt_bytes(t)}\n• Belegt: {fmt_bytes(u)}\n• Frei: {fmt_bytes(fr)}")
            except Exception:
                reply("Fehler beim Lesen der Disk-Info.")

        elif intent in ("shutdown","restart","sleep"):
            cmds = {"shutdown":"shutdown /s /t 10",
                    "restart": "shutdown /r /t 10", "sleep":""}
            msgs = {"shutdown":"PC fährt in 10 s herunter 🔴",
                    "restart": "PC startet in 10 s neu 🔄", "sleep":"Ruhezustand aktiviert 💤"}
            reply(msgs[intent])
            if intent == "sleep":
                if IS_WINDOWS: ctypes.windll.PowrProf.SetSuspendState(0,1,0)
            else:
                os.system(cmds[intent])

        elif intent == "help":
            reply(
                "💬 BEFEHLE:\n"
                "• spiel <lied> auf youtube\n"
                "• übersetze <text> auf englisch\n"
                "• wetter in <stadt>\n"
                "• wikipedia <thema>\n"
                "• amazon / reddit <suche>\n"
                "• öffne <website.de>\n"
                "• calc <formel>\n"
                "• clean / speicher\n"
                "• starte <app>\n"
                "• screenshot / aufnahme starten\n"
                "• shutdown / restart / sleep"
            )

        elif intent == "joke":
            reply(random.choice(JOKES) + " 😄")

        elif intent == "app":
            exe = APP_MAP.get(str(data).lower(), str(data))
            try:
                subprocess.Popen(f"start {exe}", shell=True)
                reply(f"Starte '{data}' ▶️")
            except Exception as e:
                reply(f"Fehler: {e}")

        elif intent == "fallback":
            # smart fallback → always google it
            webbrowser.open(f"https://www.google.com/search?q={query.replace(' ','+')}")
            reply(f"Habe '{query}' für dich gegoogelt 🔍")

    # ═══════════════════════════════════════════════════════
    #  TAB 2 – Clipboard
    # ═══════════════════════════════════════════════════════
    def _build_clip_tab(self):
        f = self._frame_clip
        f.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(f, text="CLIPBOARD VERLAUF", font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=TEXT_DIM).grid(row=0, column=0, sticky="w", pady=(0,6))

        self._clip_scroll = ctk.CTkScrollableFrame(f, fg_color=PANEL, corner_radius=10)
        self._clip_scroll.grid(row=1, column=0, sticky="nsew")
        self._clip_scroll.grid_columnconfigure(0, weight=1)

        self._clip_toast = ctk.CTkLabel(f, text="", font=ctk.CTkFont(size=10),
                                         text_color=GREEN)
        self._clip_toast.grid(row=2, column=0, pady=(4,0))

    def _poll_clipboard(self):
        if not self.winfo_exists(): return
        try:
            txt = self.clipboard_get().strip()
            if txt and txt != self._last_clip:
                self._last_clip = txt
                if txt not in self.clipboard_hist:
                    self.clipboard_hist.insert(0, txt)
                    self.clipboard_hist = self.clipboard_hist[:15]
                    self._refresh_clip_ui()
        except Exception:
            pass
        self.after(1200, self._poll_clipboard)

    def _refresh_clip_ui(self):
        for w in self._clip_scroll.winfo_children():
            w.destroy()

        if not self.clipboard_hist:
            ctk.CTkLabel(self._clip_scroll, text="Noch kein Verlauf.\nKopiere etwas!",
                         font=ctk.CTkFont(size=12), text_color=TEXT_DIM).pack(pady=40)
            return

        for txt in self.clipboard_hist:
            card = ctk.CTkFrame(self._clip_scroll, fg_color=BORDER, corner_radius=8)
            card.pack(fill="x", pady=3)

            preview = (txt[:55]+"…") if len(txt)>55 else txt
            lbl = ctk.CTkLabel(card, text=preview, font=ctk.CTkFont(size=11),
                                text_color=TEXT, anchor="w", justify="left", wraplength=240)
            lbl.pack(side="left", padx=10, pady=8, fill="x", expand=True)

            for widget in (lbl, card):
                widget.bind("<Button-1>", lambda e, t=txt: self._copy(t))

            ctk.CTkButton(card, text="✕", width=22, height=22,
                          fg_color="transparent", text_color=TEXT_DIM,
                          hover_color=RED,
                          command=lambda t=txt: self._del_clip(t)).pack(side="right", padx=6)

    def _copy(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)
        self._last_clip = text
        self._clip_toast.configure(text="✓ Kopiert")
        self.after(2000, lambda: self._clip_toast.configure(text=""))

    def _del_clip(self, text):
        if text in self.clipboard_hist:
            self.clipboard_hist.remove(text)
            self._refresh_clip_ui()

    # ═══════════════════════════════════════════════════════
    #  TAB 3 – Notes / Todo
    # ═══════════════════════════════════════════════════════
    def _build_notes_tab(self):
        f = self._frame_notes
        f.grid_rowconfigure(1, weight=1)
        f.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(f, text="NOTIZ", font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=TEXT_DIM).grid(row=0, column=0, sticky="w", pady=(0,4))

        self._notes_tb = ctk.CTkTextbox(f, fg_color=PANEL, corner_radius=10,
                                         font=ctk.CTkFont(size=12), text_color=TEXT,
                                         border_color=BORDER, border_width=1)
        self._notes_tb.grid(row=1, column=0, sticky="nsew", pady=(0,10))
        self._notes_tb.insert("0.0", self.app_data.get("notes",""))
        self._notes_tb.bind("<KeyRelease>", self._queue_save)

        # Todo section
        ctk.CTkLabel(f, text="TO-DO", font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=TEXT_DIM).grid(row=2, column=0, sticky="w", pady=(0,4))

        todo_wrap = ctk.CTkFrame(f, fg_color=PANEL, corner_radius=10)
        todo_wrap.grid(row=3, column=0, sticky="nsew")
        todo_wrap.grid_columnconfigure(0, weight=1)
        todo_wrap.grid_rowconfigure(1, weight=1)

        add_row = ctk.CTkFrame(todo_wrap, fg_color="transparent")
        add_row.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        add_row.grid_columnconfigure(0, weight=1)

        self._todo_entry = ctk.CTkEntry(add_row, placeholder_text="Neue Aufgabe…",
                                         fg_color=BORDER, border_color=MUTED,
                                         text_color=TEXT, height=30)
        self._todo_entry.grid(row=0, column=0, sticky="ew", padx=(0,6))
        self._todo_entry.bind("<Return>", lambda _: self._add_todo())

        ctk.CTkButton(add_row, text="+", width=30, height=30,
                      fg_color=ACCENT, text_color=BG, hover_color="#6a9de8",
                      command=self._add_todo).grid(row=0, column=1)

        self._todo_scroll = ctk.CTkScrollableFrame(todo_wrap, fg_color="transparent")
        self._todo_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0,10))
        self._todo_scroll.grid_columnconfigure(0, weight=1)
        self._refresh_todos()

    def _queue_save(self, _=None):
        if self._save_timer: self.after_cancel(self._save_timer)
        self._save_timer = self.after(1000, self._save_notes)

    def _save_notes(self):
        self.app_data["notes"] = self._notes_tb.get("0.0","end-1c")
        save_data(self.app_data)

    def _refresh_todos(self):
        for w in self._todo_scroll.winfo_children():
            w.destroy()
        todos = self.app_data.get("todos", [])
        if not todos:
            ctk.CTkLabel(self._todo_scroll, text="Keine Aufgaben.",
                         font=ctk.CTkFont(size=12), text_color=TEXT_DIM).pack(pady=20)
            return
        for i, t in enumerate(todos):
            row = ctk.CTkFrame(self._todo_scroll, fg_color="transparent")
            row.pack(fill="x", pady=2)
            var = ctk.BooleanVar(value=t["done"])
            clr = MUTED if t["done"] else TEXT
            ctk.CTkCheckBox(row, text=t["task"], variable=var,
                            font=ctk.CTkFont(size=11, overstrike=t["done"]),
                            text_color=clr,
                            command=lambda idx=i, v=var: self._toggle_todo(idx, v.get())
                            ).pack(side="left", fill="x", expand=True)
            ctk.CTkButton(row, text="✕", width=22, height=22,
                          fg_color="transparent", text_color=TEXT_DIM,
                          hover_color=RED,
                          command=lambda idx=i: self._del_todo(idx)).pack(side="right")

    def _add_todo(self):
        task = self._todo_entry.get().strip()
        if not task: return
        self._todo_entry.delete(0,"end")
        self.app_data["todos"].append({"task": task, "done": False})
        save_data(self.app_data); self._refresh_todos()

    def _toggle_todo(self, idx, val):
        self.app_data["todos"][idx]["done"] = val
        save_data(self.app_data); self._refresh_todos()

    def _del_todo(self, idx):
        self.app_data["todos"].pop(idx)
        save_data(self.app_data); self._refresh_todos()

    # ═══════════════════════════════════════════════════════
    #  TAB 4 – Tools
    # ═══════════════════════════════════════════════════════
    def _build_tools_tab(self):
        f = self._frame_tools
        f.grid_rowconfigure(99, weight=1)  # push everything up

        row_idx = 0

        def section(label, r):
            ctk.CTkLabel(f, text=label, font=ctk.CTkFont(size=10, weight="bold"),
                         text_color=TEXT_DIM).grid(row=r, column=0, sticky="w", pady=(8,3))

        def card(r):
            c = ctk.CTkFrame(f, fg_color=PANEL, corner_radius=10)
            c.grid(row=r, column=0, sticky="ew", pady=(0,6))
            c.grid_columnconfigure((0,1), weight=1)
            return c

        # ── Screen Recorder ───────────────────────────────
        section("🎬  BILDSCHIRMAUFNAHME", row_idx); row_idx+=1
        rec_card = card(row_idx); row_idx+=1

        self._rec_btn = ctk.CTkButton(rec_card, text="● REC STARTEN",
                                       fg_color="#2a0f11", text_color=RED,
                                       hover_color="#3d1518",
                                       font=ctk.CTkFont(size=12, weight="bold"),
                                       corner_radius=8, height=38,
                                       command=self._toggle_recording)
        self._rec_btn.grid(row=0, column=0, columnspan=2, padx=10, pady=(10,4), sticky="ew")

        self._rec_status = ctk.CTkLabel(rec_card, text="Bereit",
                                         font=ctk.CTkFont(size=10), text_color=TEXT_DIM)
        self._rec_status.grid(row=1, column=0, columnspan=2, pady=(0,8))

        # ── Screenshot ────────────────────────────────────
        section("📸  SCREENSHOT", row_idx); row_idx+=1
        sc_card = card(row_idx); row_idx+=1

        ctk.CTkButton(sc_card, text="Screenshot aufnehmen",
                      fg_color=BORDER, text_color=TEXT, hover_color=MUTED,
                      font=ctk.CTkFont(size=12), corner_radius=8, height=36,
                      command=self._take_screenshot
                      ).grid(row=0, column=0, columnspan=2, padx=10, pady=10, sticky="ew")

        self._sc_label = ctk.CTkLabel(sc_card, text="", font=ctk.CTkFont(size=10),
                                       text_color=GREEN)
        self._sc_label.grid(row=1, column=0, columnspan=2, pady=(0,8))

        # ── Color Picker ─────────────────────────────────
        section("🎨  FARB-PICKER", row_idx); row_idx+=1
        cp_card = card(row_idx); row_idx+=1

        ctk.CTkButton(cp_card, text="Pixel-Farbe aufnehmen",
                      fg_color=BORDER, text_color=TEXT, hover_color=MUTED,
                      font=ctk.CTkFont(size=12), corner_radius=8, height=36,
                      command=self._launch_color_picker
                      ).grid(row=0, column=0, columnspan=2, padx=10, pady=10, sticky="ew")

        self._cp_preview = tk.Canvas(cp_card, width=24, height=24, bg=PANEL,
                                      highlightthickness=0)
        self._cp_preview.grid(row=1, column=0, padx=(12,4), pady=(0,8), sticky="w")
        self._cp_rect = self._cp_preview.create_rectangle(0,0,24,24, fill=PANEL, outline="")
        self._cp_hex_lbl = ctk.CTkLabel(cp_card, text="—", font=ctk.CTkFont(size=11),
                                          text_color=TEXT)
        self._cp_hex_lbl.grid(row=1, column=1, sticky="w", pady=(0,8))

        # ── Volume ───────────────────────────────────────
        section("🔊  LAUTSTÄRKE", row_idx); row_idx+=1
        vol_card = card(row_idx); row_idx+=1
        vol_card.grid_columnconfigure((0,1,2), weight=1)

        for i,(txt,act) in enumerate([("- Vol","-"),("Mute","m"),("+ Vol","+")]):
            ctk.CTkButton(vol_card, text=txt, height=32, corner_radius=8,
                          fg_color=BORDER, text_color=TEXT, hover_color=MUTED,
                          command=lambda a=act: vol_key(a)
                          ).grid(row=0, column=i, padx=5, pady=8, sticky="ew")

        # ── Quick Actions ─────────────────────────────────
        section("⚡  QUICK ACTIONS", row_idx); row_idx+=1
        qa_card = card(row_idx); row_idx+=1
        qa_card.grid_columnconfigure((0,1), weight=1)

        actions = [
            ("Papierkorb leeren", self._empty_bin),
            ("Temp aufräumen",   self._clean_temps),
            ("Task-Manager",     lambda: subprocess.Popen("taskmgr.exe", shell=True)),
            ("Terminal",         lambda: subprocess.Popen("start cmd.exe", shell=True)),
        ]
        for i, (txt, cmd) in enumerate(actions):
            ctk.CTkButton(qa_card, text=txt, height=32, corner_radius=8,
                          fg_color=BORDER, text_color=TEXT, hover_color=MUTED,
                          font=ctk.CTkFont(size=11),
                          command=cmd).grid(row=i//2, column=i%2,
                                            padx=5, pady=4, sticky="ew")

    # ── Recording logic ──────────────────────────────────────
    def _toggle_recording(self):
        if self._recorder.recording:
            self._recorder.stop()
            if self._rec_timer_id:
                self.after_cancel(self._rec_timer_id)
                self._rec_timer_id = None
            self._rec_btn.configure(text="● REC STARTEN", fg_color="#2a0f11",
                                     text_color=RED)
            path = self._recorder.save_path
            self._rec_status.configure(text=f"Gespeichert 💾", text_color=GREEN)
            # notify chat
            self.after(0, lambda: self._add_bubble("Aether",
                f"Aufnahme beendet!\nGespeichert: {os.path.basename(path)}\n📁 {VIDEO_DIR}", False))
        else:
            self._recorder.start()
            self._rec_btn.configure(text="■ STOP", fg_color="#3d0c10", text_color=RED)
            self._tick_timer()
            self.after(0, lambda: self._add_bubble("Aether",
                "Bildschirmaufnahme gestartet! 🔴\nGehe zum Chat-Tab für Status.", False))

    def _tick_timer(self):
        if not self._recorder.recording:
            return
        s = self._recorder.elapsed
        self._rec_status.configure(text=f"● REC  {s//60:02d}:{s%60:02d}",
                                    text_color=RED)
        self._rec_timer_id = self.after(1000, self._tick_timer)

    # ── Screenshot logic ─────────────────────────────────────
    def _take_screenshot(self):
        # Hide buddy, wait, snap, restore
        self.attributes("-alpha", 0)
        self.update()
        time.sleep(0.25)

        ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(SHOT_DIR, f"Screenshot_{ts}.png")
        img  = ImageGrab.grab()
        img.save(path)

        self.attributes("-alpha", 0.97)
        self._sc_label.configure(text=f"✓ Gespeichert!")
        self.after(3000, lambda: self._sc_label.configure(text=""))

        # Open it
        os.startfile(path)

        self._add_bubble("Aether",
                         f"Screenshot gespeichert 📸\n{os.path.basename(path)}", False)

    # ── Color Picker logic ───────────────────────────────────
    def _launch_color_picker(self):
        """Grabs a fullscreen snapshot, then overlays a full-screen tkinter window
        so the user can click a pixel to read its colour."""
        snap = ImageGrab.grab()
        sw, sh = snap.size

        picker_win = tk.Toplevel(self)
        picker_win.overrideredirect(True)
        picker_win.attributes("-topmost", True)
        picker_win.geometry(f"{sw}x{sh}+0+0")
        picker_win.configure(cursor="crosshair")

        tk_img = ImageTk.PhotoImage(snap)
        canvas = tk.Canvas(picker_win, width=sw, height=sh, cursor="crosshair",
                           highlightthickness=0)
        canvas.pack()
        canvas.create_image(0,0, anchor="nw", image=tk_img)
        canvas._img_ref = tk_img  # keep reference

        def on_pick(event):
            r, g, b = snap.getpixel((event.x, event.y))[:3]
            hex_val  = f"#{r:02X}{g:02X}{b:02X}"

            picker_win.destroy()

            # Update UI
            self._cp_preview.configure(bg=hex_val)
            self._cp_preview.itemconfig(self._cp_rect, fill=hex_val)
            self._cp_hex_lbl.configure(text=hex_val)

            # Copy to clipboard
            self.clipboard_clear()
            self.clipboard_append(hex_val)
            self._last_clip = hex_val

            self._add_bubble("Aether",
                f"Farbe kopiert! 🎨\n{hex_val}\nRGB({r}, {g}, {b})", False)

        canvas.bind("<Button-1>", on_pick)
        picker_win.bind("<Escape>", lambda _: picker_win.destroy())

    # ── Quick action helpers ──────────────────────────────────
    def _empty_bin(self):
        sz = recycle_size()
        if sz == 0:
            messagebox.showinfo("Aether", "Papierkorb ist bereits leer.")
            return
        if messagebox.askyesno("Papierkorb leeren",
                               f"Wirklich leeren? ({fmt_bytes(sz)})"):
            empty_recycle()
            self._add_bubble("Aether", "Papierkorb geleert 🗑️", False)

    def _clean_temps(self):
        self._add_bubble("Aether", "Bereinigung läuft…", False)
        def run():
            sys_t = os.path.join(os.environ.get("SystemRoot","C:\\Windows"), "Temp")
            usr_t = os.environ.get("TEMP","")
            freed = clean_dir(sys_t) + (clean_dir(usr_t) if usr_t else 0)
            self.after(0, lambda: self._add_bubble("Aether", f"Fertig! {fmt_bytes(freed)} freigegeben 🧹", False))
        threading.Thread(target=run, daemon=True).start()

    # ── Window controls ──────────────────────────────────────
    def _toggle_pin(self):
        self._is_topmost = not self._is_topmost
        self.attributes("-topmost", self._is_topmost)

    def _minimize(self):
        self.overrideredirect(False)
        self.iconify()
        self.bind("<Map>", lambda _: (self.overrideredirect(True), self.unbind("<Map>")))


# ─────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = AetherBuddy()
    app.mainloop()
