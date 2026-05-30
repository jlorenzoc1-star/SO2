# Cliente de Virtualización - Sistemas Operativos 2

Gestor de máquinas virtuales con interfaz gráfica desarrollado en Python, utilizando **libvirt** y **QEMU/KVM** como backend de virtualización.

## Características

- Crear, iniciar, detener, reiniciar y eliminar máquinas virtuales
- Interfaz gráfica con TKinter
- Visualización de estado en tiempo real (colores por estado)
- Consola VNC vía navegador web (noVNC) o cliente nativo (TigerVNC)
- Soporte UEFI (OVMF) para VMs modernas
- Red NAT automática mediante libvirt

## Requisitos

- Ubuntu 22.04+ (x86_64)
- Python 3.10+
- QEMU/KVM + libvirt
- Virtualización habilitada en BIOS (VT-x/AMD-V)

## Instalación rápida

```bash
# Instalar dependencias del sistema
sudo apt install -y qemu-kvm libvirt-daemon-system libvirt-clients \
    bridge-utils ovmf python3-tk qemu-utils tigervnc-viewer

# Agregar usuario al grupo libvirt
sudo usermod -aG libvirt $USER
sudo usermod -aG kvm $USER

# Habilitar libvirtd
sudo systemctl enable --now libvirtd
sudo virsh net-start default
sudo virsh net-autostart default

# Instalar dependencias Python (con uv)
uv sync

# O con pip
pip install libvirt-python websockify
```

## Ejecución

```bash
uv run python3 main.py
# o
python3 main.py
```

## Estructura del proyecto

```
proyecto-so2/
├── main.py                 # Punto de entrada
├── pyproject.toml          # Dependencias
├── src/
│   ├── libvirt_manager/
│   │   └── manager.py      # Capa de abstracción libvirt/KVM
│   └── gui/
│       ├── app.py           # Ventana principal
│       ├── vm_list.py       # Tabla de VMs
│       ├── create_vm.py     # Diálogo de creación
│       └── vnc_web.py       # Servidor VNC web
├── novnc/                   # Cliente noVNC (HTML5)
└── docs/
    ├── manual-usuario.md
    └── informe-tecnico.md
```

## Documentación

- [Manual de Usuario](docs/manual-usuario.md)
- [Informe Técnico](docs/informe-tecnico.md)
