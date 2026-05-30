import libvirt
import os
import re
import sys
import uuid
import shutil
import subprocess
from pathlib import Path


VM_STATES = {
    0: "Sin estado",
    1: "Ejecutando",
    2: "Bloqueada",
    3: "Pausada",
    4: "Apagando",
    5: "Apagada",
    6: "En fallo",
    7: "Suspendida",
}


def _get_platform_config():
    """Retorna configuración específica de la plataforma."""
    if sys.platform == "linux":
        return {
            "arch": "x86_64",
            "machine": "pc-q35-8.2",
            "accel": "kvm",
            "loader": "/usr/share/OVMF/OVMF_CODE_4M.fd",
            "nvram_template": "/usr/share/OVMF/OVMF_VARS_4M.fd",
            "uri": "qemu:///system",
            "video_model": "qxl",
        }
    else:
        # macOS (fallback)
        return {
            "arch": "aarch64",
            "machine": "virt",
            "accel": "hvf",
            "loader": "/opt/homebrew/share/qemu/edk2-aarch64-code.fd",
            "nvram_template": "/opt/homebrew/share/qemu/edk2-aarch64-vars.fd",
            "uri": "qemu:///session",
            "video_model": "ramfb",
        }


class LibvirtManager:
    def __init__(self, uri=None):
        self.platform = _get_platform_config()
        if uri is None:
            uri = self.platform["uri"]
        self.uri = uri
        self.conn = None
        self.storage_path = os.path.expanduser("~/so2-vms")

    def connect(self):
        try:
            self.conn = libvirt.open(self.uri)
            return True
        except libvirt.libvirtError as e:
            print(f"Error conectando a libvirt: {e}")
            return False

    def disconnect(self):
        if self.conn:
            self.conn.close()
            self.conn = None

    def is_connected(self):
        return self.conn is not None

    def get_vms(self):
        if not self.conn:
            return []

        vms = []
        for domain_id in self.conn.listDomainsID():
            domain = self.conn.lookupByID(domain_id)
            state, max_mem, mem, cpus, cpu_time = domain.info()
            vms.append({
                "id": domain_id,
                "name": domain.name(),
                "uuid": domain.UUIDString(),
                "state": VM_STATES.get(state, f"Desconocido ({state})"),
                "state_code": state,
                "max_mem": max_mem // 1024,
                "cpus": cpus,
                "active": True,
                "vnc_port": self._parse_vnc_port(domain),
            })

        for domain_name in self.conn.listDefinedDomains():
            domain = self.conn.lookupByName(domain_name)
            state, max_mem, mem, cpus, cpu_time = domain.info()
            vms.append({
                "id": None,
                "name": domain.name(),
                "uuid": domain.UUIDString(),
                "state": VM_STATES.get(state, f"Desconocido ({state})"),
                "state_code": state,
                "max_mem": max_mem // 1024,
                "cpus": cpus,
                "active": False,
                "vnc_port": None,
            })

        return vms

    def get_vm(self, name):
        if not self.conn:
            return None
        try:
            return self.conn.lookupByName(name)
        except libvirt.libvirtError:
            return None

    def _generate_domain_xml(self, name, ram_mb, cpus, disk_size_gb, iso_path=None, nvram_path=None):
        uuid_str = str(uuid.uuid4())
        ram_kb = ram_mb * 1024
        disk_path = os.path.join(self.storage_path, f"{name}.qcow2")
        platform = self.platform

        disk_xml = ""
        if iso_path:
            driver_type = "qcow2" if iso_path.endswith(".qcow2") else "raw"
            disk_xml = f"""
    <disk type='file' device='cdrom'>
      <driver name='qemu' type='{driver_type}'/>
      <source file='{iso_path}'/>
      <target dev='sda' bus='sata'/>
      <readonly/>
    </disk>"""

        nvram_xml = ""
        if nvram_path:
            nvram_xml = f"    <nvram template='{platform['nvram_template']}'>{nvram_path}</nvram>\n"

        # En Linux x86_64 con KVM, usamos el dominio tipo 'kvm' directamente
        domain_type = "kvm" if platform["accel"] == "kvm" else "qemu"

        # Red: en Linux usamos NAT (default network), en macOS user-mode
        if sys.platform == "linux":
            network_xml = """
    <interface type='network'>
      <source network='default'/>
      <model type='virtio'/>
    </interface>"""
        else:
            network_xml = f"""
    <interface type='user'>
      <mac address='52:54:00:{uuid_str[-8:-6]}:{uuid_str[-6:-4]}:{uuid_str[-4:-2]}'/>
      <model type='virtio'/>
    </interface>"""

        # Video: qxl en Linux (mejor rendimiento), ramfb en macOS ARM
        video_model = platform["video_model"]

        xml = f"""<domain type='{domain_type}'>
  <name>{name}</name>
  <uuid>{uuid_str}</uuid>
  <memory unit='KiB'>{ram_kb}</memory>
  <currentMemory unit='KiB'>{ram_kb}</currentMemory>
  <vcpu placement='static'>{cpus}</vcpu>
  <os>
    <type arch='{platform["arch"]}' machine='{platform["machine"]}'>hvm</type>
    <loader readonly='yes' type='pflash'>{platform["loader"]}</loader>
{nvram_xml}    <boot dev='cdrom'/>
    <boot dev='hd'/>
  </os>
  <features>
    <acpi/>
    <apic/>
  </features>
  <clock offset='utc'/>
  <on_poweroff>destroy</on_poweroff>
  <on_reboot>restart</on_reboot>
  <on_crash>destroy</on_crash>
  <devices>
    <disk type='file' device='disk'>
      <driver name='qemu' type='qcow2'/>
      <source file='{disk_path}'/>
      <target dev='vda' bus='virtio'/>
    </disk>{disk_xml}
{network_xml}
    <serial type='pty'>
      <target type='isa-serial' port='0'/>
    </serial>
    <console type='pty'>
      <target type='serial' port='0'/>
    </console>
    <graphics type='vnc' port='-1' autoport='yes' listen='127.0.0.1'>
      <listen type='address' address='127.0.0.1'/>
    </graphics>
    <controller type='usb' index='0' model='qemu-xhci'/>
    <input type='tablet' bus='usb'/>
    <input type='keyboard' bus='usb'/>
    <video>
      <model type='{video_model}' heads='1' vram='16384'/>
    </video>
    <memballoon model='virtio'/>
  </devices>
</domain>"""

        return xml

    def _find_qemu_img(self):
        """Busca el ejecutable qemu-img en el sistema."""
        for path in os.environ.get("PATH", "").split(os.pathsep):
            candidate = os.path.join(path, "qemu-img")
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
        # Rutas comunes en Linux
        for prefix in ["/usr", "/usr/local", "/opt/homebrew"]:
            candidate = os.path.join(prefix, "bin", "qemu-img")
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
        return "qemu-img"

    def _create_disk_image(self, name, size_gb):
        os.makedirs(self.storage_path, exist_ok=True)
        disk_path = os.path.join(self.storage_path, f"{name}.qcow2")
        qemu_img = self._find_qemu_img()
        cmd = [
            qemu_img, "create", "-f", "qcow2",
            disk_path, f"{size_gb}G"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Error creando disco: {result.stderr}")
        return disk_path

    def create_vm(self, name, ram_mb, cpus, disk_size_gb, iso_path=None):
        if not self.conn:
            raise RuntimeError("No conectado a libvirt")

        self._create_disk_image(name, disk_size_gb)

        nvram_path = os.path.join(self.storage_path, f"{name}_VARS.fd")
        vars_template = self.platform["nvram_template"]
        if not os.path.exists(nvram_path) and os.path.exists(vars_template):
            shutil.copy2(vars_template, nvram_path)

        xml = self._generate_domain_xml(name, ram_mb, cpus, disk_size_gb, iso_path, nvram_path)

        domain = self.conn.defineXML(xml)
        if domain is None:
            raise RuntimeError(f"Error definiendo la VM {name}")
        return domain

    def start_vm(self, name):
        domain = self.get_vm(name)
        if domain is None:
            raise RuntimeError(f"VM '{name}' no encontrada")
        domain.create()
        return True

    def shutdown_vm(self, name):
        domain = self.get_vm(name)
        if domain is None:
            raise RuntimeError(f"VM '{name}' no encontrada")
        domain.shutdown()
        return True

    def reboot_vm(self, name):
        domain = self.get_vm(name)
        if domain is None:
            raise RuntimeError(f"VM '{name}' no encontrada")
        domain.reboot(libvirt.VIR_DOMAIN_REBOOT_DEFAULT)
        return True

    def force_stop_vm(self, name):
        domain = self.get_vm(name)
        if domain is None:
            raise RuntimeError(f"VM '{name}' no encontrada")
        domain.destroy()
        return True

    def delete_vm(self, name):
        domain = self.get_vm(name)
        if domain is None:
            raise RuntimeError(f"VM '{name}' no encontrada")

        try:
            state = domain.info()[0]
            if state == libvirt.VIR_DOMAIN_RUNNING:
                domain.destroy()
        except Exception:
            pass

        try:
            domain.undefineFlags(
                libvirt.VIR_DOMAIN_UNDEFINE_NVRAM
            )
        except libvirt.libvirtError:
            # Si no soporta NVRAM flag, intentar sin flags
            domain.undefine()

        nvram_path = os.path.join(self.storage_path, f"{name}_VARS.fd")
        if os.path.exists(nvram_path):
            os.remove(nvram_path)

        disk_path = os.path.join(self.storage_path, f"{name}.qcow2")
        if os.path.exists(disk_path):
            os.remove(disk_path)

        return True

    def _parse_vnc_port(self, domain):
        try:
            xml = domain.XMLDesc(0)
            match = re.search(r"<graphics[^>]*port='(\d+)'", xml)
            if match:
                return match.group(1)
        except Exception:
            pass
        return None

    def get_vnc_port(self, name):
        domain = self.get_vm(name)
        if not domain:
            return None
        return self._parse_vnc_port(domain)

    def get_domain_state(self, domain):
        state = domain.info()[0]
        return VM_STATES.get(state, f"Desconocido ({state})")
