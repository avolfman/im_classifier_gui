import threading
import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from PIL import Image, ImageTk
import pandas as pd

from ..utils.config import AppConfig, load_config_from_yaml, save_config_to_yaml
from ..utils.logging_setup import configure_logging, GuiLogHandler
from ..utils.worker import run_in_thread
from ..processing.algorithm import process_image_to_dataframe
from ..widgets.log_text import LogText


class AppGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Image Processor")
        self.geometry("1000x700")

        # State
        self.current_config: AppConfig = AppConfig()
        self.loaded_image_path: Path | None = None
        self._image_tk: ImageTk.PhotoImage | None = None
        self._log_queue: queue.Queue[str] = queue.Queue()

        # Logging
        self.logger = configure_logging()
        self.gui_log_handler = GuiLogHandler(self._log_queue)
        self.logger.addHandler(self.gui_log_handler)

        # Build UI
        self._build_menu()
        self._build_tabs()
        self._build_statusbar()

        # Periodic GUI log pump
        self.after(100, self._drain_log_queue)

    # ---------- UI Construction ----------
    def _build_menu(self) -> None:
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=False)
        file_menu.add_command(label="Load Config...", command=self._on_load_config)
        file_menu.add_command(label="Save Config As...", command=self._on_save_config)
        file_menu.add_separator()
        file_menu.add_command(label="Export Results to CSV...", command=self._on_export_csv)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        self.config(menu=menubar)

    def _build_tabs(self) -> None:
        self.notebook = ttk.Notebook(self)

        # Main tab
        self.tab_main = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_main, text="Main")
        self._build_tab_main(self.tab_main)

        # Info tab
        self.tab_info = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_info, text="Info")
        self._build_tab_info(self.tab_info)

        self.notebook.pack(fill=tk.BOTH, expand=True)

    def _build_tab_main(self, parent: ttk.Frame) -> None:
        # Controls frame
        controls = ttk.Frame(parent)
        controls.pack(side=tk.TOP, fill=tk.X, padx=8, pady=8)

        self.image_path_var = tk.StringVar()
        ttk.Label(controls, text="Image:").pack(side=tk.LEFT)
        self.image_entry = ttk.Entry(controls, textvariable=self.image_path_var, width=60)
        self.image_entry.pack(side=tk.LEFT, padx=4)
        ttk.Button(controls, text="Browse...", command=self._on_browse_image).pack(side=tk.LEFT)
        ttk.Button(controls, text="Load", command=self._on_load_image).pack(side=tk.LEFT, padx=4)
        ttk.Button(controls, text="Process", command=self._on_process).pack(side=tk.LEFT)

        # Progress bar
        self.progress = ttk.Progressbar(controls, mode='indeterminate', length=180)
        self.progress.pack(side=tk.RIGHT)

        # Split: left image, right table
        split = ttk.PanedWindow(parent, orient=tk.HORIZONTAL)
        split.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        # Image panel
        image_panel = ttk.Frame(split)
        self.image_label = ttk.Label(image_panel, text="No image loaded", anchor=tk.CENTER)
        self.image_label.pack(fill=tk.BOTH, expand=True)
        split.add(image_panel, weight=1)

        # Table panel
        table_panel = ttk.Frame(split)
        self.tree = ttk.Treeview(table_panel, show='headings')
        yscroll = ttk.Scrollbar(table_panel, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=yscroll.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        yscroll.pack(side=tk.RIGHT, fill=tk.Y)
        split.add(table_panel, weight=1)

        # Logs panel
        log_frame = ttk.LabelFrame(parent, text="Logs")
        log_frame.pack(fill=tk.BOTH, expand=False, padx=8, pady=8)
        self.log_text = LogText(log_frame, height=8)
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def _build_tab_info(self, parent: ttk.Frame) -> None:
        info = ttk.Frame(parent, padding=10)
        info.pack(fill=tk.BOTH, expand=True)
        ttk.Label(info, text="Application Info").pack(anchor=tk.W)
        ttk.Label(info, text="- Use File menu to load/save YAML configs").pack(anchor=tk.W)
        ttk.Label(info, text="- Main tab: load image, process, view results").pack(anchor=tk.W)

    def _build_statusbar(self) -> None:
        self.status_var = tk.StringVar(value="Ready")
        bar = ttk.Label(self, textvariable=self.status_var, anchor=tk.W)
        bar.pack(side=tk.BOTTOM, fill=tk.X)

    # ---------- Actions ----------
    def _on_browse_image(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp;*.tif;*.tiff"), ("All files", "*.*")])
        if path:
            self.image_path_var.set(path)
            # Auto-load on selection for a smoother UX
            self._on_load_image()

    def _on_load_image(self) -> None:
        try:
            img_path = Path(self.image_path_var.get()).expanduser()
            if not img_path.exists():
                raise FileNotFoundError(f"Image not found: {img_path}")
            img = Image.open(img_path)
            img.thumbnail((800, 800))
            self._image_tk = ImageTk.PhotoImage(img)
            self.image_label.configure(image=self._image_tk, text="")
            self.loaded_image_path = img_path
            self.status_var.set(f"Loaded {img_path.name}")
            self.logger.info("Loaded image: %s", img_path)
        except Exception as exc:
            self.logger.exception("Failed to load image")
            messagebox.showerror("Error", str(exc))

    def _on_process(self) -> None:
        if not self.loaded_image_path:
            # Attempt to load from the entry automatically
            if self.image_path_var.get():
                try:
                    self._on_load_image()
                except Exception:
                    pass
            if not self.loaded_image_path:
                messagebox.showwarning("No image", "Please load or choose an image first.")
                return
        self.progress.start(10)
        self.status_var.set("Processing...")

        def work() -> pd.DataFrame:
            return process_image_to_dataframe(self.loaded_image_path, self.current_config.parameters)

        def on_done(df: pd.DataFrame | None, err: Exception | None) -> None:
            self.progress.stop()
            if err:
                self.status_var.set("Error during processing")
                self.logger.exception("Processing failed")
                messagebox.showerror("Processing Error", str(err))
                return
            self.status_var.set("Processing complete")
            self.logger.info("Processing complete: %d rows", len(df) if df is not None else 0)
            if df is not None:
                self._render_dataframe(df)
                self._last_df = df

        run_in_thread(target=work, callback=self.after, on_result=on_done)

    def _render_dataframe(self, df: pd.DataFrame) -> None:
        # Clear
        for col in self.tree['columns']:
            self.tree.heading(col, text="")
        self.tree.delete(*self.tree.get_children())

        # Setup columns
        cols = list(df.columns.astype(str))
        self.tree.configure(columns=cols)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=120, stretch=True, anchor=tk.W)

        # Insert rows
        for _, row in df.iterrows():
            values = [row[c] for c in cols]
            self.tree.insert('', tk.END, values=values)

    def _on_export_csv(self) -> None:
        if not hasattr(self, '_last_df') or self._last_df is None:
            messagebox.showinfo("No data", "No results to export.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            self._last_df.to_csv(path, index=False)
            self.logger.info("Exported CSV: %s", path)
            self.status_var.set(f"Exported: {Path(path).name}")
        except Exception as exc:
            self.logger.exception("Failed to export CSV")
            messagebox.showerror("Export Error", str(exc))

    # ---------- Config ----------
    def _on_load_config(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("YAML", "*.yml;*.yaml")])
        if not path:
            return
        try:
            cfg = load_config_from_yaml(Path(path))
            self.current_config = cfg
            self._apply_config_to_gui(cfg)
            self.logger.info("Loaded config: %s", path)
        except Exception as exc:
            self.logger.exception("Failed to load config")
            messagebox.showerror("Config Error", str(exc))

    def _on_save_config(self) -> None:
        path = filedialog.asksaveasfilename(defaultextension=".yaml", filetypes=[("YAML", "*.yaml;*.yml")])
        if not path:
            return
        try:
            cfg = self._collect_config_from_gui()
            save_config_to_yaml(cfg, Path(path))
            self.logger.info("Saved config: %s", path)
        except Exception as exc:
            self.logger.exception("Failed to save config")
            messagebox.showerror("Config Error", str(exc))

    def _apply_config_to_gui(self, cfg: AppConfig) -> None:
        if cfg.image_path:
            self.image_path_var.set(str(cfg.image_path))
        # Hook: apply algorithm selection and parameters when added to GUI

    def _collect_config_from_gui(self) -> AppConfig:
        cfg = AppConfig()
        if self.image_path_var.get():
            cfg.image_path = Path(self.image_path_var.get())
        cfg.parameters = self.current_config.parameters
        return cfg

    # ---------- Logging ----------
    def _drain_log_queue(self) -> None:
        try:
            while True:
                record = self._log_queue.get_nowait()
                self.log_text.append(record)
        except queue.Empty:
            pass
        finally:
            self.after(150, self._drain_log_queue)


