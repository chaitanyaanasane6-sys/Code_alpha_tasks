
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import requests
import threading
import sqlite3
import csv
import os
import urllib.parse
from datetime import datetime

# Optional text-to-speech
try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    pyttsx3 = None
    TTS_AVAILABLE = False


# =====================================================
# CONFIGURATION
# =====================================================

APP_NAME = "POLYGLOT AI"
MAX_CHARS = 5000

DATA_DIR = "data"
DB_FILE = os.path.join(DATA_DIR, "polyglot.db")

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG = "#0B1020"
SIDEBAR = "#11182B"
CARD = "#151E33"
INPUT_BG = "#10192B"
PURPLE = "#6656DF"
PURPLE_HOVER = "#5144B8"
TEXT = "#E2E8F0"
MUTED = "#94A3B8"
GREEN = "#34D399"
RED = "#F87171"


# =====================================================
# LANGUAGES
# =====================================================

LANGUAGES = {
    "Auto Detect": "auto",
    "English": "en",
    "Hindi": "hi",
    "Marathi": "mr",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Italian": "it",
    "Portuguese": "pt",
    "Russian": "ru",
    "Arabic": "ar",
    "Bengali": "bn",
    "Tamil": "ta",
    "Telugu": "te",
    "Gujarati": "gu",
    "Punjabi": "pa",
    "Urdu": "ur",
    "Japanese": "ja",
    "Korean": "ko",
    "Chinese Simplified": "zh-CN",
    "Chinese Traditional": "zh-TW",
    "Dutch": "nl",
    "Turkish": "tr",
    "Thai": "th",
    "Vietnamese": "vi",
    "Indonesian": "id",
    "Nepali": "ne",
    "Sinhala": "si",
    "Polish": "pl",
    "Ukrainian": "uk",
    "Swedish": "sv",
    "Danish": "da",
    "Finnish": "fi",
    "Greek": "el",
    "Hebrew": "he",
    "Persian": "fa",
    "Romanian": "ro",
    "Hungarian": "hu",
    "Czech": "cs",
    "Swahili": "sw",
}


# =====================================================
# DATABASE MANAGEMENT
# =====================================================

def get_connection():
    os.makedirs(DATA_DIR, exist_ok=True)
    return sqlite3.connect(DB_FILE)


