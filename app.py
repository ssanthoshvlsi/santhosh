"""PDF Reference Assistant - desktop window (Tkinter)."""
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

import indexer
import qa
from config import APP_NAME, load_config, save_config


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("960x720")
        self.minsize(700, 500)
        self.cfg = load_config()
        self.events = queue.Queue()
        self.indexing = False
        self.asking = False
        self._build_ui()
        self.after(150, self._poll)
        self._show_stats()
        if not self.cfg.get("offline", True) and not self.cfg["api_key"]:
            self.after(400, self.open_settings)

    # ---------- layout ----------
    def _build_ui(self):
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="PDF folder:").pack(side="left")
        self.folder_var = tk.StringVar(value=self.cfg["pdf_folder"])
        ttk.Entry(top, textvariable=self.folder_var).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(top, text="Browse...", command=self.browse).pack(side="left")
        self.index_btn = ttk.Button(top, text="Index PDFs", command=self.start_indexing)
        self.index_btn.pack(side="left", padx=(6, 0))
        ttk.Button(top, text="Settings", command=self.open_settings).pack(side="left", padx=(6, 0))

        self.status_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status_var, padding=(10, 0)).pack(fill="x")
        self.progress = ttk.Progressbar(self, mode="indeterminate")
        self.progress.pack(fill="x", padx=10, pady=(2, 6))

        self.chat = ScrolledText(self, wrap="word", state="disabled", font=("Segoe UI", 11), padx=8, pady=8)
        self.chat.pack(fill="both", expand=True, padx=10)
        self.chat.tag_configure("you", font=("Segoe UI", 11, "bold"), foreground="#1a4fa0")
        self.chat.tag_configure("bot", font=("Segoe UI", 11, "bold"), foreground="#1b7a3a")
        self.chat.tag_configure("src", foreground="#6a3d9a", font=("Segoe UI", 10, "italic"))
        self.chat.tag_configure("info", foreground="#777777")

        bottom = ttk.Frame(self, padding=10)
        bottom.pack(fill="x")
        self.q_var = tk.StringVar()
        entry = ttk.Entry(bottom, textvariable=self.q_var, font=("Segoe UI", 11))
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda e: self.ask())
        entry.focus_set()
        self.ask_btn = ttk.Button(bottom, text="Ask", command=self.ask)
        self.ask_btn.pack(side="left", padx=(8, 0))

        self._write("Welcome! 1) Choose your PDF folder  2) Click 'Index PDFs'  3) Ask questions.\nOffline mode is ON: answers are the best matching text from your PDFs, with file and page.\n"
                    "Scanned pages are read with OCR the first time (this can take a while).\n\n", "info")

    def _write(self, text, tag=None):
        self.chat.configure(state="normal")
        self.chat.insert("end", text, tag)
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def _show_stats(self):
        try:
            files, chunks = indexer.stats()
            self.status_var.set(f"Index: {files} PDF(s), {chunks} passages ready." if files
                                else "No PDFs indexed yet.")
        except Exception as e:
            self.status_var.set(f"Index error: {e}")

    # ---------- actions ----------
    def browse(self):
        d = filedialog.askdirectory(title="Choose the folder that contains your PDFs")
        if d:
            self.folder_var.set(d)
            self.cfg["pdf_folder"] = d
            save_config(self.cfg)

    def start_indexing(self):
        folder = self.folder_var.get().strip()
        if not folder:
            messagebox.showinfo(APP_NAME, "Please choose a PDF folder first.")
            return
        if self.indexing:
            return
        self.cfg["pdf_folder"] = folder
        save_config(self.cfg)
        self.indexing = True
        self.index_btn.configure(state="disabled")
        self.progress.start(12)

        def work():
            try:
                files, chunks = indexer.index_folder(folder, lambda m: self.events.put(("status", m)))
                self.events.put(("index_done", f"Finished. {files} PDF(s), {chunks} passages indexed."))
            except Exception as e:
                self.events.put(("index_done", f"Indexing failed: {e}"))

        threading.Thread(target=work, daemon=True).start()

    def ask(self):
        question = self.q_var.get().strip()
        if not question or self.asking:
            return
        offline = self.cfg.get("offline", True)
        if not offline and not self.cfg["api_key"]:
            self.open_settings()
            return
        self.asking = True
        self.ask_btn.configure(state="disabled")
        self.q_var.set("")
        self._write(f"You: {question}\n", "you")
        self.status_var.set("Searching your PDFs...")
        self.progress.start(12)

        def work():
            try:
                passages = indexer.search(question, int(self.cfg.get("top_k", 8)))
                if offline:
                    answer = qa.offline_answer(question, passages)
                else:
                    answer = qa.ask(question, passages, self.cfg["api_key"], self.cfg["model"])
                self.events.put(("answer", answer))
            except Exception as e:
                self.events.put(("error", f"Could not get an answer: {e}"))

        threading.Thread(target=work, daemon=True).start()

    def open_settings(self):
        win = tk.Toplevel(self)
        win.title("Settings")
        win.transient(self)
        win.grab_set()
        frm = ttk.Frame(win, padding=14)
        frm.pack(fill="both", expand=True)
        offline_var = tk.BooleanVar(value=self.cfg.get("offline", True))
        ttk.Checkbutton(frm, text="Offline mode (no internet, no API key, shows matching PDF text)",
                        variable=offline_var).grid(row=7, column=0, sticky="w", pady=(0, 10))
        ttk.Label(frm, text="Only needed if offline mode is OFF.\nClaude API key (from console.anthropic.com):").grid(row=0, column=0, sticky="w")
        key_var = tk.StringVar(value=self.cfg["api_key"])
        ttk.Entry(frm, textvariable=key_var, show="*", width=55).grid(row=1, column=0, pady=(2, 10))
        ttk.Label(frm, text="Model name:").grid(row=2, column=0, sticky="w")
        model_var = tk.StringVar(value=self.cfg["model"])
        ttk.Entry(frm, textvariable=model_var, width=55).grid(row=3, column=0, pady=(2, 10))
        ttk.Label(frm, text="Passages sent to the AI per question:").grid(row=4, column=0, sticky="w")
        k_var = tk.StringVar(value=str(self.cfg["top_k"]))
        ttk.Spinbox(frm, from_=3, to=20, textvariable=k_var, width=6).grid(row=5, column=0, sticky="w", pady=(2, 10))

        def save():
            self.cfg["offline"] = offline_var.get()
            self.cfg["api_key"] = key_var.get().strip()
            self.cfg["model"] = model_var.get().strip() or "claude-sonnet-5-5"
            try:
                self.cfg["top_k"] = max(3, min(20, int(k_var.get())))
            except ValueError:
                self.cfg["top_k"] = 8
            save_config(self.cfg)
            win.destroy()

        ttk.Button(frm, text="Save", command=save).grid(row=8, column=0, sticky="e")

    # ---------- background results ----------
    def _poll(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "status":
                    self.status_var.set(payload)
                elif kind == "index_done":
                    self.indexing = False
                    self.index_btn.configure(state="normal")
                    self._stop_progress_if_idle()
                    self._write(payload + "\n\n", "info")
                    self._show_stats()
                elif kind in ("answer", "error"):
                    self.asking = False
                    self.ask_btn.configure(state="normal")
                    self._stop_progress_if_idle()
                    self._show_stats()
                    if kind == "error":
                        self._write(payload + "\n\n", "info")
                    else:
                        body, _, src = payload.rpartition("\n\nSources")
                        self._write("Assistant:\n", "bot")
                        self._write(body + "\n\n", None)
                        self._write("Sources" + src + "\n\n", "src")
        except queue.Empty:
            pass
        self.after(150, self._poll)

    def _stop_progress_if_idle(self):
        if not self.indexing and not self.asking:
            self.progress.stop()


if __name__ == "__main__":
    App().mainloop()
