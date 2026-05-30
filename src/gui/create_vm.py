import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading


class CreateVMDialog(tk.Toplevel):
    def __init__(self, parent, manager, on_created=None):
        super().__init__(parent)
        self.manager = manager
        self.on_created = on_created
        self.title("Crear Máquina Virtual")
        self.geometry("500x450")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _build_ui(self):
        main = ttk.Frame(self, padding="20")
        main.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main, text="Nombre de la VM:", font=("", 10)).grid(row=0, column=0, sticky="w", pady=(0, 5))
        self.name_entry = ttk.Entry(main, width=40)
        self.name_entry.grid(row=0, column=1, sticky="ew", pady=(0, 10))

        ttk.Label(main, text="Memoria RAM (MB):", font=("", 10)).grid(row=1, column=0, sticky="w", pady=(0, 5))
        self.ram_var = tk.StringVar(value="2048")
        ram_spin = ttk.Spinbox(main, from_=512, to=16384, increment=512, textvariable=self.ram_var, width=10)
        ram_spin.grid(row=1, column=1, sticky="w", pady=(0, 10))

        ttk.Label(main, text="CPUs:", font=("", 10)).grid(row=2, column=0, sticky="w", pady=(0, 5))
        self.cpus_var = tk.StringVar(value="2")
        cpus_spin = ttk.Spinbox(main, from_=1, to=8, increment=1, textvariable=self.cpus_var, width=10)
        cpus_spin.grid(row=2, column=1, sticky="w", pady=(0, 10))

        ttk.Label(main, text="Disco (GB):", font=("", 10)).grid(row=3, column=0, sticky="w", pady=(0, 5))
        self.disk_var = tk.StringVar(value="10")
        disk_spin = ttk.Spinbox(main, from_=5, to=100, increment=5, textvariable=self.disk_var, width=10)
        disk_spin.grid(row=3, column=1, sticky="w", pady=(0, 10))

        ttk.Label(main, text="ISO / Imagen:", font=("", 10)).grid(row=4, column=0, sticky="w", pady=(0, 5))
        iso_frame = ttk.Frame(main)
        iso_frame.grid(row=4, column=1, sticky="ew", pady=(0, 10))
        self.iso_path = tk.StringVar()
        self.iso_entry = ttk.Entry(iso_frame, textvariable=self.iso_path, width=30)
        self.iso_entry.pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(iso_frame, text="Examinar...", command=self._browse_iso).pack(side=tk.LEFT)

        ttk.Separator(main, orient="horizontal").grid(row=5, column=0, columnspan=2, sticky="ew", pady=15)

        btn_frame = ttk.Frame(main)
        btn_frame.grid(row=6, column=0, columnspan=2)
        ttk.Button(btn_frame, text="Crear VM", command=self._create).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancelar", command=self.destroy).pack(side=tk.LEFT, padx=5)

        self.status_label = ttk.Label(main, text="", foreground="gray")
        self.status_label.grid(row=7, column=0, columnspan=2, pady=(10, 0))

        main.columnconfigure(1, weight=1)

    def _browse_iso(self):
        path = filedialog.askopenfilename(
            title="Seleccionar ISO o imagen",
            filetypes=[("Imágenes QCOW2", "*.qcow2"), ("Archivos ISO", "*.iso"), ("Todos los archivos", "*.*")]
        )
        if path:
            self.iso_path.set(path)

    def _create(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showerror("Error", "El nombre de la VM es obligatorio")
            return

        try:
            ram = int(self.ram_var.get())
            cpus = int(self.cpus_var.get())
            disk = int(self.disk_var.get())
        except ValueError:
            messagebox.showerror("Error", "RAM, CPUs y Disco deben ser números válidos")
            return

        iso = self.iso_path.get().strip() or None

        self.status_label.config(text="Creando VM...")

        def _task():
            try:
                self.manager.create_vm(name, ram, cpus, disk, iso)
                self.after(0, self._on_success, name)
            except Exception as e:
                self.after(0, self._on_error, str(e))

        threading.Thread(target=_task, daemon=True).start()

    def _on_success(self, name):
        messagebox.showinfo("Éxito", f"VM '{name}' creada correctamente")
        if self.on_created:
            self.on_created(name)
        self.destroy()

    def _on_error(self, msg):
        self.status_label.config(text="")
        messagebox.showerror("Error", f"Error creando VM:\n{msg}")