def init_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS translations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                target TEXT NOT NULL,
                original TEXT NOT NULL,
                translated TEXT NOT NULL,
                service TEXT,
                created_at TEXT NOT NULL
            )
        """)


def save_translation(source, target, original, translated, service):
    date = datetime.now().strftime("%d-%m-%Y %I:%M %p")

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO translations
            (source, target, original, translated, service, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            source, target, original,
            translated, service, date
        ))


def get_translations():
    with get_connection() as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT * FROM translations
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_translation_count():
    with get_connection() as connection:
        result = connection.execute(
            "SELECT COUNT(*) FROM translations"
        ).fetchone()

        return result[0]


def delete_translation(record_id):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM translations WHERE id = ?",
            (record_id,)
        )


def delete_all_translations():
    with get_connection() as connection:
        connection.execute("DELETE FROM translations")


def export_translations():
    rows = get_translations()

    if not rows:
        messagebox.showinfo("Export", "No translations available.")
        return

    filename = os.path.join(DATA_DIR, "polyglot_translations.csv")

    with open(filename, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)

        writer.writerow([
            "ID", "Source", "Target",
            "Original Text", "Translated Text",
            "Service", "Date"
        ])

        for row in rows:
            writer.writerow([
                row["id"],
                row["source"],
                row["target"],
                row["original"],
                row["translated"],
                row["service"],
                row["created_at"]
            ])

    messagebox.showinfo(
        "Export Successful",
        f"CSV saved successfully:\n{os.path.abspath(filename)}"
    )


# =====================================================
# TRANSLATION ENGINE
# =====================================================

def google_translate(text, source, target):

    params = {
        "client": "gtx",
        "sl": source,
        "tl": target,
        "dt": "t",
        "q": text
    }

    url = (
        "https://translate.googleapis.com/translate_a/single?"
        + urllib.parse.urlencode(params)
    )

    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=20
    )

    response.raise_for_status()
    data = response.json()

    translated = "".join(
        part[0]
        for part in data[0]
        if part and isinstance(part[0], str)
    )

    if not translated:
        raise Exception("Empty translation received.")

    detected = data[2] if len(data) > 2 else None

    return translated, detected


def mymemory_translate(text, source, target):

    # MyMemory requires a specific source language.
    # English is used as fallback when auto-detection is selected.
    source = "en" if source == "auto" else source

    response = requests.get(
        "https://api.mymemory.translated.net/get",
        params={
            "q": text,
            "langpair": f"{source}|{target}"
        },
        timeout=20
    )

    response.raise_for_status()
    data = response.json()

    if data.get("responseStatus") != 200:
        raise Exception(
            data.get("responseDetails", "MyMemory failed.")
        )

    translated = data.get(
        "responseData", {}
    ).get("translatedText", "")

    if not translated:
        raise Exception("Empty translation received.")

    return translated, source


def translate_text(text, source, target):

    if source != "auto" and source == target:
        return {
            "success": True,
            "text": text,
            "service": "Same Language",
            "detected": None
        }

    errors = []

    try:
        translated, detected = google_translate(
            text, source, target
        )

        return {
            "success": True,
            "text": translated,
            "service": "Google Translate",
            "detected": detected
        }

    except Exception as error:
        errors.append("Google: " + str(error))

    try:
        translated, detected = mymemory_translate(
            text, source, target
        )

        return {
            "success": True,
            "text": translated,
            "service": "MyMemory",
            "detected": detected
        }

    except Exception as error:
        errors.append("MyMemory: " + str(error))

    return {
        "success": False,
        "text": "",
        "service": None,
        "detected": None,
        "error": "\n".join(errors)
    }


# =====================================================
# TEXT TO SPEECH
# =====================================================

def speak_text(text):

    if not TTS_AVAILABLE or not text.strip():
        return False

    def worker():
        try:
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
            engine.stop()
        except Exception as error:
            print("Speech error:", error)

    threading.Thread(
        target=worker,
        daemon=True
    ).start()

    


# =====================================================
# MAIN APPLICATION
# =====================================================

class PolyglotAI:

    def __init__(self, root):

        self.root = root

        self.root.title("POLYGLOT AI | Smart Translator")
        self.root.geometry("1300x850")
        self.root.minsize(1000, 680)
        self.root.configure(fg_color=BG)

        init_database()

        self.history = get_translations()
        self.busy = False
        self.current_page = "translate"
        self.appearance = "dark"

        self.source_var = tk.StringVar(value="Auto Detect")
        self.target_var = tk.StringVar(value="Hindi")

        self._build_layout()
        self.show_page("translate")

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # =================================================
    # MAIN LAYOUT
    # =================================================

    def _build_layout(self):

        self.sidebar = ctk.CTkFrame(
            self.root,
            width=235,
            corner_radius=0,
            fg_color=SIDEBAR
        )

        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.main_area = ctk.CTkFrame(
            self.root,
            corner_radius=0,
            fg_color=BG
        )

        self.main_area.pack(
            side="right",
            fill="both",
            expand=True
        )

        self._build_sidebar()

        self.content = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent"
        )

        self.content.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=25
        )

    # =================================================
    # SIDEBAR
    # =================================================

    def _build_sidebar(self):

        logo = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent"
        )

        logo.pack(fill="x", padx=20, pady=(30, 38))

        ctk.CTkLabel(
            logo,
            text="◈",
            font=("Segoe UI", 38, "bold"),
            text_color="#8B7CFF"
        ).pack(side="left")

        logo_text = ctk.CTkFrame(
            logo,
            fg_color="transparent"
        )

        logo_text.pack(side="left", padx=9)

        ctk.CTkLabel(
            logo_text,
            text="POLYGLOT",
            font=("Segoe UI", 19, "bold"),
            text_color="white"
        ).pack(anchor="w")

        ctk.CTkLabel(
            logo_text,
            text="AI TRANSLATOR",
            font=("Segoe UI", 9, "bold"),
            text_color="#8B7CFF"
        ).pack(anchor="w")

        ctk.CTkLabel(
            self.sidebar,
            text="WORKSPACE",
            font=("Segoe UI", 10, "bold"),
            text_color="#68758F"
        ).pack(anchor="w", padx=23, pady=(0, 12))

        self.nav_buttons = {}

        nav_items = [
            ("translate", "🌐   Translate"),
            ("history", "◷   History"),
            ("settings", "⚙   Settings")
        ]

        for key, label in nav_items:

            button = ctk.CTkButton(
                self.sidebar,
                text=label,
                anchor="w",
                height=47,
                corner_radius=10,
                font=("Segoe UI", 13),
                fg_color="transparent",
                hover_color="#202B45",
                text_color="#CBD5E1",
                command=lambda k=key: self.show_page(k)
            )

            button.pack(fill="x", padx=13, pady=4)
            self.nav_buttons[key] = button

        ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent"
        ).pack(fill="both", expand=True)

        ctk.CTkFrame(
            self.sidebar,
            height=1,
            fg_color="#28334A"
        ).pack(fill="x", padx=18, pady=12)

        ctk.CTkLabel(
            self.sidebar,
            text="●  SYSTEM ONLINE",
            text_color=GREEN,
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", padx=23, pady=8)

        ctk.CTkLabel(
            self.sidebar,
            text="Version 2.0.0\nPython + SQLite",
            justify="left",
            text_color="#64748B",
            font=("Segoe UI", 10)
        ).pack(anchor="w", padx=23, pady=(0, 25))

    # =================================================
    # PAGE NAVIGATION
    # =================================================

    def show_page(self, page):

        self.current_page = page

        for widget in self.content.winfo_children():
            widget.destroy()

        for key, button in self.nav_buttons.items():

            if key == page:
                button.configure(
                    fg_color="#39316D",
                    text_color="white"
                )
            else:
                button.configure(
                    fg_color="transparent",
                    text_color="#CBD5E1"
                )

        if page == "translate":
            self.build_translate_page()

        elif page == "history":
            self.build_history_page()

        elif page == "settings":
            self.build_settings_page()

    # =================================================
    # HEADER
    # =================================================

    def page_header(self, title, subtitle):

        ctk.CTkLabel(
            self.content,
            text=title,
            font=("Segoe UI", 29, "bold"),
            text_color="white"
        ).pack(anchor="w")

        ctk.CTkLabel(
            self.content,
            text=subtitle,
            font=("Segoe UI", 12),
            text_color=MUTED
        ).pack(anchor="w", pady=(5, 20))

    # =================================================
    # STATISTICS CARD
    # =================================================

    def create_stat_card(self, parent, heading, value, accent):

        card = ctk.CTkFrame(
            parent,
            fg_color=CARD,
            corner_radius=13,
            height=88
        )

        card.pack_propagate(False)

        ctk.CTkLabel(
            card,
            text=heading,
            font=("Segoe UI", 10, "bold"),
            text_color=MUTED
        ).pack(anchor="w", padx=15, pady=(13, 2))

        ctk.CTkLabel(
            card,
            text=value,
            font=("Segoe UI", 21, "bold"),
            text_color=accent
        ).pack(anchor="w", padx=15)

        return card

    # =================================================
    # TRANSLATION PAGE
    # =================================================

    def build_translate_page(self):

        self.page_header(
            "Language Translator",
            "Break language barriers with POLYGLOT AI."
        )

        # Statistics

        stats = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )

        stats.pack(fill="x", pady=(0, 16))

        stat_data = [
            ("TOTAL TRANSLATIONS", str(get_translation_count()), PURPLE),
            ("SUPPORTED LANGUAGES", str(len(LANGUAGES) - 1), "#0D9488"),
            ("MAXIMUM TEXT", "5,000 chars", "#D97706")
        ]

        for index, (heading, value, color) in enumerate(stat_data):

            card = self.create_stat_card(
                stats, heading, value, color
            )

            card.pack(
                side="left",
                fill="x",
                expand=True,
                padx=(0 if index == 0 else 7, 0 if index == 2 else 7)
            )

        # Language selector

        language_bar = ctk.CTkFrame(
            self.content,
            fg_color=CARD,
            corner_radius=13,
            height=75
        )

        language_bar.pack(fill="x", pady=(0, 16))
        language_bar.pack_propagate(False)

        inner = ctk.CTkFrame(
            language_bar,
            fg_color="transparent"
        )

        inner.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=12
        )

        ctk.CTkLabel(
            inner,
            text="FROM",
            font=("Segoe UI", 10, "bold"),
            text_color=MUTED
        ).pack(side="left", padx=(0, 10))

        self.source_menu = ctk.CTkOptionMenu(
            inner,
            values=list(LANGUAGES.keys()),
            variable=self.source_var,
            width=175,
            height=38,
            fg_color="#27334D",
            button_color=PURPLE,
            button_hover_color=PURPLE_HOVER
        )

        self.source_menu.pack(side="left")

        ctk.CTkButton(
            inner,
            text="⇄",
            width=48,
            height=38,
            font=("Segoe UI", 22),
            fg_color="#39316D",
            hover_color=PURPLE_HOVER,
            command=self.swap_languages
        ).pack(side="left", padx=18)

        ctk.CTkLabel(
            inner,
            text="TO",
            font=("Segoe UI", 10, "bold"),
            text_color=MUTED
        ).pack(side="left", padx=(0, 10))

        target_languages = [
            name for name in LANGUAGES
            if name != "Auto Detect"
        ]

        self.target_menu = ctk.CTkOptionMenu(
            inner,
            values=target_languages,
            variable=self.target_var,
            width=175,
            height=38,
            fg_color="#27334D",
            button_color=PURPLE,
            button_hover_color=PURPLE_HOVER
        )

        self.target_menu.pack(side="left")

        # Editor area

        editor = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )

        editor.pack(fill="both", expand=True)

        editor.grid_columnconfigure(0, weight=1)
        editor.grid_columnconfigure(1, weight=1)
        editor.grid_rowconfigure(0, weight=1)

        # Input panel

        input_card = ctk.CTkFrame(
            editor,
            fg_color=CARD,
            corner_radius=15
        )

        input_card.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 9)
        )

        input_header = ctk.CTkFrame(
            input_card,
            fg_color="transparent"
        )

        input_header.pack(
            fill="x",
            padx=16,
            pady=(15, 8)
        )

        ctk.CTkLabel(
            input_header,
            text="SOURCE TEXT",
            font=("Segoe UI", 11, "bold"),
            text_color="#A5B4FC"
        ).pack(side="left")

        self.counter = ctk.CTkLabel(
            input_header,
            text="0 / 5000",
            font=("Segoe UI", 10),
            text_color=MUTED
        )

        self.counter.pack(side="right")

        self.input_box = ctk.CTkTextbox(
            input_card,
            font=("Segoe UI", 14),
            wrap="word",
            fg_color=INPUT_BG,
            text_color=TEXT,
            border_width=1,
            border_color="#293653",
            corner_radius=10
        )

        self.input_box.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=8
        )

        self.input_box.bind(
            "<KeyRelease>",
            self.update_counter
        )

        input_footer = ctk.CTkFrame(
            input_card,
            fg_color="transparent"
        )

        input_footer.pack(
            fill="x",
            padx=15,
            pady=(7, 14)
        )

        ctk.CTkButton(
            input_footer,
            text="📋 Paste",
            width=85,
            height=32,
            fg_color="#39316D",
            hover_color=PURPLE_HOVER,
            command=self.paste_input
        ).pack(side="left", padx=(0, 7))

        ctk.CTkButton(
            input_footer,
            text="✕ Clear",
            width=85,
            height=32,
            fg_color="#293653",
            hover_color="#3B4A68",
            command=self.clear_input
        ).pack(side="left")

        ctk.CTkButton(
            input_footer,
            text="🔊 Listen",
            width=95,
            height=32,
            fg_color="#293653",
            hover_color="#3B4A68",
            command=self.speak_source
        ).pack(side="right")

        # Output panel

        output_card = ctk.CTkFrame(
            editor,
            fg_color=CARD,
            corner_radius=15
        )

        output_card.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(9, 0)
        )

        output_header = ctk.CTkFrame(
            output_card,
            fg_color="transparent"
        )

        output_header.pack(
            fill="x",
            padx=16,
            pady=(15, 8)
        )

        ctk.CTkLabel(
            output_header,
            text="TRANSLATED TEXT",
            font=("Segoe UI", 11, "bold"),
            text_color="#A5B4FC"
        ).pack(side="left")

        ctk.CTkButton(
            output_header,
            text="Copy",
            width=75,
            height=28,
            fg_color="#293653",
            hover_color="#3B4A68",
            command=self.copy_output
        ).pack(side="right")

        self.output_box = ctk.CTkTextbox(
            output_card,
            font=("Segoe UI", 14),
            wrap="word",
            fg_color=INPUT_BG,
            text_color="white",
            border_width=1,
            border_color="#293653",
            corner_radius=10
        )

        self.output_box.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=8
        )

        self.output_box.configure(state="disabled")

        output_footer = ctk.CTkFrame(
            output_card,
            fg_color="transparent"
        )

        output_footer.pack(
            fill="x",
            padx=15,
            pady=(7, 14)
        )

        self.result_info = ctk.CTkLabel(
            output_footer,
            text="Ready to translate",
            font=("Segoe UI", 10),
            text_color=MUTED
        )

        self.result_info.pack(side="left")

        ctk.CTkButton(
            output_footer,
            text="🔊 Listen",
            width=95,
            height=32,
            fg_color="#293653",
            hover_color="#3B4A68",
            command=self.speak_output
        ).pack(side="right")

        # Bottom actions

        bottom = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )

        bottom.pack(fill="x", pady=(15, 0))

        self.status_label = ctk.CTkLabel(
            bottom,
            text="● Ready",
            text_color=GREEN,
            font=("Segoe UI", 11)
        )

        self.status_label.pack(side="left")

        self.translate_btn = ctk.CTkButton(
            bottom,
            text="🌐  TRANSLATE NOW",
            width=220,
            height=47,
            corner_radius=11,
            font=("Segoe UI", 13, "bold"),
            fg_color=PURPLE,
            hover_color=PURPLE_HOVER,
            command=self.start_translation
        )

        self.translate_btn.pack(side="right")

    # =================================================
    # CHARACTER COUNTER
    # =================================================

    def update_counter(self, event=None):

        text = self.input_box.get("1.0", "end-1c")

        if len(text) > MAX_CHARS:
            self.input_box.delete(
                "1.0+" + str(MAX_CHARS) + "c",
                "end"
            )

            text = self.input_box.get("1.0", "end-1c")

        self.counter.configure(
            text=f"{len(text)} / {MAX_CHARS}"
        )

    # =================================================
    # TRANSLATION
    # =================================================

    def start_translation(self):

        if self.busy:
            return

        text = self.input_box.get(
            "1.0", "end-1c"
        ).strip()

        if not text:
            messagebox.showwarning(
                "Empty Input",
                "Please enter some text."
            )
            return

        if len(text) > MAX_CHARS:
            messagebox.showwarning(
                "Character Limit",
                "Maximum 5000 characters allowed."
            )
            return

        source_name = self.source_var.get()
        target_name = self.target_var.get()

        source = LANGUAGES[source_name]
        target = LANGUAGES[target_name]

        self.busy = True

        self.translate_btn.configure(
            state="disabled",
            text="TRANSLATING..."
        )

        self.status_label.configure(
            text="● Translating...",
            text_color="#FBBF24"
        )

        def worker():

            result = translate_text(
                text, source, target
            )

            try:
                self.root.after(
                    0,
                    lambda: self.translation_finished(
                        result,
                        text,
                        source_name,
                        target_name
                    )
                )
            except tk.TclError:
                pass

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def translation_finished(
        self, result, original, source_name, target_name
    ):

        self.busy = False

        if not self.root.winfo_exists():
            return

        # User may have navigated to another page.
        if self.current_page != "translate":
            return

        self.translate_btn.configure(
            state="normal",
            text="🌐  TRANSLATE NOW"
        )

        if not result["success"]:

            self.status_label.configure(
                text="● Translation failed",
                text_color=RED
            )

            messagebox.showerror(
                "Translation Error",
                result["error"]
            )

            return

        translated = result["text"]

        self.output_box.configure(state="normal")
        self.output_box.delete("1.0", "end")
        self.output_box.insert("1.0", translated)
        self.output_box.configure(state="disabled")

        self.result_info.configure(
            text=f'{len(translated)} characters | {result["service"]}'
        )

        self.status_label.configure(
            text="● Translation completed",
            text_color=GREEN
        )

        try:
            save_translation(
                source_name,
                target_name,
                original,
                translated,
                result["service"]
            )

            self.history = get_translations()

        except sqlite3.Error as error:
            messagebox.showerror(
                "Database Error",
                str(error)
            )

    # =================================================
    # SWAP LANGUAGES
    # =================================================

    def swap_languages(self):

        source = self.source_var.get()
        target = self.target_var.get()

        if source == "Auto Detect":
            messagebox.showinfo(
                "Language Swap",
                "Choose a specific source language first."
            )
            return

        old_input = self.input_box.get(
            "1.0", "end-1c"
        )

        old_output = self.output_box.get(
            "1.0", "end-1c"
        )

        self.source_var.set(target)
        self.target_var.set(source)

        if old_output.strip():

            self.input_box.delete("1.0", "end")
            self.input_box.insert("1.0", old_output)

            self.output_box.configure(state="normal")
            self.output_box.delete("1.0", "end")
            self.output_box.insert("1.0", old_input)
            self.output_box.configure(state="disabled")

        self.update_counter()

    # =================================================
    # INPUT ACTIONS
    # =================================================

    def paste_input(self):

        try:
            text = self.root.clipboard_get()

            self.input_box.delete("1.0", "end")
            self.input_box.insert("1.0", text)

            self.update_counter()

        except tk.TclError:
            messagebox.showinfo(
                "Paste",
                "Clipboard is empty."
            )

    def clear_input(self):

        if self.busy:
            return

        self.input_box.delete("1.0", "end")
        self.update_counter()

    def copy_output(self):

        text = self.output_box.get(
            "1.0", "end-1c"
        )

        if not text.strip():
            messagebox.showinfo(
                "Copy",
                "No translated text available."
            )
            return

        self.root.clipboard_clear()
        self.root.clipboard_append(text)

        self.status_label.configure(
            text="● Copied to clipboard",
            text_color=GREEN
        )

    # =================================================
    # VOICE ACTIONS
    # =================================================

    def speak_source(self):

        text = self.input_box.get(
            "1.0", "end-1c"
        )

        if not text.strip():
            return

        if not speak_text(text):
            messagebox.showinfo(
                "Voice",
                "Install pyttsx3 to enable voice support."
            )

    def speak_output(self):

        text = self.output_box.get(
            "1.0", "end-1c"
        )

        if not text.strip():
            return

        if not speak_text(text):
            messagebox.showinfo(
                "Voice",
                "Install pyttsx3 to enable voice support."
            )

    # =================================================
    # HISTORY PAGE
    # =================================================

    def build_history_page(self):

        self.history = get_translations()

        self.page_header(
            "Translation History",
            "View, reuse, export and manage your translations."
        )

        header = ctk.CTkFrame(
            self.content,
            fg_color="transparent"
        )

        header.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(
            header,
            text=f"{len(self.history)} saved translations",
            text_color=MUTED
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="⬇ Export CSV",
            width=120,
            fg_color="#087F8C",
            hover_color="#066875",
            command=export_translations
        ).pack(side="right", padx=7)

        ctk.CTkButton(
            header,
            text="Clear All",
            width=100,
            fg_color="#7F3040",
            hover_color="#9F3448",
            command=self.clear_history
        ).pack(side="right")

        self.history_list = ctk.CTkScrollableFrame(
            self.content,
            fg_color="#111B30",
            corner_radius=14
        )

        self.history_list.pack(
            fill="both",
            expand=True
        )

        self.refresh_history()

    def refresh_history(self):

        self.history = get_translations()

        for widget in self.history_list.winfo_children():
            widget.destroy()

        if not self.history:

            ctk.CTkLabel(
                self.history_list,
                text="No translations saved yet.",
                font=("Segoe UI", 16),
                text_color=MUTED
            ).pack(pady=60)

            return

        for item in self.history:

            card = ctk.CTkFrame(
                self.history_list,
                fg_color="#1B2942",
                corner_radius=12
            )

            card.pack(
                fill="x",
                padx=8,
                pady=7
            )

            heading = (
                f'{item["source"]}  →  {item["target"]}'
            )

            ctk.CTkLabel(
                card,
                text=heading,
                font=("Segoe UI", 13, "bold"),
                text_color="#A5B4FC"
            ).pack(
                anchor="w",
                padx=15,
                pady=(12, 5)
            )

            ctk.CTkLabel(
                card,
                text=item["original"][:200],
                text_color=TEXT,
                wraplength=750,
                justify="left"
            ).pack(
                anchor="w",
                padx=15,
                pady=3
            )

            ctk.CTkLabel(
                card,
                text="Translation: " + item["translated"][:250],
                text_color=MUTED,
                wraplength=750,
                justify="left"
            ).pack(
                anchor="w",
                padx=15,
                pady=3
            )

            actions = ctk.CTkFrame(
                card,
                fg_color="transparent"
            )

            actions.pack(
                fill="x",
                padx=12,
                pady=(7, 10)
            )

            ctk.CTkLabel(
                actions,
                text=item.get("created_at", ""),
                font=("Segoe UI", 10),
                text_color="#64748B"
            ).pack(side="left")

            ctk.CTkButton(
                actions,
                text="Reuse",
                width=75,
                height=29,
                fg_color=PURPLE,
                hover_color=PURPLE_HOVER,
                command=lambda i=item: self.reuse_history(i)
            ).pack(side="right", padx=5)

            ctk.CTkButton(
                actions,
                text="Delete",
                width=75,
                height=29,
                fg_color="#7F3040",
                hover_color="#9F3448",
                command=lambda i=item: self.remove_history(i["id"])
            ).pack(side="right", padx=5)

    def reuse_history(self, item):

        self.show_page("translate")

        self.source_var.set(item["source"])
        self.target_var.set(item["target"])

        self.input_box.delete("1.0", "end")
        self.input_box.insert("1.0", item["original"])

        self.output_box.configure(state="normal")
        self.output_box.delete("1.0", "end")
        self.output_box.insert("1.0", item["translated"])
        self.output_box.configure(state="disabled")

        self.result_info.configure(
            text=f'Saved result | {item["service"]}'
        )

        self.update_counter()

    def remove_history(self, record_id):

        confirm = messagebox.askyesno(
            "Delete Translation",
            "Are you sure you want to delete this translation?"
        )

        if confirm:

            delete_translation(record_id)
            self.refresh_history()

    def clear_history(self):

        if not self.history:
            messagebox.showinfo(
                "History",
                "History is already empty."
            )
            return

        confirm = messagebox.askyesno(
            "Clear History",
            "Delete all saved translations permanently?"
        )

        if confirm:

            delete_all_translations()
            self.history = []
            self.refresh_history()

            messagebox.showinfo(
                "Success",
                "Translation history cleared."
            )

    # =================================================
    # SETTINGS PAGE
    # =================================================

    def build_settings_page(self):

        self.page_header(
            "Application Settings",
            "Manage your POLYGLOT AI application."
        )

        card = ctk.CTkFrame(
            self.content,
            fg_color=CARD,
            corner_radius=15
        )

        card.pack(fill="x", pady=10)

        ctk.CTkLabel(
            card,
            text="Appearance",
            font=("Segoe UI", 18, "bold"),
            text_color="white"
        ).pack(anchor="w", padx=20, pady=(20, 5))

        ctk.CTkLabel(
            card,
            text="Choose your preferred application theme.",
            text_color=MUTED
        ).pack(anchor="w", padx=20)

        self.theme_menu = ctk.CTkOptionMenu(
            card,
            values=["Dark", "Light", "System"],
            command=self.change_theme,
            fg_color="#27334D",
            button_color=PURPLE,
            button_hover_color=PURPLE_HOVER
        )

        self.theme_menu.set(self.appearance.capitalize())

        self.theme_menu.pack(
            anchor="w",
            padx=20,
            pady=15
        )

        ctk.CTkFrame(
            card,
            height=1,
            fg_color="#293653"
        ).pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(
            card,
            text="Application Information",
            font=("Segoe UI", 18, "bold"),
            text_color="white"
        ).pack(anchor="w", padx=20, pady=(10, 5))

        info = (
            "Application: POLYGLOT AI\n"
            "Version: 2.0.0\n"
            "Framework: Python + CustomTkinter\n"
            "Database: SQLite\n"
            "Translation: Google Translate / MyMemory\n"
            "Voice: pyttsx3\n"
            "Storage: Local database\n"
            "Maximum Input: 5000 characters"
        )

        ctk.CTkLabel(
            card,
            text=info,
            justify="left",
            text_color=MUTED,
            font=("Segoe UI", 12)
        ).pack(anchor="w", padx=20, pady=(5, 20))

        # Database information

        db_card = ctk.CTkFrame(
            self.content,
            fg_color=CARD,
            corner_radius=15
        )

        db_card.pack(fill="x", pady=10)

        ctk.CTkLabel(
            db_card,
            text="Database Information",
            font=("Segoe UI", 17, "bold")
        ).pack(anchor="w", padx=20, pady=(15, 5))

        ctk.CTkLabel(
            db_card,
            text=f"Database file: {os.path.abspath(DB_FILE)}",
            text_color=MUTED,
            wraplength=750
        ).pack(anchor="w", padx=20, pady=(0, 15))

    def change_theme(self, value):

        self.appearance = value.lower()

        ctk.set_appearance_mode(value)

        if self.appearance == "dark":
            self.root.configure(fg_color=BG)
        elif self.appearance == "light":
            self.root.configure(fg_color="#F3F6FC")
        else:
            self.root.configure(fg_color=BG)

        self.show_page("settings")

    # =================================================
    # APPLICATION EXIT
    # =================================================

    def on_close(self):

        if self.busy:

            confirm = messagebox.askyesno(
                "Translation Running",
                "A translation is in progress. Exit anyway?"
            )

            if not confirm:
                return

        self.root.destroy()


# =====================================================
# APPLICATION ENTRY POINT
# =====================================================

def main():

    root = ctk.CTk()

    app = PolyglotAI(root)

    root.mainloop()


if __name__ == "__main__":
    main()
