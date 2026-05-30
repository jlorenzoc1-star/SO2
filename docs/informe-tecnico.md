# Informe Técnico
## Proyecto Final - Sistemas Operativos 2

### Cliente de Virtualización con Python y Libvirt

---

## 1. Introducción

El presente proyecto consiste en el desarrollo de un cliente de virtualización con interfaz gráfica, construido en Python, que permite gestionar máquinas virtuales mediante la API de **libvirt**. La herramienta se ejecuta sobre un sistema operativo Linux (Ubuntu) como HOST y utiliza **QEMU/KVM** como hipervisor para la ejecución de las máquinas virtuales.

El objetivo principal es familiarizar al estudiante con los conceptos de virtualización, hipervisores, gestión de recursos virtuales y desarrollo de interfaces gráficas con **TKinter**.

---

## 2. Marco Teórico

### 2.1 Virtualización

La virtualización es una tecnología que permite crear una representación virtual de recursos físicos como servidores, almacenamiento y redes. Permite ejecutar múltiples sistemas operativos simultáneamente en un mismo hardware físico.

**Tipos de hipervisores:**
- **Tipo 1 (bare-metal):** Se ejecutan directamente sobre el hardware (KVM, ESXi, Hyper-V)
- **Tipo 2 (hosted):** Se ejecutan como aplicación sobre un sistema operativo (VirtualBox, VMware Workstation)

### 2.2 KVM (Kernel-based Virtual Machine)

**KVM** es un módulo del kernel de Linux que convierte al sistema operativo en un hipervisor de Tipo 1. Aprovecha las extensiones de virtualización del hardware (Intel VT-x / AMD-V) para ejecutar máquinas virtuales con rendimiento cercano al nativo. KVM trabaja en conjunto con QEMU, que proporciona la emulación de dispositivos.

### 2.3 Libvirt

**Libvirt** es una API de código abierto que proporciona una capa de abstracción para gestionar diferentes tecnologías de virtualización. Soporta múltiples hipervisores como QEMU/KVM, Xen y LXC. Ofrece bindings para Python (`libvirt-python`), lo que permite el desarrollo de herramientas de gestión personalizadas.

**Componentes principales:**
- `libvirtd`: Demonio que gestiona las VMs
- `virsh`: Cliente de línea de comandos
- `libvirt-python`: Bindings para Python

### 2.4 QEMU

**QEMU** (Quick Emulator) es un emulador y virtualizador de código abierto. Cuando se combina con KVM, QEMU delega la ejecución de instrucciones al hardware real, logrando rendimiento nativo. QEMU se encarga de emular los dispositivos virtuales (disco, red, video, USB).

### 2.5 TKinter

**TKinter** es la biblioteca estándar de Python para construir interfaces gráficas de usuario. Proporciona widgets como botones, tablas, etiquetas y ventanas modales, ideales para aplicaciones de escritorio multiplataforma.

### 2.6 UEFI y OVMF

**OVMF** (Open Virtual Machine Firmware) es la implementación de UEFI para máquinas virtuales x86_64. Proporciona el firmware necesario para el arranque moderno de VMs, reemplazando el BIOS tradicional. En Ubuntu se instala mediante el paquete `ovmf`.

---

## 3. Arquitectura del Sistema

### 3.1 Diagrama de Componentes

```
┌─────────────────────────────────────────────┐
│              INTERFAZ GRÁFICA               │
│  ┌─────────┐ ┌──────────┐ ┌──────────────┐ │
│  │ app.py  │ │vm_list.py│ │ create_vm.py │ │
│  │ Ventana │ │  Tabla   │ │  Formulario  │ │
│  │principal│ │   VMs    │ │    Nueva VM  │ │
│  └────┬────┘ └────┬─────┘ └──────┬───────┘ │
│       └───────────┼──────────────┘          │
│                   │                         │
│  ┌────────────────┼──────────────────────┐  │
│  │        vnc_web.py (Opcional)          │  │
│  │   Servidor HTTP + websockify + noVNC  │  │
│  └────────────────┼──────────────────────┘  │
└───────────────────┼─────────────────────────┘
                    │ libvirt-python API
┌───────────────────┼─────────────────────────┐
│          LIBVIRT MANAGER                     │
│  ┌────────────────┼──────────────────────┐  │
│  │           manager.py                  │  │
│  │  - connect()    - disconnect()        │  │
│  │  - get_vms()    - create_vm()         │  │
│  │  - start_vm()   - shutdown_vm()       │  │
│  │  - reboot_vm()  - delete_vm()         │  │
│  │  - get_vnc_port()                     │  │
│  └────────────────┼──────────────────────┘  │
└───────────────────┼─────────────────────────┘
                    │ libvirt API
┌───────────────────┼─────────────────────────┐
│              QEMU / KVM                     │
│  ┌────────────────┼──────────────────────┐  │
│  │         qemu-system-x86_64            │  │
│  │  -machine pc-q35  -accel kvm          │  │
│  │  -drive qcow2   -cdrom ISO  -vnc :0  │  │
│  └────────────────┼──────────────────────┘  │
└───────────────────┼─────────────────────────┘
                    │
          ┌────────┴────────┐
          │  VM1   VM2  VM3 │
          │ Ubuntu Debian   │
          │        Alpine   │
          └─────────────────┘
```

