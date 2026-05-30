import tkinter as tk
from tkinter import ttk
import threading


class VMListFrame(ttk.Frame):
    def __init__(self, parent, manager, on_action=None):
        super().__init__(parent)
        self.manager = manager
        self.on_action = on_action
        self.vms = []
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        columns = ("nombre", "estado", "memoria", "cpus", "vnc")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("nombre", text="Nombre")
        self.tree.heading("estado", text="Estado")
        self.tree.heading("memoria", text="RAM (MB)")
        self.tree.heading("cpus", text="CPUs")
        self.tree.heading("vnc", text="VNC")

        self.tree.column("nombre", width=160)
        self.tree.column("estado", width=110)
        self.tree.column("memoria", width=90, anchor="center")
        self.tree.column("cpus", width=70, anchor="center")
        self.tree.column("vnc", width=110, anchor="center")

        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.tag_configure("running", foreground="green")
        self.tree.tag_configure("stopped", foreground="red")
        self.tree.tag_configure("paused", foreground="orange")

    def refresh(self):
        def _load():
            try:
                vms = self.manager.get_vms()
                self.after(0, self._update_list, vms)
            except Exception as e:
                self.after(0, self._show_error, str(e))

        threading.Thread(target=_load, daemon=True).start()

    def _update_list(self, vms):
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.vms = vms
        for vm in vms:
            tag = "stopped"
            state_code = vm["state_code"]
            if state_code == 1:
                tag = "running"
            elif state_code == 3:
                tag = "paused"

            mem_display = vm["max_mem"] if vm["max_mem"] > 0 else "-"
            cpus_display = vm["cpus"] if vm["cpus"] > 0 else "-"
            vnc_display = f"127.0.0.1:{vm['vnc_port']}" if vm.get("vnc_port") else "-"

            self.tree.insert(
                "", tk.END,
                values=(vm["name"], vm["state"], mem_display, cpus_display, vnc_display),
                tags=(tag,)
            )

    def _show_error(self, msg):
        pass

    def get_selected_vm(self):
        selection = self.tree.selection()
        if not selection:
            return None
        item = self.tree.item(selection[0])
        name = item["values"][0]
        for vm in self.vms:
            if vm["name"] == name:
                return vm
        return None
