import tkinter as tk
from tkinter import ttk, messagebox
from src.gui.vm_list import VMListFrame
from src.gui.create_vm import CreateVMDialog
from src.libvirt_manager import LibvirtManager
import os
import threading
import subprocess
from src.gui.vnc_web import launch_web_vnc


class VirtualizationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Cliente de Virtualización - SO2")
        self.root.geometry("900x500")
        self.root.minsize(800, 400)

        self.manager = LibvirtManager()
        self._build_ui()
        self._connect()

    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        header = ttk.Frame(self.root, padding="10")
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="Gestor de Máquinas Virtuales",
                  font=("", 16, "bold")).pack(side=tk.LEFT)
        self.conn_label = ttk.Label(header, text="Desconectado", foreground="red")
        self.conn_label.pack(side=tk.RIGHT)

        self.vm_list = VMListFrame(self.root, self.manager)
        self.vm_list.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        btn_frame = ttk.Frame(self.root, padding="5")
        btn_frame.grid(row=2, column=0, sticky="ew")

        buttons = [
            ("🔄 Refrescar", self._refresh),
            ("➕ Crear VM", self._create_vm),
            ("▶ Iniciar", self._start_vm),
            ("⏹ Detener", self._stop_vm),
            ("🔁 Reiniciar", self._reboot_vm),
            ("⏏ Forzar Apagado", self._force_stop),
            ("🗑 Eliminar", self._delete_vm),
            ("🌐 Navegador", self._connect_web),
            ("🖥 VNC", self._connect_vnc),
        ]

        for i, (text, cmd) in enumerate(buttons):
            btn = ttk.Button(btn_frame, text=text, command=cmd)
            btn.pack(side=tk.LEFT, padx=2)

        self.status_bar = ttk.Label(self.root, text="Listo", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.grid(row=3, column=0, sticky="ew")

    def _connect(self):
        if self.manager.connect():
            self.conn_label.config(text="Conectado", foreground="green")
            self._refresh()
        else:
            self.conn_label.config(text="Error de conexión", foreground="red")
            messagebox.showerror(
                "Error de conexión",
                "No se pudo conectar a libvirt.\n"
                "Asegúrate de que el servicio esté corriendo:\n"
                "  sudo systemctl start libvirtd"
            )

    def _refresh(self):
        self.vm_list.refresh()
        self.status_bar.config(text="Lista actualizada")

    def _create_vm(self):
        CreateVMDialog(self.root, self.manager, on_created=lambda n: self._refresh())

    def _get_selected_or_warn(self):
        vm = self.vm_list.get_selected_vm()
        if not vm:
            messagebox.showwarning("Seleccionar VM", "Seleccione una máquina virtual primero")
            return None
        return vm

    def _start_vm(self):
        vm = self._get_selected_or_warn()
        if not vm:
            return

        def _task():
            try:
                self.manager.start_vm(vm["name"])
                self.root.after(0, self._on_action, f"VM '{vm['name']}' iniciada")
            except Exception as e:
                self.root.after(0, self._on_error, str(e))

        threading.Thread(target=_task, daemon=True).start()

    def _stop_vm(self):
        vm = self._get_selected_or_warn()
        if not vm:
            return

        def _task():
            try:
                self.manager.shutdown_vm(vm["name"])
                self.root.after(0, self._on_action, f"VM '{vm['name']}' deteniéndose")
            except Exception as e:
                self.root.after(0, self._on_error, str(e))

        threading.Thread(target=_task, daemon=True).start()

    def _reboot_vm(self):
        vm = self._get_selected_or_warn()
        if not vm:
            return

        def _task():
            try:
                self.manager.reboot_vm(vm["name"])
                self.root.after(0, self._on_action, f"VM '{vm['name']}' reiniciando")
            except Exception as e:
                self.root.after(0, self._on_error, str(e))

        threading.Thread(target=_task, daemon=True).start()

    def _force_stop(self):
        vm = self._get_selected_or_warn()
        if not vm:
            return

        if not messagebox.askyesno("Confirmar", f"¿Forzar apagado de '{vm['name']}'?"):
            return

        def _task():
            try:
                self.manager.force_stop_vm(vm["name"])
                self.root.after(0, self._on_action, f"VM '{vm['name']}' apagada forzosamente")
            except Exception as e:
                self.root.after(0, self._on_error, str(e))

        threading.Thread(target=_task, daemon=True).start()

    def _delete_vm(self):
        vm = self._get_selected_or_warn()
        if not vm:
            return

        if not messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Eliminar VM '{vm['name']}'?\n"
            "Se eliminará la definición y el disco asociado.\n"
            "Esta acción no se puede deshacer."
        ):
            return

        def _task():
            try:
                self.manager.delete_vm(vm["name"])
                self.root.after(0, self._on_action, f"VM '{vm['name']}' eliminada")
            except Exception as e:
                self.root.after(0, self._on_error, str(e))

        threading.Thread(target=_task, daemon=True).start()

    def _on_action(self, msg):
        self.status_bar.config(text=msg)
        self._refresh()

    def _connect_web(self):
        vm = self._get_selected_or_warn()
        if not vm:
            return
        port = vm.get("vnc_port")
        if not port:
            messagebox.showwarning("VNC no disponible", f"La VM '{vm['name']}' no tiene puerto VNC.\nIníciala primero.")
            return
        try:
            url = launch_web_vnc(int(port))
            self.status_bar.config(text=f"VNC web abierto en {url}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir VNC web:\n{e}")

    def _connect_vnc(self):
        vm = self._get_selected_or_warn()
        if not vm:
            return
        port = vm.get("vnc_port")
        if not port:
            messagebox.showwarning("VNC no disponible", f"La VM '{vm['name']}' no tiene puerto VNC.\nIníciala primero.")
            return
        host = f"127.0.0.1::{port}"
        self.status_bar.config(text=f"Abriendo VNC {host}...")
        try:
            # Buscar visor VNC disponible en Linux
            vncviewer = "vncviewer"
            for candidate in ["/usr/bin/vncviewer", "/usr/bin/remote-viewer"]:
                if os.path.exists(candidate):
                    vncviewer = candidate
                    break
            subprocess.Popen(
                [vncviewer, host],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir VNC:\n{e}\nInstala con: sudo apt install tigervnc-viewer")

    def _on_error(self, msg):
        self.status_bar.config(text="Error")
        messagebox.showerror("Error", msg)