### 3.2 Estructura del proyecto

```
proyecto-so2/
├── main.py                 # Punto de entrada
├── pyproject.toml          # Dependencias (uv/pip)
├── src/
│   ├── libvirt_manager/
│   │   ├── __init__.py
│   │   └── manager.py      # Capa de abstracción libvirt
│   └── gui/
│       ├── __init__.py
│       ├── app.py           # Ventana principal TKinter
│       ├── vm_list.py       # Tabla de VMs con colores
│       ├── create_vm.py     # Diálogo de creación
│       └── vnc_web.py       # Servidor VNC web (noVNC)
├── novnc/                   # Cliente noVNC (HTML5)
└── docs/
    ├── manual-usuario.md    # Manual de usuario
    └── informe-tecnico.md   # Este documento
```

---

## 4. Desarrollo

### 4.1 Módulo LibvirtManager (`manager.py`)

El módulo `LibvirtManager` encapsula todas las operaciones con la API de libvirt. Sus principales responsabilidades son:

- **Conexión/desconexión**: Se conecta a `qemu:///system` en Linux
- **Listado de VMs**: Obtiene todas las VMs definidas y en ejecución, con su estado, RAM, CPUs y puerto VNC
- **Creación de VMs**: Genera el XML de dominio libvirt con la configuración especificada, crea el disco QCOW2, copia el firmware UEFI NVRAM y define la VM
- **Control de VMs**: Iniciar, apagar, reiniciar, forzar apagado y eliminar
- **VNC**: Parsea el puerto VNC desde el XML del dominio

#### Detección de plataforma

El sistema detecta automáticamente la plataforma y configura:
- **Arquitectura**: x86_64 en Linux
- **Acelerador**: KVM (virtualización por hardware)
- **Firmware**: OVMF (UEFI para x86_64)
- **Red**: NAT mediante la red `default` de libvirt
- **Video**: QXL (mejor rendimiento en Linux)

#### XML de dominio generado

```xml
<domain type='kvm'>
  <name>ubuntu-server</name>
  <memory unit='KiB'>2097152</memory>
  <vcpu placement='static'>2</vcpu>
  <os>
    <type arch='x86_64' machine='pc-q35-8.2'>hvm</type>
    <loader readonly='yes' type='pflash'>/usr/share/OVMF/OVMF_CODE_4M.fd</loader>
    <nvram template='/usr/share/OVMF/OVMF_VARS_4M.fd'>
      /home/user/so2-vms/ubuntu-server_VARS.fd
    </nvram>
    <boot dev='cdrom'/>
    <boot dev='hd'/>
  </os>
  <features>
    <acpi/>
    <apic/>
  </features>
  <devices>
    <disk type='file' device='disk'>
      <driver name='qemu' type='qcow2'/>
      <source file='/home/user/so2-vms/ubuntu-server.qcow2'/>
      <target dev='vda' bus='virtio'/>
    </disk>
    <disk type='file' device='cdrom'>
      <driver name='qemu' type='raw'/>
      <source file='/home/user/isos/ubuntu-24.04-live-server-amd64.iso'/>
      <target dev='sda' bus='sata'/>
      <readonly/>
    </disk>
    <interface type='network'>
      <source network='default'/>
      <model type='virtio'/>
    </interface>
    <graphics type='vnc' port='-1' autoport='yes' listen='127.0.0.1'/>
    <video><model type='qxl'/></video>
    <controller type='usb' model='qemu-xhci'/>
    <input type='tablet' bus='usb'/>
    <input type='keyboard' bus='usb'/>
  </devices>
</domain>
```

### 4.2 Interfaz Gráfica

La GUI se divide en tres componentes principales:

#### `app.py` - Ventana principal
- Barra superior con estado de conexión
- Panel de tabla de VMs
- Barra de botones (9 operaciones)
- Barra de estado para feedback

#### `vm_list.py` - Tabla de VMs
- Treeview de TKinter con 5 columnas: Nombre, Estado, RAM, CPUs, VNC
- Codificación de colores: verde (ejecutando), rojo (apagada), naranja (pausada)
- Selección única de fila para operaciones

#### `create_vm.py` - Diálogo de creación
- Formulario modal con validación
- Selector de archivos ISO/QCOW2
- Creación asíncrona en hilo separado (no bloquea la UI)

