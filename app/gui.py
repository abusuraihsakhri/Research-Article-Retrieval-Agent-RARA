import asyncio
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .database import Database
from .service import AgentService


class RetrievalApp(tk.Tk):
    """Modern desktop dashboard for retrieval and visible strategy learning."""

    def __init__(self):
        super().__init__()
        self.title("Scholarly Retrieval Agent")
        self.geometry("1060x700")
        self.minsize(900, 600)
        self._style()
        self._build()
        self.refresh_dashboard()

    def _style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("App.TFrame", background="#f5f7fb")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("Title.TLabel", background="#f5f7fb", foreground="#172033", font=("Segoe UI", 23, "bold"))
        style.configure("Sub.TLabel", background="#f5f7fb", foreground="#657089", font=("Segoe UI", 10))
        style.configure("CardTitle.TLabel", background="#ffffff", foreground="#657089", font=("Segoe UI", 9, "bold"))
        style.configure("CardValue.TLabel", background="#ffffff", foreground="#172033", font=("Segoe UI", 20, "bold"))
        style.configure("Accent.TButton", background="#315efb", foreground="#ffffff", padding=(16, 9), font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#244bd0")])

    def _build(self):
        root = ttk.Frame(self, style="App.TFrame", padding=24)
        root.pack(fill="both", expand=True)
        ttk.Label(root, text="Scholarly Retrieval Agent", style="Title.TLabel").pack(anchor="w")
        ttk.Label(root, text="Research retrieval workspace · persistent access · adaptive strategy learning", style="Sub.TLabel").pack(anchor="w", pady=(2, 20))

        cards = ttk.Frame(root, style="App.TFrame")
        cards.pack(fill="x", pady=(0, 18))
        self.card_values = {}
        for key, label in (("total", "RETRIEVALS"), ("success", "SUCCESSFUL"), ("failed", "FAILED"), ("manual_pending", "NEEDS REVIEW"), ("strategies", "LEARNED STRATEGIES")):
            card = ttk.Frame(cards, style="Card.TFrame", padding=14)
            card.pack(side="left", fill="x", expand=True, padx=(0, 10))
            ttk.Label(card, text=label, style="CardTitle.TLabel").pack(anchor="w")
            value = ttk.Label(card, text="0", style="CardValue.TLabel")
            value.pack(anchor="w", pady=(5, 0))
            self.card_values[key] = value

        body = ttk.PanedWindow(root, orient="horizontal")
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body, style="Card.TFrame", padding=18)
        right = ttk.Frame(body, style="Card.TFrame", padding=18)
        body.add(left, weight=1)
        body.add(right, weight=2)

        ttk.Label(left, text="START A RETRIEVAL", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(left, text="DOI", style="CardTitle.TLabel").pack(anchor="w", pady=(18, 4))
        self.doi = ttk.Entry(left, font=("Segoe UI", 11))
        self.doi.pack(fill="x")
        ttk.Label(left, text="or select a TXT / CSV file", style="Sub.TLabel").pack(anchor="w", pady=(14, 5))
        row = ttk.Frame(left, style="Card.TFrame")
        row.pack(fill="x")
        self.file_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.file_var).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Browse", command=self.choose_file).pack(side="left", padx=(7, 0))
        self.dry_run = tk.BooleanVar(value=False)
        ttk.Checkbutton(left, text="Planning only (no download)", variable=self.dry_run).pack(anchor="w", pady=16)
        self.start_button = ttk.Button(left, text="Start retrieval", style="Accent.TButton", command=self.start)
        self.start_button.pack(fill="x")
        self.progress = ttk.Progressbar(left, mode="indeterminate")
        self.progress.pack(fill="x", pady=(14, 0))
        ttk.Label(left, text="Outputs are saved under Output\\date\\DOI", style="Sub.TLabel").pack(anchor="w", pady=(12, 0))

        ttk.Label(right, text="LEARNING SYSTEM", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(right, text="The agent records successes and failures per domain and method, then ranks future strategies using those results.", style="Sub.TLabel", wraplength=600).pack(anchor="w", pady=(5, 12))
        columns = ("domain", "method", "success", "failure", "rate")
        self.strategy_tree = ttk.Treeview(right, columns=columns, show="headings", height=9)
        for col, title, width in (("domain", "Domain", 180), ("method", "Method", 190), ("success", "Success", 70), ("failure", "Failure", 70), ("rate", "Observed rate", 100)):
            self.strategy_tree.heading(col, text=title)
            self.strategy_tree.column(col, width=width, anchor="w")
        self.strategy_tree.pack(fill="both", expand=True)
        ttk.Button(right, text="Refresh learning data", command=self.refresh_dashboard).pack(anchor="e", pady=(10, 0))

        ttk.Label(root, text="ACTIVITY", style="CardTitle.TLabel").pack(anchor="w", pady=(18, 6))
        self.output = tk.Text(root, height=7, state="disabled", wrap="word", bg="#ffffff", fg="#263248", relief="flat", padx=10, pady=8)
        self.output.pack(fill="x")

    def choose_file(self):
        path = filedialog.askopenfilename(filetypes=[("DOI files", "*.txt *.csv"), ("All files", "*.*")])
        if path:
            self.file_var.set(path)

    def write(self, text):
        self.output.configure(state="normal")
        self.output.insert("end", text + "\n")
        self.output.see("end")
        self.output.configure(state="disabled")

    def refresh_dashboard(self):
        db = Database()
        stats = db.stats()
        rows = db.strategy_rows()
        for key in ("total", "success", "failed", "manual_pending"):
            self.card_values[key].configure(text=str(stats[key]))
        self.card_values["strategies"].configure(text=str(len(rows)))
        for item in self.strategy_tree.get_children():
            self.strategy_tree.delete(item)
        for domain, method, success, failure, _, _ in rows:
            total = success + failure
            rate = f"{success / total:.0%}" if total else "new"
            self.strategy_tree.insert("", "end", values=(domain or "unknown", method, success, failure, rate))

    def start(self):
        doi, path = self.doi.get().strip(), self.file_var.get().strip()
        if bool(doi) == bool(path):
            messagebox.showinfo("Choose input", "Enter a DOI or choose a TXT/CSV file (only one).")
            return
        self.start_button.configure(state="disabled")
        self.progress.start(10)
        threading.Thread(target=self._worker, args=(doi, path, self.dry_run.get()), daemon=True).start()

    def _worker(self, doi, path, dry_run):
        async def run():
            service = AgentService()
            try:
                return await (service.retrieve_doi(doi, dry_run) if doi else service.retrieve_file(Path(path), dry_run))
            finally:
                await service.close()
        try:
            result = asyncio.run(run())
            results = result if isinstance(result, list) else [result]
            lines = []
            for item in results:
                lines.append(f"{item.doi}: {item.status} · strategy: {item.method or 'none'}")
                if item.error:
                    lines.append(f"  Reason: {item.error}")
            self.after(0, self.write, "\n".join(lines) or "No results")
            self.after(0, self.refresh_dashboard)
        except Exception as exc:
            self.after(0, self.write, f"ERROR: {exc}")
        finally:
            self.after(0, self.progress.stop)
            self.after(0, self.start_button.configure, {"state": "normal"})


if __name__ == "__main__":
    RetrievalApp().mainloop()
