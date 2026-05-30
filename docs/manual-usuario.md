# Manual de Usuario
## Cliente de Virtualización - Proyecto SO2

### Índice
1. [Requisitos](#requisitos)
2. [Instalación](#instalación)
3. [Uso de la aplicación](#uso-de-la-aplicación)
4. [Operaciones disponibles](#operaciones-disponibles)
5. [Solución de problemas](#solución-de-problemas)

---

### Requisitos

| Componente | Descripción |
|---|---|
| **Sistema Operativo** | Ubuntu 22.04+ (x86_64) |
| **Python** | 3.10+ |
| **Gestor de paquetes** | `uv` o `pip` |
| **Virtualización** | `libvirt` + `qemu-kvm` |
| **ISOs** | Ubuntu Server 24.04, Debian 12, Alpine Linux (amd64) |

**Requisito de hardware:** El procesador debe soportar virtualización (VT-x/AMD-V). Verificar con:
```bash
egrep -c '(vmx|svm)' /proc/cpuinfo
```
Si el resultado es mayor a 0, la virtualización está soportada.

---

### Instalación

#### 1. Instalar dependencias del sistema

```bash
sudo apt update
sudo apt install -y qemu-kvm libvirt-daemon-system libvirt-clients \
    bridge-utils virt-manager ovmf python3-tk python3-pip \
    tigervnc-viewer qemu-utils
```

#### 2. Configurar permisos de usuario

```bash
sudo usermod -aG libvirt $USER
sudo usermod -aG kvm $USER
```

**Importante:** Cerrar sesión y volver a iniciar para que los permisos tomen efecto.

#### 3. Verificar que libvirt esté corriendo

```bash
sudo systemctl enable --now libvirtd
sudo systemctl status libvirtd
```

#### 4. Activar la red NAT por defecto

```bash
sudo virsh net-start default
sudo virsh net-autostart default
```

#### 5. Instalar Python y dependencias del proyecto

**Opción A: Con uv (recomendado)**
```bash
# Instalar uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Instalar dependencias
cd proyecto-so2
uv sync
```

**Opción B: Con pip**
```bash
cd proyecto-so2
pip install libvirt-python websockify
```

#### 6. Descargar imágenes ISO

Crear directorio para ISOs:
```bash
mkdir -p ~/isos
```

| VM | ISO | Descarga |
|---|---|---|
| Ubuntu Server 24.04 | `~/isos/ubuntu-24.04-live-server-amd64.iso` | [ubuntu.com](https://ubuntu.com/download/server) |
| Debian 12 | `~/isos/debian-12-netinst-amd64.iso` | [debian.org](https://www.debian.org/distrib/netinst) |
| Alpine Linux 3.20 | `~/isos/alpine-standard-3.20.0-x86_64.iso` | [alpinelinux.org](https://alpinelinux.org/downloads/) |

---

### Uso de la aplicación

#### Iniciar la aplicación

**Con uv:**
```bash
cd proyecto-so2
uv run python3 main.py
```

**Con pip:**
```bash
cd proyecto-so2
python3 main.py
```

**Nota:** Si se conecta a `qemu:///system`, puede requerir ejecutar con `sudo` o tener el usuario en el grupo `libvirt`.

#### Interfaz principal

La ventana se compone de:

- **Barra superior**: título y estado de conexión a libvirt (verde = conectado)
- **Tabla de VMs**: nombre, estado, RAM, CPUs, puerto VNC
- **Barra de botones**: operaciones disponibles
- **Barra de estado**: mensajes de la última acción

---

### Operaciones disponibles

| Botón | Descripción |
|---|---|
| **🔄 Refrescar** | Actualiza la lista de VMs |
| **➕ Crear VM** | Abre el formulario para crear una nueva VM |
| **▶ Iniciar** | Arranca la VM seleccionada |
| **⏹ Detener** | Apaga la VM seleccionada (shutdown graceful) |
| **🔁 Reiniciar** | Reinicia la VM seleccionada |
| **⏏ Forzar Apagado** | Fuerza el apagado inmediato (equivale a `power off`) |
| **🗑 Eliminar** | Elimina la VM y su disco asociado |
| **🌐 Navegador** | Abre la consola VNC en el navegador web |
| **🖥 VNC** | Abre la consola VNC con TigerVNC |

---

### Crear una máquina virtual

1. Hacer clic en **➕ Crear VM**
2. Completar el formulario:

| Campo | Descripción | Ejemplo |
|---|---|---|
| Nombre | Nombre único de la VM | `ubuntu-server` |
| RAM (MB) | Memoria asignada | `2048` |
| CPUs | Núcleos virtuales | `2` |
| Disco (GB) | Tamaño del disco virtual | `10` |
| ISO/Imagen | Archivo ISO de instalación | `~/isos/ubuntu-24.04-live-server-amd64.iso` |

3. Clic en **Crear VM**

#### Configuración recomendada para las 3 VMs de prueba

| VM | RAM | CPUs | Disco | Imagen |
|---|---|---|---|---|
| `ubuntu-server` | 2048 MB | 2 | 10 GB | `~/isos/ubuntu-24.04-live-server-amd64.iso` |
| `debian-vm` | 1024 MB | 1 | 8 GB | `~/isos/debian-12-netinst-amd64.iso` |
| `alpine-vm` | 512 MB | 1 | 5 GB | `~/isos/alpine-standard-3.20.0-x86_64.iso` |

---

### Ver máquinas virtuales

La tabla principal muestra todas las VMs con colores de estado:

| Color | Estado |
|---|---|
| 🟢 Verde | **Ejecutando** - La VM está activa |
| 🔴 Rojo | **Apagada** - La VM está detenida |
| 🟠 Naranja | **Pausada** - La VM está suspendida |

La columna **VNC** muestra el puerto para conectarse a la consola.

---

### Conectarse a una VM

#### Opción 1: Navegador web (recomendado)
1. Seleccionar la VM en la tabla
2. Clic en **🌐 Navegador**
3. Se abre el navegador mostrando la consola de la VM vía noVNC

#### Opción 2: TigerVNC
1. Seleccionar la VM en la tabla
2. Clic en **🖥 VNC**
3. Se abre la ventana del visor TigerVNC

---

### Solución de problemas

| Problema | Solución |
|---|---|
| **Error de conexión a libvirt** | `sudo systemctl restart libvirtd` |
| **"Permission denied"** | Verificar que el usuario esté en grupo `libvirt`: `groups $USER` |
| **VM no arranca** | Verificar que la ISO existe y la ruta es correcta |
| **"Cannot access storage"** | Verificar permisos: `sudo chmod 644 ~/isos/*.iso` |
| **No hay puerto VNC** | La VM debe estar en estado Ejecutando |
| **Red no funciona en VM** | `sudo virsh net-start default` |
| **KVM no disponible** | Habilitar VT-x/AMD-V en BIOS. En VirtualBox: habilitar "Nested VT-x/AMD-V" |
| **VMs previas bloqueadas** | `rm -rf ~/so2-vms && sudo systemctl restart libvirtd` |

---

### Notas para VirtualBox (virtualización anidada)

Si se ejecuta Ubuntu dentro de VirtualBox, se necesita habilitar la virtualización anidada:

1. Apagar la VM de Ubuntu en VirtualBox
2. En la configuración de la VM → Sistema → Procesador → Marcar **"Habilitar VT-x/AMD-V anidado"**
3. O desde línea de comandos (Windows):
```cmd
VBoxManage modifyvm "Ubuntu" --nested-hw-virt on
```
4. Iniciar la VM nuevamente