### 4.3 VNC Web (`vnc_web.py`)

Para acceso remoto a la consola de las VMs, se implementó un servidor VNC basado en web:
- **websockify**: Proxy WebSocket ↔ TCP para el puerto VNC
- **noVNC**: Cliente VNC en HTML5/JavaScript
- **HTTP Server**: Servidor Python minimalista que sirve la página noVNC

### 4.4 Manejo de concurrencia

Todas las operaciones de libvirt (iniciar, detener, crear VMs) se ejecutan en hilos separados (`threading.Thread`) para no bloquear la interfaz gráfica. El refresco de la lista también es asíncrono. Se utiliza `self.root.after(0, callback)` para actualizar la UI de forma segura desde hilos secundarios.

---

## 5. Entorno de Ejecución

### 5.1 Virtualización anidada

El proyecto se ejecuta dentro de una máquina virtual Ubuntu en VirtualBox (Windows como host). Para que KVM funcione dentro de VirtualBox, se requiere habilitar la virtualización anidada:

```
VBoxManage modifyvm "Ubuntu" --nested-hw-virt on
```

Esto permite que el kernel de Linux acceda a las extensiones VT-x/AMD-V del procesador físico a través de VirtualBox.

### 5.2 Stack de virtualización

```
┌─────────────────────────────┐
│     Windows (Host físico)   │
│  ┌───────────────────────┐  │
│  │  VirtualBox (Tipo 2)  │  │
│  │  ┌─────────────────┐  │  │
│  │  │  Ubuntu (Guest)  │  │  │
│  │  │  ┌─────────────┐ │  │  │
│  │  │  │ KVM (Tipo 1) │ │  │  │
│  │  │  │  ┌────────┐  │ │  │  │
│  │  │  │  │ VM1-3  │  │ │  │  │
│  │  │  │  └────────┘  │ │  │  │
│  │  │  └─────────────┘ │  │  │
│  │  └─────────────────┘  │  │
│  └───────────────────────┘  │
└─────────────────────────────┘
```

---

## 6. Resultados

### 6.1 VMs de prueba creadas

| VM | Sistema Operativo | RAM | CPUs | Disco | Estado |
|---|---|---|---|---|---|
| ubuntu-server | Ubuntu Server 24.04 LTS | 2048 MB | 2 | 10 GB | Ejecutando |
| debian-vm | Debian 12 | 1024 MB | 1 | 8 GB | Ejecutando |
| alpine-vm | Alpine Linux 3.20 | 512 MB | 1 | 5 GB | Ejecutando |

### 6.2 Operaciones verificadas

- [x] Creación de 3 VMs con diferentes sistemas operativos
- [x] Inicio de VMs simultáneas
- [x] Detención graceful (shutdown)
- [x] Reinicio de VMs
- [x] Forzar apagado (destroy)
- [x] Eliminación de VMs con limpieza de recursos
- [x] Visualización de estado en tiempo real
- [x] Consola VNC vía navegador web (noVNC)
- [x] Consola VNC vía cliente nativo (TigerVNC)

---

## 7. Conclusiones

1. **KVM como hipervisor** proporciona rendimiento cercano al nativo al aprovechar las extensiones de virtualización del hardware. Su integración directa en el kernel de Linux lo hace ideal para entornos de producción y desarrollo.

2. **Libvirt como API de virtualización** proporciona una interfaz robusta y bien documentada que simplifica significativamente la gestión de máquinas virtuales. Su integración con Python permite desarrollar herramientas personalizadas con relativa facilidad.

3. **TKinter** demuestra ser una opción práctica y multiplataforma para interfaces gráficas en Python, permitiendo crear GUIs funcionales sin dependencias externas pesadas.

4. **La combinación de tecnologías web** (noVNC + websockify) como complemento a la GUI nativa demuestra la versatilidad del ecosistema Python para resolver problemas de acceso remoto a consolas de forma elegante.

5. **La virtualización anidada** (KVM dentro de VirtualBox) es viable para entornos de desarrollo y pruebas, aunque con una penalización de rendimiento respecto a la ejecución directa sobre hardware.

---

## 8. Referencias

- KVM Documentation: https://www.linux-kvm.org/page/Documents
- Libvirt API Reference: https://libvirt.org/docs/api/
- libvirt-python Documentation: https://libvirt.org/python/
- QEMU Documentation: https://www.qemu.org/docs/master/
- OVMF Firmware: https://github.com/tianocore/tianocore.github.io/wiki/OVMF
- noVNC: https://github.com/novnc/noVNC
- TKinter Documentation: https://docs.python.org/3/library/tkinter.html
- Python Threading: https://docs.python.org/3/library/threading.html
