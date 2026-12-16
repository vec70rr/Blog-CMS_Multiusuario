# Práctica 5 — Virtualización en el cómputo en la nube

| | |
|---|---|
| **Institución** | Instituto Politécnico Nacional · Escuela Superior de Cómputo |
| **Unidad de aprendizaje** | Sistemas Distribuidos · grupo 7CV1 · semestre 27/1 |
| **Alumno** | Hernández Ramírez Lizandro (`vec70rr`) |
| **Equipo usado** | Laptop con Ubuntu 24.04.4 LTS (kernel 7.0), 16 GB de RAM, VT-x activo · VirtualBox 7.2.24 · Docker 29.1.3 · Compose 2.40.3 · Kind 0.25.0 · kubectl 1.35 |
| **Entrega** | Este archivo, su versión PDF `P5_HernandezRamirezLizandro_7CV1.pdf` y el código en esta carpeta |

> Las capturas de terminal en [`evidencias/P05/`](../../evidencias/P05/) se generaron a partir de la
> salida real de cada comando, que también se guardó en `.txt` junto a cada imagen. Las capturas
> «navegador» son de Chromium sin interfaz (headless) apuntando a la URL indicada en la barra. Las de la
> actividad 1 son de la consola de la VM (`VBoxManage controlvm … screenshotpng`) y de VirtualBox Manager.

**Código fuente (esta carpeta):**

| Ruta | Contenido |
|---|---|
| `web/` | `index.html` y `Dockerfile` de la imagen `mi-web:v1` (nginx:alpine) |
| `multistage/` | «Hola Mundo» en Go: `Dockerfile` multietapa (distroless) y `Dockerfile.una-etapa` para comparar |
| `compose/` | App Flask + PostgreSQL: `app.py`, `requirements.txt`, `Dockerfile`, `docker-compose.yml` |
| `k8s/` | `kind.yaml` (clúster de 3 nodos), `deployment.yaml`, `service.yaml` y `simular-falla.sh` |

---

## Actividad 1. Creación y administración de máquinas virtuales

**Hipervisor:** VirtualBox 7.2.24 sobre la misma laptop. `VBoxManage list hostinfo` confirma que el
procesador (Intel Core i7-13650HX) tiene virtualización por hardware y paginación anidada. Como el
equipo tiene Secure Boot activo, primero se firmaron los módulos `vboxdrv`, `vboxnetflt` y
`vboxnetadp` con una llave MOK inscrita en el firmware. Las capturas de la consola de la VM se
tomaron con `VBoxManage controlvm ubuntu-srv-p5 screenshotpng`, que guarda exactamente lo que
muestra la pantalla virtual. Las de VirtualBox Manager son de la ventana real.

| Paso | Qué hice | Qué observé | Evidencia |
|---|---|---|---|
| 2. Crear la VM | `VBoxManage createvm` con tipo `Ubuntu24_LTS_64`, `--cpus 2 --memory 2048 --nic1 nat` y un VDI de 20 480 MB en variante *Standard* (dinámico) en un controlador SATA | El disco recién creado ocupaba **2 MB** en el anfitrión aunque su capacidad es de 20 GB. VirtualBox Manager muestra 2048 MB, 2 procesadores, paginación anidada, paravirtualización KVM y adaptador NAT | `P05_A1_01_crear_vm.png`, `P05_A1_01_virtualbox_detalles.png` |
| 2. Instalar el SO | ISO `ubuntu-24.04.5-live-server-amd64.iso` (SHA-256 comprobado con el `SHA256SUMS` de releases.ubuntu.com) e instalación desatendida con `VBoxManage unattended install`, que genera la configuración *autoinstall* de Subiquity, crea el usuario `vec70rr` e instala las Guest Additions | La instalación tardó unos 8 minutos. Ya instalado, el sistema llegó al login en unos 42 segundos. Dentro de la VM se ven Ubuntu 24.04.5 LTS, kernel 6.8, 2 vCPU, 1.9 GiB de RAM, disco de 20 GB e IP 10.0.2.15/24 con la puerta de enlace 10.0.2.2 del NAT de VirtualBox | `P05_A1_02_instalar_so.png`, `P05_A1_02_instalar_so_ventana.png`, `P05_A1_03_so_instalado.png` |
| 3. Snapshots | Comprobé que `nginx` no existía, tomé `01-inicial`, instalé `nginx` (servicio `active`, `HTTP/1.1 200 OK`), apagué y tomé `02-con-nginx`, restauré `01-inicial` y volví a arrancar | Tras restaurar, `dpkg` dice que el paquete no está instalado y el puerto 80 no responde. En VirtualBox Manager se ve el árbol `01-inicial → 02-con-nginx` y el estado actual colgando de `01-inicial` | `P05_A1_04_antes_sin_nginx.png`, `P05_A1_05_nginx_instalado.png`, `P05_A1_04_snapshots.png`, `P05_A1_04_snapshots_gui.png`, `P05_A1_06_restaurado_sin_nginx.png` |
| 4. RAM encendida | Con la VM corriendo: `VBoxManage modifyvm --memory 3072`, y después los cambios que sí admite `controlvm` | `modifyvm` falla con «*already locked for a session*». En caliente sí se aplicaron el límite de CPU (`cpuexecutioncap 50`) y una regla de reenvío de puertos NAT (2222 → 22). El globo de memoria (`guestmemoryballoon 768`) quedó configurado, pero la métrica `Guest/RAM/Usage/Balloon` siguió en 0 kB: el invitado no lo infló | `P05_A1_07_ram_encendida.png`, `P05_A1_07_ram_encendida_guest.png` |
| 4. RAM apagada | Apagué la VM y repetí `modifyvm --memory 3072`, arranqué y revisé `free -h`. Al final regresé a 2048 MB | Con la VM apagada el cambio se aceptó sin error y el invitado vio 2.9 GiB (`MemTotal` 3 044 024 kB) | `P05_A1_08_ram_apagada.png`, `P05_A1_08_ram_apagada_guest.png` |
| 5. Exportar | `VBoxManage export --ovf20 --manifest` a `ubuntu-srv-p5.ova` y revisión del archivo con `tar` y con `VBoxManage import --dry-run` | El OVA pesa 2.8 GB y contiene tres archivos: el descriptor `.ovf`, el disco `-disk001.vmdk` y el manifiesto `.mf` con el SHA-256 de los otros dos. El simulacro de importación reconoce la VM: Ubuntu 24.04, 2 CPU, 2048 MB, NAT y el disco | `P05_A1_09_exportar_ova.png` |

**Qué se puede cambiar en caliente y qué no.** La memoria base, el número de vCPU (si no se activó
*CPU hot-plug* con la VM apagada), el chipset, el firmware y los controladores de disco solo se
cambian con la VM apagada: con la VM encendida, `modifyvm` ni siquiera obtiene el candado de
escritura sobre la configuración. VirtualBox explica que, normalmente, para cambiar la memoria hay
que apagar la VM, y que la única vía en caliente es el *memory ballooning*. Con ese mecanismo las
Guest Additions reservan memoria dentro del kernel del invitado para que VirtualBox la reasigne a
otra VM; esa memoria no vuelve como memoria libre al anfitrión (Oracle, s.f.-f). Por eso el globo no
cambia el `MemTotal` del invitado, y en esta prueba ni siquiera llegó a inflarse. Las vCPU se pueden
agregar o quitar en caliente con `controlvm plugcpu/unplugcpu` solo si antes se activó
`--cpu-hotplug on` con la VM apagada y el invitado lo soporta. Linux admite agregar y quitar CPU;
Windows solo agregar (Oracle, s.f.-g). En cambio, sí se modifican en caliente el límite de CPU, las
reglas de NAT, el estado del cable de red, el modo de los adaptadores, los medios ópticos y USB.
Estas restricciones son las mismas en la nube: en Compute Engine o en EC2, cambiar el tipo de
máquina (vCPU y RAM) exige detener la instancia.

**Qué contiene un OVA y por qué sirve para la portabilidad.** OVF (Open Virtualization Format) es un
estándar multiplataforma para empaquetar *appliances* virtuales: una o varias imágenes de disco
(normalmente VMDK) y un descriptor XML `.ovf` con la configuración de la VM. Un OVA es ese mismo
conjunto empacado en un solo archivo TAR, por eso cualquier herramienta TAR puede abrirlo
(Oracle, s.f.-e); `tar -tvf` lo confirmó. El descriptor no habla de «VirtualBox», sino de recursos
CIM genéricos (`rasd:VirtualQuantity` 2 para la CPU y 2048 para la memoria, tipo de SO, adaptador de
red, controlador). El disco va en VMDK *streamOptimized*, un formato comprimido que VMware, Proxmox y
otros hipervisores pueden importar. El manifiesto `.mf` permite verificar que nada se corrompió al
copiar el archivo. Hay una limitación: OVF no describe snapshots, así que se exporta solo el estado
actual con el disco «aplanado» (Oracle, s.f.-e). Se ve en el VMDK exportado, con
`parentCID=ffffffff` (sin padre) y 41 943 040 sectores (20 GiB), aunque la VM tenía dos snapshots.

**Incidente durante la práctica.** El primer intento de snapshot fue en vivo (`--live`, con la VM
encendida). Se quedó pegado más de 20 minutos guardando la RAM, con el proceso de la VM al 110 % de
CPU sin escribir datos. Hubo que terminar ese proceso y quitar del `.vbox` el disco diferencial vacío
que dejó, porque impedía volver a registrar la VM. Todos los snapshots de la tabla se tomaron con la
VM apagada: no guardan memoria y se crearon en menos de un segundo. Además, el primer `restore` falló
porque la ventana de la VM seguía cerrando su sesión. Se repitió unos segundos después y esa salida
es la que aparece en `P05_A1_04_snapshots.txt`. En `P05_A1_02_instalar_so.txt` la contraseña de la
VM se reemplazó por asteriscos.

![Creación de la VM](../../evidencias/P05/P05_A1_01_crear_vm.png)
![VirtualBox Manager: detalles de la VM](../../evidencias/P05/P05_A1_01_virtualbox_detalles.png)
![Instalación desatendida](../../evidencias/P05/P05_A1_02_instalar_so.png)
![Instalador en la ventana de la VM](../../evidencias/P05/P05_A1_02_instalar_so_ventana.png)
![SO instalado](../../evidencias/P05/P05_A1_03_so_instalado.png)
![Antes del snapshot: sin nginx](../../evidencias/P05/P05_A1_04_antes_sin_nginx.png)
![nginx instalado](../../evidencias/P05/P05_A1_05_nginx_instalado.png)
![Snapshots con VBoxManage](../../evidencias/P05/P05_A1_04_snapshots.png)
![Árbol de snapshots](../../evidencias/P05/P05_A1_04_snapshots_gui.png)
![Restaurado: sin nginx](../../evidencias/P05/P05_A1_06_restaurado_sin_nginx.png)
![RAM con la VM encendida](../../evidencias/P05/P05_A1_07_ram_encendida.png)
![RAM vista por el invitado (encendida)](../../evidencias/P05/P05_A1_07_ram_encendida_guest.png)
![RAM con la VM apagada](../../evidencias/P05/P05_A1_08_ram_apagada.png)
![RAM vista por el invitado tras el cambio](../../evidencias/P05/P05_A1_08_ram_apagada_guest.png)
![Exportación OVA](../../evidencias/P05/P05_A1_09_exportar_ova.png)

### Preguntas de reflexión


**a) NAT vs. Bridge.** En modo NAT la VM se comporta como un equipo detrás de un router: VirtualBox le asigna por DHCP una dirección en una red privada propia (la primera interfaz NAT usa 10.0.2.0/24), la VM puede salir a Internet y al anfitrión, pero es invisible e inalcanzable desde fuera a menos que configure reenvío de puertos (Oracle, s.f.-a). En modo Bridge, VirtualBox se conecta directamente a una tarjeta de red física del anfitrión e intercambia paquetes con la red real, así que la VM aparece como un equipo más de la LAN, con su propia IP del router o DHCP de la red, y el tráfico fluye en ambos sentidos con el anfitrión, otras VMs y la red externa (Oracle, s.f.-a). NAT lo usaría para un laboratorio aislado o para una VM que solo necesita descargar paquetes (como la VM de la actividad 1, que solo necesita `apt install nginx`), porque no expone servicios a la red y no depende de que la red del lugar entregue IPs. Bridge lo usaría cuando la VM debe ofrecer un servicio a otros equipos de la red (un servidor web o de base de datos de prueba accesible desde otra computadora, o un clúster de varias VMs en máquinas distintas), sabiendo que en redes institucionales con filtrado por MAC o portal cautivo puede no obtener dirección.

**b) Disco dinámico vs. tamaño fijo.** Un disco dinámico arranca casi vacío y el archivo crece en el anfitrión conforme el invitado escribe sectores, hasta la capacidad máxima; un disco fijo reserva desde el principio un archivo del tamaño completo, y su creación puede tardar bastante según el tamaño y la velocidad del disco (Oracle, s.f.-b). La ventaja del dinámico es el ahorro de espacio y la rapidez para crearlo y copiarlo (un disco de 20 GB virtuales ocupa en el anfitrión solo lo que realmente usa Ubuntu Server). En la actividad 1 el VDI recién creado ocupaba 2 MB y, con Ubuntu Server y las Guest Additions instalados, 5.9 GB. El fijo tiene mejor rendimiento en escritura: el manual de VirtualBox indica que, mientras el archivo dinámico no se estabiliza, las escrituras pueden ser más lentas que con un disco fijo, porque cada vez que crece hay que asignar bloques nuevos y actualizar los metadatos del archivo; la diferencia se vuelve despreciable cuando el disco ya alcanzó su tamaño de trabajo (Oracle, s.f.-b). En un laboratorio prefiero el dinámico; en una base de datos con mucha escritura usaría el fijo. Otra desventaja del dinámico es que permite sobrecomprometer el espacio del anfitrión: si varias VMs crecen al mismo tiempo, el disco físico se puede llenar.

**c) ¿Por qué la nube no usa VirtualBox ni Workstation, y qué hipervisor usa cada proveedor?** Los hipervisores Tipo 2 corren como una aplicación sobre un sistema operativo de propósito general, lo que añade una capa de planificación, controladores y superficie de ataque que no aporta nada a un servidor dedicado a hospedar VMs de miles de clientes. Un proveedor de nube necesita un hipervisor Tipo 1 mínimo y endurecido, con migración en vivo, aprovisionamiento por API, aislamiento fuerte entre inquilinos y descarga de red y almacenamiento a hardware especializado; además, las licencias de escritorio no contemplan ese uso. Lo que usa cada uno hoy: **AWS** empezó con Xen (con el dominio privilegiado Dom0), y desde la familia C5 (2017) el Nitro System eliminó Dom0: el hipervisor actual es «un hipervisor minimizado, desarrollado a la medida, basado en KVM», y las funciones de red, almacenamiento y gestión se descargaron a tarjetas Nitro dedicadas (Amazon Web Services, s.f.-a). **Azure** usa el «Azure hypervisor», que Microsoft documenta como basado en Windows Hyper-V, con límites de seguridad entre las particiones invitadas y la partición anfitriona privilegiada (Microsoft, s.f.-a). **Google Cloud** usa KVM; Google explicó que lo endureció reduciendo las instrucciones emuladas, eliminando componentes no usados y sustituyendo QEMU por un componente de espacio de usuario propio (Honig y Porter, 2017). Es decir, dos de los tres grandes corren sobre KVM, el mismo núcleo que usa Proxmox VE.

---

## Actividad 2. Contenedores: de Dockerfile a despliegue

### Parte A — Docker básico

| Paso | Comando y resultado | Evidencia |
|---|---|---|
| 1. Instalación | `docker --version` → 29.1.3; Compose 2.40.3 | `P05_A2_01_version.png` |
| 2. Primer contenedor | `docker run -d -p 8080:80 --name mi-nginx nginx:alpine` → HTTP 200 en `http://localhost:8080` | `P05_A2_02_run_nginx.png`, `P05_A2_02_navegador_nginx.png` |
| 3. Imagen propia | `docker build -t mi-web:v1 web/` y `docker run -p 8081:80` → la página personalizada | `P05_A2_03_build_mi-web.png`, `P05_A2_03_navegador_mi-web.png` |
| 4. Multietapa | Go compilado en `golang:1.23-alpine` y copiado a `distroless/static:nonroot` | `P05_A2_04_multistage.png` |
| 5. Inspección y limpieza | `docker inspect`, `docker logs`, `docker stats` y después `docker system prune -a` | `P05_A2_05_inspect_logs_stats.png`, `P05_A2_07_limpieza.png` |

**Comparación de tamaños (paso 4):**

| Imagen | Contenido | Tamaño |
|---|---|---|
| `hola-go:una-etapa` | SDK completo de Go + Alpine + binario | **477 MB** |
| `hola-go:multietapa` | Solo el binario estático sobre distroless, usuario no root | **13.5 MB** |

La imagen multietapa pesa **35 veces menos** (−97 %). Además, `docker run --entrypoint sh hola-go:multietapa` falla con «`sh`: executable file not found»: la imagen final no tiene shell que un atacante pueda usar.

**Nota sobre la limpieza.** El manual pide `docker system prune -a`. En esta laptop ese comando habría borrado también las imágenes del proyecto integrador (auth, posts, media, gateway y postgres), así que lo acoté a lo creado en la práctica: todas las imágenes llevan `LABEL practica=P05` y se ejecutó `docker system prune -a -f --filter label=practica=P05`, que liberó 1.161 GB. Después se verificó que no quedara ningún contenedor ni imagen de la práctica.

```dockerfile
FROM nginx:alpine
LABEL practica=P05
COPY index.html /usr/share/nginx/html/index.html
```

```dockerfile
# Etapa 1: compila un binario estático.
FROM golang:1.23-alpine AS build
WORKDIR /src
COPY go.mod main.go ./
RUN CGO_ENABLED=0 go build -ldflags="-s -w" -o /hola .

# Etapa 2: solo el binario sobre distroless (sin shell ni gestor de paquetes), como usuario no root.
FROM gcr.io/distroless/static-debian12:nonroot
LABEL practica=P05
COPY --from=build /hola /hola
EXPOSE 8080
ENTRYPOINT ["/hola"]
```

```dockerfile
# Una sola etapa: la imagen final lleva el compilador y todo el SDK de Go.
FROM golang:1.23-alpine
LABEL practica=P05
WORKDIR /src
COPY go.mod main.go ./
RUN go build -o /hola .
EXPOSE 8080
CMD ["/hola"]
```

![Versión](../../evidencias/P05/P05_A2_01_version.png)
![docker run nginx](../../evidencias/P05/P05_A2_02_run_nginx.png)
![nginx en el navegador](../../evidencias/P05/P05_A2_02_navegador_nginx.png)
![build mi-web](../../evidencias/P05/P05_A2_03_build_mi-web.png)
![mi-web en el navegador](../../evidencias/P05/P05_A2_03_navegador_mi-web.png)
![multistage](../../evidencias/P05/P05_A2_04_multistage.png)
![inspect, logs y stats](../../evidencias/P05/P05_A2_05_inspect_logs_stats.png)

### Parte B — Aplicación multicontenedor con Docker Compose

Un contador de visitas en **Flask** (servido con gunicorn como usuario `nobody`) que en cada petición inserta una fila en **PostgreSQL 16** y muestra el total. La app encuentra la base por el nombre del servicio, `db`, que resuelve el DNS interno de Docker. Compose solo arranca `web` cuando el *healthcheck* de `db` (`pg_isready`) responde.

Verificación (`P05_A2_06_compose_up.png`): tres peticiones devolvieron 1, 2 y 3 visitas. Desde `web`, el nombre `db` resolvió a 172.19.0.2; los dos contenedores comparten la red `p05_default`; y `psql` dentro de `db` contó las mismas 3 filas. Al final, `docker compose down -v` borró contenedores, red y volumen (`P05_A2_07_limpieza.png`).

```yaml
# Aplicación web (Flask) + base de datos (PostgreSQL) en una red interna de Compose.
name: p05
services:
  web:
    build: .
    ports: ["5000:5000"]
    environment:
      DATABASE_URL: postgresql://visitas:${DB_PASSWORD:-solo-local}@db:5432/visitas
    depends_on:
      db: {condition: service_healthy}
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: visitas
      POSTGRES_DB: visitas
      POSTGRES_PASSWORD: ${DB_PASSWORD:-solo-local}
    volumes: [datos:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "visitas"]
      interval: 2s
      retries: 15
volumes:
  datos:
```

```dockerfile
FROM python:3.12-slim
LABEL practica=P05
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
USER nobody
EXPOSE 5000
CMD ["gunicorn", "-b", "0.0.0.0:5000", "app:app"]
```

```python
import os

import psycopg
from flask import Flask

app = Flask(__name__)
DSN = os.environ["DATABASE_URL"]


def init():
    with psycopg.connect(DSN) as c:
        c.execute("CREATE TABLE IF NOT EXISTS visitas (id serial PRIMARY KEY, ts timestamptz DEFAULT now())")


@app.route("/")
def index():
    with psycopg.connect(DSN) as c:
        c.execute("INSERT INTO visitas DEFAULT VALUES")
        total, ultima = c.execute("SELECT count(*), max(ts) FROM visitas").fetchone()
        version = c.execute("SELECT version()").fetchone()[0].split(",")[0]
    return (f"<h1>Contador de visitas</h1><p>Visitas guardadas en PostgreSQL: <b>{total}</b></p>"
            f"<p>Última: {ultima:%Y-%m-%d %H:%M:%S}</p><p>Servidor de base de datos: {version} "
            f"(host <code>db</code>, resuelto por el DNS interno de Docker)</p>")


init()
```

![compose up](../../evidencias/P05/P05_A2_06_compose_up.png)
![app en el navegador](../../evidencias/P05/P05_A2_06_navegador_compose.png)
![limpieza](../../evidencias/P05/P05_A2_07_limpieza.png)

### Preguntas de reflexión


**a) Podman rootless vs. daemon de Docker con root.** En la instalación estándar, Docker funciona con un proceso servidor (`dockerd`) que corre como root y al que el cliente `docker` habla por un socket UNIX; la propia documentación de Docker dice que el daemon requiere privilegios de root salvo que se active el modo rootless, y advierte que pertenecer al grupo `docker` otorga privilegios equivalentes a root (Docker Inc., s.f.-a; Docker Inc., s.f.-c). En la práctica, quien puede hablar con el socket puede lanzar un contenedor que monte `/` del anfitrión y obtener control total, y una vulnerabilidad de escape del contenedor termina en un proceso con UID 0 del anfitrión. Podman, en cambio, es «una herramienta sin daemon» y la mayoría de sus comandos corren como usuario normal: al usarse en modo rootless crea automáticamente un *user namespace* donde el root del contenedor se mapea a los UID subordinados del usuario (`/etc/subuid`, `/etc/subgid`) (Podman, s.f.). Si alguien escapa del contenedor, cae como un usuario sin privilegios, y cada contenedor es un proceso hijo del usuario, sin un servicio central privilegiado que atacar. Docker también ofrece hoy un modo rootless en el que el daemon y los contenedores corren dentro de un user namespace (a diferencia de `userns-remap`, donde el daemon sigue siendo root), pero es opcional y tiene limitaciones de red y almacenamiento (Docker Inc., s.f.-b); en Podman es el comportamiento por defecto.

**b) Multi-stage y distroless.** En un Dockerfile de una sola etapa, la imagen final arrastra el compilador, el gestor de paquetes, las cabeceras y los artefactos intermedios del build. Con multi-stage, la primera etapa compila y la etapa final solo copia el binario o los archivos resultantes, así que la imagen pesa menos (se descarga y arranca más rápido, y ocupa menos en el registro) y tiene menos paquetes en los que puede aparecer una vulnerabilidad o que un atacante pueda aprovechar (por ejemplo, un shell o `curl` para descargar herramientas). Las imágenes *distroless* llevan esto al extremo: según su repositorio oficial, «contienen solo tu aplicación y sus dependencias de ejecución», sin gestor de paquetes, sin shell ni otros programas de una distribución Linux estándar (GoogleContainerTools, s.f.). Google justifica su uso con que restringir el contenedor a lo estrictamente necesario es una práctica que siguen Google y otras grandes empresas, que mejora la relación señal-ruido de los escáneres de CVE y que reduce el trabajo de demostrar la procedencia de lo que se ejecuta (GoogleContainerTools, s.f.). La contrapartida es que no se puede entrar con `docker exec -it ... sh` para depurar; para eso existen variantes `:debug`.

**c) Comunicación entre contenedores en Docker Compose.** Al ejecutar `docker compose up`, Compose crea por defecto una red llamada `<proyecto>_default` (el proyecto toma el nombre del directorio) y conecta ahí a todos los servicios; cada servicio registra su nombre en un servidor DNS interno, de modo que los contenedores se alcanzan usando el nombre del servicio como nombre de host, por ejemplo `postgres://db:5432` desde el servicio `web` (Docker Inc., s.f.-d). El DNS interno de Docker resuelve ese nombre a la IP actual del contenedor, por lo que no hay que fijar direcciones: si el contenedor de la base de datos se recrea con otra IP, la aplicación sigue funcionando. Un detalle importante es que entre servicios se usa el puerto del contenedor (`CONTAINER_PORT`), no el publicado en el anfitrión; el mapeo `HOST:CONTAINER` solo sirve para entrar desde fuera de la red (Docker Inc., s.f.-d). Por eso en mi `docker-compose.yml` la base de datos no necesita publicar ningún puerto al anfitrión, lo que además reduce su exposición.

---

## Actividad 3. Orquestación con Kubernetes (Kind)

Usé **Kind** con un clúster de tres nodos: un plano de control y dos *workers*, para poder ver cómo se reparten los pods. El NodePort 30080 se publica en `localhost:30080`.

| Paso | Resultado | Evidencia |
|---|---|---|
| 1. Clúster | `kind create cluster --config k8s/kind.yaml` → 3 nodos registrados con Kubernetes v1.31.2 (la captura se tomó a los 17 s, todavía `NotReady` mientras arrancaba la red CNI; en el paso 2 los pods ya corren en los dos *workers*) | `P05_A3_01_cluster.png` |
| 2–3. Deployment + Service | 2 réplicas de `nginx:1.25-alpine`; Service NodePort 80:30080; responde «Welcome to nginx!» | `P05_A3_02_deploy_service.png`, `P05_A3_02_navegador_nodeport.png` |
| 4. Escalado | `--replicas=5` → 3 pods en `p05-worker2` y 2 en `p05-worker`; `--replicas=1` → los otros 4 pasan a *Terminating* y queda 1 | `P05_A3_03_escalado.png` |
| 5. Falla simulada | Se borró un pod: el ReplicaSet creó otro y el Deployment volvió a **2/2 réplicas listas en 2.8 s** | `P05_A3_04_falla_pod.png` |
| 6. Rolling update | `kubectl set image ... nginx:1.27-alpine`: con `maxSurge: 1` y `maxUnavailable: 0` los pods se reemplazan de uno en uno; el encabezado `Server` cambia a `nginx/1.27.5` | `P05_A3_05_rolling_update.png` |
| 6. Rollback | `kubectl rollout undo` → vuelve a la revisión 1 (`nginx:1.25-alpine`, `Server: nginx/1.25.5`) | `P05_A3_06_rollback.png` |
| Limpieza | `kind delete cluster --name p05` | `P05_A3_07_limpieza.png` |

El tiempo de recuperación se mide con `k8s/simular-falla.sh`, que cuenta desde el `kubectl delete pod` hasta que el Deployment reporta otra vez 2 réplicas *Ready*. Ese tiempo incluye la sonda de *readiness*, que revisa cada 2 s.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: mi-app
  labels: {app: mi-app}
spec:
  replicas: 2
  selector:
    matchLabels: {app: mi-app}
  strategy:
    type: RollingUpdate
    rollingUpdate: {maxUnavailable: 0, maxSurge: 1}
  template:
    metadata:
      labels: {app: mi-app}
    spec:
      containers:
        - name: nginx
          image: nginx:1.25-alpine
          ports: [{containerPort: 80}]
          readinessProbe:
            httpGet: {path: /, port: 80}
            periodSeconds: 2
```

```yaml
apiVersion: v1
kind: Service
metadata:
  name: mi-app
spec:
  type: NodePort
  selector: {app: mi-app}
  ports:
    - port: 80
      targetPort: 80
      nodePort: 30080
```

```yaml
# Clúster local de 3 nodos; el NodePort 30080 se publica en localhost:30080.
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
name: p05
nodes:
  - role: control-plane
    extraPortMappings:
      - {containerPort: 30080, hostPort: 30080}
  - role: worker
  - role: worker
```

![clúster](../../evidencias/P05/P05_A3_01_cluster.png)
![deployment y service](../../evidencias/P05/P05_A3_02_deploy_service.png)
![NodePort en el navegador](../../evidencias/P05/P05_A3_02_navegador_nodeport.png)
![escalado](../../evidencias/P05/P05_A3_03_escalado.png)
![falla de un pod](../../evidencias/P05/P05_A3_04_falla_pod.png)
![rolling update](../../evidencias/P05/P05_A3_05_rolling_update.png)
![rollback](../../evidencias/P05/P05_A3_06_rollback.png)
![limpieza](../../evidencias/P05/P05_A3_07_limpieza.png)

### Preguntas de reflexión


**a) Pod vs. contenedor.** Un contenedor es un proceso aislado creado a partir de una imagen; un Pod es la unidad mínima que Kubernetes despliega y gestiona: «un grupo de uno o más contenedores, con recursos de almacenamiento y red compartidos, y una especificación de cómo ejecutarlos» (Kubernetes, s.f.-a). Todos los contenedores de un Pod comparten la misma IP y espacio de puertos (se hablan por `localhost`), pueden montar los mismos volúmenes y se programan siempre juntos en el mismo nodo. Kubernetes gestiona Pods y no contenedores sueltos porque muchas aplicaciones reales son grupos de procesos fuertemente acoplados (la app más un *sidecar* de logs o de proxy, o un *init container* que prepara datos) que deben vivir y morir juntos; el Pod le da a ese grupo una identidad de red y un ciclo de vida comunes. Además, abstraer el contenedor en el Pod permite que Kubernetes trabaje con cualquier runtime compatible con CRI (containerd, CRI-O, o incluso runtimes con microVMs como Kata) sin depender de Docker.

**b) ¿Qué hace un Deployment que un Pod solo no puede?** Un Pod creado a mano no se recrea si se borra o si su nodo falla; por eso la documentación dice que normalmente no se crean Pods directamente, sino mediante recursos como Deployment o Job (Kubernetes, s.f.-a). El Deployment administra un ReplicaSet y aporta, según la documentación oficial (Kubernetes, s.f.-b): (1) **mantener el número deseado de réplicas**, recreando Pods eliminados, que fue lo que observé al borrar un Pod en la actividad; (2) **escalado** declarativo o con `kubectl scale`; (3) **actualizaciones *rolling***: al cambiar la plantilla crea un ReplicaSet nuevo y lo escala gradualmente mientras reduce el viejo, sin tiempo fuera de servicio; (4) **rollback** a una revisión anterior si la nueva no es estable (`kubectl rollout undo`); (5) **pausar y reanudar** un rollout para aplicar varios cambios a la vez, y (6) usar su estado para detectar un rollout atascado y limpiar ReplicaSets viejos.

**c) Precio del plano de control: EKS, AKS y OKE.** La premisa de la pregunta está parcialmente desactualizada. Precios verificados hoy en la documentación oficial: **EKS** cobra $0.10 USD por clúster por hora en soporte estándar de versiones de Kubernetes y $0.60 USD por hora en soporte extendido (Amazon Web Services, s.f.-b); con un mes de 730 h eso da unos $73 USD/mes (los $72 del manual salen de un mes de 720 h). **AKS** tiene tres niveles: *Free*, con gestión del clúster sin costo, hasta 1,000 nodos, recomendado para menos de 10 nodos y sin SLA respaldado financieramente; *Standard*, con SLA de 99.95 % del API server (99.9 % sin zonas de disponibilidad) y hasta 5,000 nodos, y *Premium*, que añade soporte LTS de 24 meses (Microsoft, 2026a). La guía oficial de Azure para usuarios de EKS fija el nivel Standard en $0.10 USD por clúster por hora (Microsoft, 2026b); el precio del nivel Premium no pude verificarlo en una fuente oficial, porque la página de precios de Azure lo muestra vacío para consulta automática. Es decir, AKS es gratis solo en el nivel sin SLA y con menos réplicas del plano de control, pensado para desarrollo; para producción cuesta lo mismo que EKS. Microsoft puede regalar el nivel Free porque el negocio está en las VMs de los nodos, el almacenamiento y la red que el clúster consume, y usa el plano de control gratuito como gancho de adopción. **Oracle** ofrece en OKE clústeres *Basic* sin cargo por el plano de control (con un objetivo de nivel de servicio, SLO, pero sin SLA financiero, y sin nodos virtuales ni gestión de add-ons) y clústeres *Enhanced* a $0.10 USD por clúster por hora con tope de $74.40 USD al mes y SLA (Oracle, s.f.-c; Oracle, s.f.-d). Esa es la alternativa «totalmente gratuita» en el plano de control, aunque los nodos de trabajo se cobran aparte a la tarifa normal de cómputo de OCI.

---

## Actividad 4. Análisis comparativo

### Tabla 1. Comparativa de tecnologías de virtualización

| Criterio | VM tradicional | Contenedor | MicroVM | WebAssembly | Unikernel |
| ----- | ----- | ----- | ----- | ----- | ----- |
| **Tiempo de arranque** | Segundos a minutos: arranca firmware, kernel y servicios de un SO completo | Milisegundos a pocos segundos: es un proceso con namespaces y cgroups, sin arranque de kernel | < 125 ms en Firecracker; hasta 150 microVMs por segundo por host (Firecracker, s.f.) | Instanciación en microsegundos según Fastly, que lo reporta para su plataforma con Wasmtime (Fastly, s.f.); es cifra del proveedor, sin metodología publicada | 3 a 40 ms en total con Unikraft, según el monitor de VM; el invitado en sí arranca en ~1 ms (Kuenzer et al., 2021) |
| **Tamaño típico** | GB (SO invitado completo más aplicación) | MB (aplicación y dependencias; menos con multi-stage o distroless) | Imagen de kernel y rootfs de decenas de MB; < 5 MiB de *overhead* de memoria por VM (Firecracker, s.f.) | KB a pocos MB por módulo | ~1 MB de imagen y < 10 MB de RAM para aplicaciones como nginx o Redis (Kuenzer et al., 2021) |
| **Nivel de aislamiento** | Alto: kernel propio y aislamiento por hardware (VT-x/AMD-V) a través del hipervisor | Medio: comparte el kernel del anfitrión; una falla del kernel afecta a todos | Alto: aislamiento por hardware vía KVM, con un VMM mínimo (sin BIOS ni emulación de dispositivos innecesarios) (Agache et al., 2020) | Medio-alto: sandbox por software (memoria lineal aislada y capacidades explícitas de WASI); depende de la corrección del runtime | Alto: cada unikernel es una VM con hardware virtual propio; un solo espacio de direcciones, superficie mínima |
| **Ejemplo de producto** | KVM/Proxmox VE 9, Hyper-V, VMware ESXi 8, Nutanix AHV | Docker, Podman, containerd, CRI-O sobre Kubernetes | AWS Firecracker (Lambda, Fargate), Cloud Hypervisor, Kata Containers | Wasmtime, Spin/SpinKube (CNCF), Fastly Compute, Akamai Functions (ex-Fermyon) | Unikraft, MirageOS |
| **Caso de uso ideal** | Aplicaciones *legacy* y monolíticas, SO distintos (Windows/Linux), bases de datos, VDI | Microservicios web, CI/CD, aplicaciones *cloud native* orquestadas | Serverless y contenedores multiinquilino con código no confiable (FaaS, sandboxes para agentes de IA) | Funciones en el *edge*, *plugins* y extensiones, serverless de muy baja latencia | Funciones de red y *appliances* especializados, servicios de una sola aplicación con arranque instantáneo |
| **Madurez (1-5)** | 5: décadas en producción | 5: estándar de facto; 80 % de las organizaciones usa Kubernetes en producción (Cloud Native Computing Foundation [CNCF], 2025) | 4: en producción masiva en AWS, ecosistema reducido fuera de los hiperescaladores | 3: WASI 0.3 se ratificó como estable en junio de 2026, pero su soporte en los toolchains de los lenguajes sigue en desarrollo (Hayes y Wuyts, 2026) | 2: resultados académicos sólidos, adopción comercial de nicho |

La calificación de madurez es mía y combina adopción en producción, estabilidad de estándares y tamaño del ecosistema.

### Tabla 2. Impacto Broadcom-VMware

| Pregunta | Respuesta investigada |
| ----- | ----- |
| ¿Cuánto pagó Broadcom por VMware? | La operación se cerró el 22 de noviembre de 2023 y se reportó como una adquisición de **$69 mil millones USD** (Hari, 2023). La cifra anunciada en mayo de 2022 era de $61 mil millones en efectivo y acciones más la asunción de deuda, por eso hay medios que citan $61 mil millones. |
| ¿Qué porcentaje promedio de incremento en precio reportan los clientes? | **No encontré una fuente que respalde el «150 % promedio».** Los datos verificables son: una encuesta de CloudBolt (enero de 2026, 302 tomadores de decisiones de TI en Norteamérica) en la que el 59 % reportó aumentos de 25 % a 49 %, solo el 14 % aumentos mayores a 100 % y casos aislados de 350 % a 700 % (Förster, 2026); la asociación europea CISPE reportó a la Comisión Europea aumentos de 800 % a 1,500 % para algunos de sus miembros (Robinson, 2025a), y la agencia neerlandesa Rijkswaterstaat rechazó un esquema que le subía el costo cerca de 85 % (Robinson, 2025b). La mediana real parece estar en decenas de por ciento, con una minoría que paga varias veces más. |
| ¿Qué alternativa open-source ganó 56 de 57 benchmarks contra ESXi? | **Proxmox VE.** El dato viene de una nota técnica de Blockbridge (proveedor de almacenamiento) que comparó Proxmox VE 7.2 contra ESXi 7.0 Update 3c con 32 VMs sobre NVMe/TCP: Proxmox ganó 56 de 57 pruebas de IOPS, con 48.9 % más IOPS y 32.6 % menos latencia en promedio a profundidad de cola 128, y 12.8 GB/s contra 9.3 GB/s de ancho de banda pico (Blockbridge, s.f.). Matices: solo mide almacenamiento (no CPU ni red), usa versiones de 2022 y la hizo un proveedor con interés en la plataforma. |
| ¿Qué predicción hizo Gartner sobre la pérdida de carga de trabajo de VMware? | En septiembre de 2025, Julia Palmer (VP de investigación de Gartner) estimó que **35 % de las cargas que hoy corren en VMware estarán en otra plataforma para 2028**, y advirtió que una migración completa tomaría tres años o más (Sharwood, 2025). Solo pude consultar la nota de prensa; el documento de Gartner es de pago. Tampoco encontré respaldo para el «crecimiento de 340 % en evaluaciones de Proxmox según Gartner» del marco teórico. |
| ¿Qué país/agencia demandó exitosamente a Broadcom por aumentos excesivos? | **Ningún país ganó una demanda contra Broadcom por los aumentos de precio en sí.** El caso más cercano es la agencia neerlandesa **Rijkswaterstaat** (Ministerio de Infraestructura y Gestión del Agua de los Países Bajos): el 27 de junio de 2025 un juez de medidas cautelares (*kort geding*) de La Haya ordenó a Broadcom seguir dándole soporte durante dos años en las condiciones y al precio existentes mientras migra fuera de VMware, con una multa de €250,000 por día hasta €25 millones si no cumple (Rijkswaterstaat, 2025; Robinson, 2025b). Es una resolución provisional, válida solo en los Países Bajos. Otros litigios: AT&T llegó a un acuerdo no revelado con Broadcom (McCarthy, 2024); Tesco demanda por £100 millones en el Reino Unido (Kobie, 2025), y CISPE pidió en julio de 2025 al Tribunal General de la UE anular la aprobación de la compra, sin resolución a la fecha que encontré (CISPE, 2025). |
| Si fuera CTO de una empresa mexicana mediana con 50 VMs en VMware, ¿qué haría? | Una salida gradual, no un cambio de golpe. (1) Inventariar las 50 VMs y clasificarlas por criticidad y por dependencia de VMware (NSX, vSAN, software certificado solo en ESXi). (2) Renovar VMware lo mínimo necesario para no quedarme sin soporte ni parches mientras migro, como hizo Rijkswaterstaat. (3) Montar un piloto de **Proxmox VE 9** (KVM, el mismo núcleo que usan AWS y Google) con tres nodos; incluye un asistente que importa VMs completas desde ESXi (Proxmox Server Solutions, 2025). El costo es predecible: la suscripción va de €370 a €1,100 por socket por año según el nivel de soporte (Proxmox Server Solutions, s.f.), y el software es libre. (4) Migrar primero las VMs no críticas y después las críticas, con plan de regreso. (5) Evaluar mover a la nube las cargas variables o nuevas usando las regiones de Querétaro (AWS, Azure, Google y Oracle) para cumplir residencia de datos, y contenerizar las aplicaciones que se presten. Justificación: a esta escala el ahorro de licencia paga la migración en poco tiempo y se elimina la dependencia de un solo proveedor que ya demostró que puede cambiar precios y condiciones a voluntad. Me quedaría en VMware solo con las cargas cuyo proveedor no certifique otro hipervisor. |

### Preguntas de análisis

**a) ¿Por qué Kubernetes desplazó casi por completo a Docker Swarm?** Razones técnicas: (1) **Extensibilidad**: Kubernetes expone una API declarativa que se extiende con *Custom Resource Definitions* y operadores, y así se volvió la base para bases de datos, mallas de servicio, *pipelines* de ML y hasta VMs (KubeVirt); Swarm tiene un modelo cerrado de servicios y *stacks*. (2) **Modelo de control más rico**: Pods, Deployments, StatefulSets, DaemonSets, Jobs, autoscaling horizontal y vertical, *probes*, afinidades, *taints* y cuotas, que cubren cargas con estado y por lotes que en Swarm se resolvían a mano. (3) **Interfaces estándar desacopladas**: CRI para el runtime, CNI para la red y CSI para el almacenamiento, que permiten cambiar cada pieza; por eso Kubernetes pudo prescindir de Docker como runtime y adoptar containerd o CRI-O, y hoy asigna GPUs y otros dispositivos con Dynamic Resource Allocation, que llegó a GA en la v1.34 (Kubernetes, 2025). Razones de ecosistema: (1) **Gobernanza neutral**: Google lo donó a la CNCF, y AWS, Microsoft, Red Hat y los demás competidores pudieron invertir sin depender de una startup rival; los tres grandes ofrecen Kubernetes gestionado (EKS, AKS, GKE) y ninguno ofreció Swarm gestionado. (2) **Efecto de red y mercado laboral**: certificaciones, Helm, herramientas y miles de proyectos CNCF; según la encuesta CNCF 2024, el 80 % de las organizaciones lo usa en producción (CNCF, 2025). El golpe final fue empresarial: en noviembre de 2019 Docker vendió su negocio empresarial a Mirantis, que declaró a Kubernetes su orquestador principal y en ese momento solo comprometió dos años de soporte a Swarm (Mirantis, 2019). Swarm no ha muerto: Mirantis extendió su soporte dentro de MKE 3 hasta al menos 2030 (Illing, 2025), y sigue siendo razonable para despliegues pequeños, pero es un nicho.

**b) Solomon Hykes y WebAssembly.** En 2019 Hykes escribió que si WASM+WASI hubieran existido en 2008 no habría hecho falta crear Docker (citado en Fernandez, 2023). Creo que lo dijo porque Docker resolvió en realidad un problema de **portabilidad y empaquetado** («funciona en mi máquina») usando la herramienta disponible en 2008: aislar procesos Linux con namespaces y cgroups. Esa solución hereda limitaciones: las imágenes dependen de la arquitectura (amd64 o arm64) y del kernel Linux, pesan MB o GB y el aislamiento descansa en un kernel compartido. Wasm ataca el mismo problema desde abajo: un binario independiente de arquitectura y SO, de KB, que arranca en microsegundos, con un sandbox donde por defecto no hay acceso a nada y cada capacidad (archivos, red) se concede de forma explícita por WASI. No creo que Wasm reemplace a los contenedores, al menos en los próximos años, por tres razones. Primero, la madurez: WASI 0.2 salió apenas a finales de enero de 2024 y WASI 0.3, con asincronía nativa, se ratificó en junio de 2026, y su soporte en los toolchains de los lenguajes todavía está en desarrollo (WASI.dev, s.f.; Hayes y Wuyts, 2026); hilos, sockets y acceso a GPU siguen limitados frente a lo que ofrece un proceso Linux. Segundo, la base instalada: millones de imágenes OCI, bases de datos y software *legacy* que no se van a recompilar. Tercero, la tendencia real es la **convergencia**: Docker añadió soporte experimental para Wasm en 2023 (Fernandez, 2023), y SpinKube ejecuta aplicaciones Spin como cargas de Kubernetes; Fermyon donó Spin y SpinKube a la CNCF y luego Akamai la compró en diciembre de 2025 para llevar funciones Wasm a su red *edge* (Akamai, 2025). Mi conclusión es que Wasm se quedará con las funciones *serverless*, el *edge* y los *plugins*, donde el arranque en microsegundos y la densidad pesan más, y que los contenedores seguirán siendo el formato general de despliegue, con Kubernetes orquestando a ambos.

**c) Confidential computing en la era de la IA generativa.** El cifrado tradicional protege los datos en reposo (disco) y en tránsito (TLS), pero para procesarlos hay que descifrarlos en memoria, donde quedan expuestos al hipervisor, al sistema operativo anfitrión y a los administradores del proveedor de nube. El *confidential computing* protege los **datos en uso** con un *Trusted Execution Environment* (TEE) por hardware: el procesador cifra la memoria de la VM con llaves que ni el hipervisor conoce y ofrece **atestación remota**, una prueba firmada por el hardware de qué código corre dentro, que el cliente verifica antes de enviar sus datos. Tecnologías de hardware: **AMD SEV-SNP** e **Intel TDX** para VMs completas, y el modo confidencial de las GPU **NVIDIA H100**, que extiende la protección a la memoria de la GPU. Es relevante para la IA generativa por dos lados: las empresas quieren usar modelos con datos sensibles (expedientes médicos, información financiera, código propietario) en GPUs de un tercero sin que este pueda verlos, y los dueños de los modelos quieren proteger los pesos, que valen millones, al desplegarlos en infraestructura ajena. Servicios que lo ofrecen: **Azure** tiene disponibles desde septiembre de 2024 las VMs confidenciales NCC H100 v5, que combinan AMD SEV-SNP con GPUs H100 y fueron la primera oferta de cómputo confidencial con H100 en la nube (Su, 2024; Microsoft, s.f.-b); **Google Cloud** ofrece Confidential VM con Intel TDX, AMD SEV y SEV-SNP, y su tipo `a3-highgpu-1g` con H100 sobre Intel TDX está en disponibilidad general desde el 31 de julio de 2025 (Google Cloud, s.f.-a, s.f.-b); **AWS** sigue un enfoque distinto basado en el propio Nitro System y en Nitro Enclaves. Para un país como México, donde las empresas reguladas dudan en mandar datos personales a la nube, esta tecnología puede ser el argumento técnico que destrabe proyectos de IA que hoy se quedan en servidores propios.

---

## Actividad 5. Ensayo integrador

### El futuro de la virtualización: de las máquinas virtuales a los microsegundos

Cuando creé mi primera máquina virtual en VirtualBox para esta práctica, tardó unos 40 segundos en arrancar Ubuntu Server. Ese mismo día, `docker run` levantó un nginx casi al instante. Esa diferencia resume medio siglo de historia: cada generación de virtualización quita una capa de lo que hay que arrancar y empaquetar, y con eso cambia lo que se puede construir encima. En este ensayo reviso esa evolución, el sacudón que provocó Broadcom al comprar VMware, lo que espero que domine en los próximos cinco años y lo que todo esto significa para México y para quienes egresamos del IPN.

#### Un patrón de abstracción progresiva

La virtualización nació en los mainframes de IBM: CP-67 llegó a los usuarios del System/360 Model 67 en 1968 y VM/370 se anunció en agosto de 1972 (IBM, s.f.), para repartir una máquina carísima entre muchos usuarios, cada uno con la ilusión de tener su propio equipo. Con los servidores x86 baratos de los noventa y dos mil, el problema cambió: sobraban máquinas subutilizadas, y los hipervisores como VMware ESX, Xen y después KVM las consolidaron en VMs que virtualizan el hardware completo. La nube pública se construyó sobre esa idea: AWS arrancó con Xen y desde 2017 usa su Nitro System, un hipervisor mínimo basado en KVM que descarga red y almacenamiento a tarjetas dedicadas (Amazon Web Services, s.f.-a).

Los contenedores dieron el siguiente paso: ya no virtualizan el hardware sino el sistema operativo, de modo que la unidad de despliegue pasó de gigabytes a megabytes y de minutos a milisegundos. Docker los hizo fáciles y Kubernetes los hizo gobernables; según la CNCF, el 80 % de las organizaciones encuestadas en 2024 ya usaba Kubernetes en producción, frente a 66 % en 2023 (Cloud Native Computing Foundation [CNCF], 2025). Pero compartir el kernel debilita el aislamiento, y para ejecutar código de miles de clientes desconocidos eso no basta. Las microVMs como Firecracker recuperan el aislamiento por hardware con un monitor mínimo: arrancan en menos de 125 ms con menos de 5 MiB de *overhead* (Firecracker, s.f.), y sostienen Lambda y Fargate (Agache et al., 2020). WebAssembly va un paso más allá: ni siquiera virtualiza un sistema operativo, sino una máquina abstracta, con módulos de kilobytes que se instancian en microsegundos (Fastly, s.f.).

El patrón es claro: cada capa abstrae más, pesa menos y arranca más rápido, a cambio de menos generalidad. Por eso las capas no se sustituyen, se apilan: hoy un contenedor corre dentro de una microVM que corre en un servidor con hipervisor.

#### Broadcom: el empujón que el open source necesitaba

En noviembre de 2023 Broadcom cerró la compra de VMware por unos 69 mil millones de dólares (Hari, 2023). Su estrategia fue clara: pasó a vender solo suscripciones, concentró el portafolio en unas cuantas ofertas encabezadas por VMware Cloud Foundation y vSphere Foundation (Shenoy, 2024), y renegoció contratos con aumentos que generaron demandas y quejas regulatorias. Investigué el «150 % de aumento promedio» que suele citarse y no encontré quién lo respalde. Lo que sí está documentado es más matizado: en una encuesta de CloudBolt de enero de 2026, la mayoría (59 %) reportó aumentos de 25 % a 49 % y solo el 14 % más de 100 % (Förster, 2026), mientras que proveedores europeos denunciaron alzas de 800 % a 1,500 % (Robinson, 2025a). El caso más claro de respuesta institucional fue el de Rijkswaterstaat, la agencia neerlandesa de infraestructura, que ante un aumento de 85 % obtuvo en junio de 2025 una orden judicial para que Broadcom le siguiera dando soporte dos años mientras migra (Rijkswaterstaat, 2025).

El efecto de fondo fue romper la inercia. Gartner estima que 35 % de las cargas que hoy corren en VMware estarán en otra plataforma para 2028 (Sharwood, 2025). Proxmox VE, basado en KVM, fue el gran beneficiado: su versión 9.0 (agosto de 2025) trae un asistente para importar VMs desde ESXi (Proxmox Server Solutions, 2025), y su suscripción cuesta entre 370 y 1,100 euros por socket al año (Proxmox Server Solutions, s.f.). Paradójicamente, Broadcom hizo lo que años de argumentos técnicos no lograron: que las empresas consideraran en serio el hipervisor que ya usaban AWS y Google.

#### Lo que creo que dominará en cinco años

**Aplicaciones web.** Contenedores sobre Kubernetes seguirán siendo el estándar, cada vez más en modalidades gestionadas o *serverless* donde el contenedor corre dentro de una microVM sin que el desarrollador lo note. Wasm ganará terreno en funciones del *edge* y en extensiones, no en el núcleo de las aplicaciones: WASI 0.3 apenas se ratificó en junio de 2026 y su soporte en los lenguajes sigue en desarrollo (Hayes y Wuyts, 2026).

**IA y ML.** Dominarán contenedores en Kubernetes con GPUs particionadas y compartidas: NVIDIA MIG divide una GPU en hasta siete instancias aisladas (NVIDIA, s.f.) y Kubernetes ya asigna dispositivos con Dynamic Resource Allocation, estable desde la v1.34 (Kubernetes, 2025). La pieza que crecerá más es el cómputo confidencial: VMs con Intel TDX o AMD SEV-SNP y GPUs H100 en modo confidencial, ya disponibles en Azure y Google Cloud (Su, 2024; Google Cloud, s.f.), para entrenar o inferir con datos sensibles en hardware ajeno.

**IoT y edge.** Aquí veo el mejor terreno para Wasm, por su tamaño, su portabilidad entre arquitecturas y su arranque instantáneo, junto a distribuciones ligeras de Kubernetes como k3s. La compra de Fermyon por Akamai en diciembre de 2025 para ofrecer funciones Wasm en su red es una apuesta explícita en esa dirección (Akamai, 2025).

**Aplicaciones legacy.** Seguirán en VMs, pero en hipervisores basados en KVM (Proxmox Server Solutions, Nutanix, OpenShift Virtualization) o migradas a la nube, porque reescribir un ERP de veinte años no tiene caso. Las VMs no desaparecen; dejan de ser el centro.

#### México y quienes egresamos del IPN

Por primera vez, esta infraestructura está físicamente cerca. Oracle abrió en 2022 la primera región de un hiperscalador en México, en Querétaro, y una segunda en Monterrey en 2023 (Oracle, 2022, 2023); Microsoft abrió México Central en Querétaro en mayo de 2024 (Microsoft, 2024); Google abrió su región de Querétaro en diciembre de 2024 (Lopez y Velazquez, 2024), y AWS lanzó su región México (Central) en enero de 2025 con un compromiso de inversión de 5 mil millones de dólares en quince años (Wiggers, 2025). Para bancos, gobierno y salud, que tienen requisitos de residencia de datos, esto elimina el principal pretexto para no migrar, y para las empresas medianas con VMware llega justo cuando Broadcom las obliga a replantear su plataforma.

No encontré estadísticas públicas confiables sobre cuántas empresas mexicanas están migrando de VMware, lo cual ya dice algo: hay una oportunidad para estudiarlo. Para quienes egresamos del IPN, la lección práctica es que no basta con saber usar una herramienta. Lo que pesa es entender las capas, para elegir entre una VM, un contenedor, una microVM o un módulo Wasm según el problema, y para dirigir migraciones como las que provocó Broadcom. Las empresas mexicanas van a necesitar ingenieros que sepan operar KVM y Kubernetes, migrar cargas sin interrumpir el negocio y diseñar con cómputo confidencial cuando los datos lo exijan.

---

*Conteo de palabras: 1,183 (cuerpo y subtítulos, sin el título; contado con `wc -w`). Sin las citas entre paréntesis ni los subtítulos: 1,109.*

---

## Conclusiones

Ejecutar las tres capas en la misma máquina me dejó clara la escala de la virtualización. Una imagen distroless de 13.5 MB contra una de 477 MB con el mismo programa resume por qué la nube empaqueta cada vez menos. Kubernetes repuso un pod borrado en menos de 3 segundos y cambió de versión sin cortar el servicio; eso es lo que el proyecto integrador aprovecha en GKE. También vi un costo práctico: el `docker system prune -a` del manual habría borrado imágenes de otro proyecto, y por eso etiqueté todo lo de la práctica para limpiar solo eso. Con VirtualBox vi el otro extremo: una VM de 2 GB arranca en unos 40 segundos, un snapshot con la VM apagada se toma en menos de un segundo, pero uno en vivo se atoró guardando la RAM, y la memoria solo se puede cambiar con la VM apagada. Exportarla a OVA produjo un archivo de 2.8 GB que cualquier hipervisor compatible con OVF puede importar.

## Referencias

Agache, A., Brooker, M., Iordache, A., Liguori, A., Neugebauer, R., Piwonka, P., & Popa, D.-M. (2020). Firecracker: Lightweight virtualization for serverless applications. En *17th USENIX Symposium on Networked Systems Design and Implementation (NSDI 20)* (pp. 419–434). USENIX Association. Consultado el 15 de diciembre de 2026, de https://www.usenix.org/conference/nsdi20/presentation/agache

Akamai Technologies. (2025, 1 de diciembre). *Akamai Technologies announces acquisition of function-as-a-service company Fermyon* [Comunicado de prensa]. Consultado el 15 de diciembre de 2026, de https://www.akamai.com/newsroom/press-release/akamai-announces-acquisition-of-function-as-a-service-company-fermyon

Amazon Web Services. (s.f.-a). *The Nitro System journey*. En *The security design of the AWS Nitro System* [Documento técnico]. Consultado el 15 de diciembre de 2026, de https://docs.aws.amazon.com/whitepapers/latest/security-design-of-aws-nitro-system/the-nitro-system-journey.html

Amazon Web Services. (s.f.-b). *Amazon EKS pricing*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/eks/pricing/

Blockbridge Networks. (s.f.). *Proxmox vs. VMware ESXi: Performance comparison using NVMe/TCP* [Nota técnica]. Consultado el 15 de diciembre de 2026, de https://kb.blockbridge.com/technote/proxmox-vs-vmware-nvmetcp/

CISPE. (2025, 24 de julio). *CISPE takes European Commission to court to annul approval of Broadcom's acquisition of VMware* [Comunicado de prensa]. Consultado el 15 de diciembre de 2026, de https://www.cispe.cloud/?p=24784

Cloud Native Computing Foundation. (2025, 1 de abril). *CNCF research reveals how cloud native technology is reshaping global business and innovation* [Comunicado de prensa]. Consultado el 15 de diciembre de 2026, de https://www.cncf.io/announcements/2025/04/01/cncf-research-reveals-how-cloud-native-technology-is-reshaping-global-business-and-innovation/

Docker Inc. (s.f.-a). *Docker Engine security*. Docker Docs. Consultado el 15 de diciembre de 2026, de https://docs.docker.com/engine/security/

Docker Inc. (s.f.-b). *Rootless mode*. Docker Docs. Consultado el 15 de diciembre de 2026, de https://docs.docker.com/engine/security/rootless/

Docker Inc. (s.f.-c). *Linux post-installation steps for Docker Engine*. Docker Docs. Consultado el 15 de diciembre de 2026, de https://docs.docker.com/engine/install/linux-postinstall/

Docker Inc. (s.f.-d). *Networking in Compose*. Docker Docs. Consultado el 15 de diciembre de 2026, de https://docs.docker.com/compose/how-tos/networking/

Fastly. (s.f.). *Fastly Compute* [Hoja de datos]. Consultado el 15 de diciembre de 2026, de https://www.fastly.com/resources/datasheets/fastly-compute

Fernandez, T. (2023, 30 de noviembre). *WebAssembly and Docker: Lightweight containers*. Semaphore. Consultado el 15 de diciembre de 2026, de https://semaphore.io/blog/docker-wasm

Firecracker. (s.f.). *Firecracker: Secure and fast microVMs for serverless computing*. Consultado el 15 de diciembre de 2026, de https://firecracker-microvm.github.io/

Förster, M. (2026, 27 de febrero). *Two years after Broadcom acquisition: VMware exodus fails to materialize*. heise online. Consultado el 15 de diciembre de 2026, de https://heise.de/-11193449

Google Cloud. (s.f.-a). *Supported configurations | Confidential VM*. Google Cloud Documentation. Consultado el 15 de diciembre de 2026, de https://docs.cloud.google.com/confidential-computing/confidential-vm/docs/supported-configurations

Google Cloud. (s.f.-b). *Confidential VM release notes*. Google Cloud Documentation. Consultado el 15 de diciembre de 2026, de https://docs.cloud.google.com/confidential-computing/confidential-vm/docs/release-notes

GoogleContainerTools. (s.f.). *Distroless container images* [Repositorio de GitHub]. Consultado el 15 de diciembre de 2026, de https://github.com/GoogleContainerTools/distroless

Hari, G. (2023, 23 de noviembre). *Broadcom completes $69 billion acquisition of VMware*. Investing.com. Consultado el 15 de diciembre de 2026, de https://investing.com/news/stock-market-news/broadcom-completes-69-billion-acquisition-of-vmware-93CH-3242122

Hayes, B., & Wuyts, Y. (2026, 11 de junio). *WASI 0.3 launched*. Bytecode Alliance. Consultado el 15 de diciembre de 2026, de https://bytecodealliance.org/articles/WASI-0.3

Honig, A., & Porter, N. (2017, 25 de enero). *7 ways we harden our KVM hypervisor at Google Cloud: Security in plaintext*. Google Cloud Blog. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/blog/products/gcp/7-ways-we-harden-our-kvm-hypervisor-at-google-cloud-security-in-plaintext

IBM. (s.f.). *z/VM history: Timeline*. Consultado el 15 de diciembre de 2026, de https://www.vm.ibm.com/history/timeline.html

Illing, R. (2025, 1 de julio). *Mirantis commits to long-term support for Swarm*. Mirantis. Consultado el 15 de diciembre de 2026, de https://www.mirantis.com/blog/mirantis-guarantees-long-term-support-for-swarm/

Kobie, N. (2025, 9 de septiembre). *Tesco is taking Broadcom to court – here's why*. ITPro. Consultado el 15 de diciembre de 2026, de https://www.itpro.com/business/tesco-is-taking-broadcom-to-court-heres-why

Kubernetes. (2025, 1 de septiembre). *Kubernetes v1.34: DRA has graduated to GA*. Kubernetes Blog. Consultado el 15 de diciembre de 2026, de https://kubernetes.io/blog/2025/09/01/kubernetes-v1-34-dra-updates/

Kubernetes. (s.f.-a). *Pods*. Kubernetes Documentation. Consultado el 15 de diciembre de 2026, de https://kubernetes.io/docs/concepts/workloads/pods/

Kubernetes. (s.f.-b). *Deployments*. Kubernetes Documentation. Consultado el 15 de diciembre de 2026, de https://kubernetes.io/docs/concepts/workloads/controllers/deployment/

Kuenzer, S., Bădoiu, V.-A., Lefeuvre, H., Santhanam, S., Jung, A., Gain, G., Soldani, C., Lupu, C., Teodorescu, Ş., Răducanu, C., Banu, C., Mathy, L., Deaconescu, R., Raiciu, C., & Huici, F. (2021). Unikraft: Fast, specialized unikernels the easy way. En *Proceedings of the Sixteenth European Conference on Computer Systems (EuroSys '21)* (pp. 376–394). ACM. https://doi.org/10.1145/3447786.3456248 (consultado el 15 de diciembre de 2026 en https://arxiv.org/abs/2104.12721)

Lopez, E., & Velazquez, J. (2024, 4 de diciembre). *¡Hola Mexico! Google Cloud region in Querétaro now open*. Google Cloud Blog. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/blog/products/infrastructure/google-cloud-announces-41st-cloud-region-in-mexico

McCarthy, T. (2024, 16 de diciembre). *Broadcom, AT&T settle lawsuit over VMware support*. TechTarget. Consultado el 15 de diciembre de 2026, de https://www.techtarget.com/news/Broadcom-ATT-settle-lawsuit-over-VMware-support/858291/

Microsoft. (2024, 7 de mayo). *Microsoft anuncia el inicio de operaciones de la primera región de centros de datos de nube a hiper escala en México* [Comunicado de prensa]. Consultado el 15 de diciembre de 2026, de https://news.microsoft.com/source/latam/company-news-es/microsoft-anuncia-el-inicio-de-operaciones-de-la-primera-region-de-centros-de-datos-de-nube-a-hiper-escala-en-mexico/

Microsoft. (2026a, 20 de octubre). *Azure Kubernetes Service (AKS) Free, Standard, and Premium pricing tiers*. Microsoft Learn. Consultado el 15 de diciembre de 2026, de https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers

Microsoft. (2026b, 2 de noviembre). *Cost management for Kubernetes*. Azure Architecture Center. Consultado el 15 de diciembre de 2026, de https://learn.microsoft.com/en-us/azure/architecture/aws-professional/eks-to-aks/cost-management

Microsoft. (s.f.-a). *Hypervisor security on the Azure fleet*. Microsoft Learn. Consultado el 15 de diciembre de 2026, de https://learn.microsoft.com/en-us/azure/security/fundamentals/hypervisor

Microsoft. (s.f.-b). *NCCadsH100v5 sizes series*. Microsoft Learn. Consultado el 15 de diciembre de 2026, de https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/nccadsh100v5-series

Mirantis. (2019, 13 de noviembre). *Mirantis acquires Docker Enterprise platform business* [Comunicado de prensa]. Consultado el 15 de diciembre de 2026, de https://www.mirantis.com/company/press-center/company-news/mirantis-acquires-docker-enterprise/

NVIDIA. (s.f.). *NVIDIA Multi-Instance GPU*. Consultado el 15 de diciembre de 2026, de https://www.nvidia.com/en-us/technologies/multi-instance-gpu/

Oracle. (2022, 30 de junio). *Oracle becomes first hyperscaler to open a cloud region in Mexico* [Comunicado de prensa]. Consultado el 15 de diciembre de 2026, de https://www.oracle.com/news/announcement/oracle-becomes-first-hyperscaler-to-open-a-cloud-region-in-mexico-2022-06-30

Oracle. (2023, 26 de septiembre). *Oracle partners with TELMEX-Triara to become the only hyperscaler with two cloud regions in Mexico* [Comunicado de prensa]. Consultado el 15 de diciembre de 2026, de https://www.oracle.com/news/announcement/oracle-partners-with-telmex-triara-to-become-the-only-hyperscaler-with-two-cloud-regions-in-mexico-2023-09-26

Oracle. (s.f.-a). *Virtual networking*. Oracle VirtualBox User Manual. Consultado el 15 de diciembre de 2026, de https://www.virtualbox.org/manual/topics/networkingdetails.html

Oracle. (s.f.-b). *Virtual storage*. Oracle VirtualBox User Manual. Consultado el 15 de diciembre de 2026, de https://www.virtualbox.org/manual/topics/storage.html

Oracle. (s.f.-c). *Kubernetes Engine pricing*. Consultado el 15 de diciembre de 2026, de https://www.oracle.com/cloud/cloud-native/kubernetes-engine/pricing/

Oracle. (s.f.-d). *Comparing enhanced clusters with basic clusters*. Oracle Cloud Infrastructure Documentation. Consultado el 15 de diciembre de 2026, de https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengcomparingenhancedwithbasicclusters_topic.htm

Oracle. (s.f.-e). *Working with virtual machines* (secciones «Snapshots» y «Importing and exporting virtual machines»). Oracle VirtualBox User Manual. Consultado el 15 de diciembre de 2026, de https://www.virtualbox.org/manual/topics/working-with-vms.html

Oracle. (s.f.-f). *Guest Additions* (sección «Memory ballooning»). Oracle VirtualBox User Manual. Consultado el 15 de diciembre de 2026, de https://www.virtualbox.org/manual/topics/guestadditions.html

Oracle. (s.f.-g). *Advanced topics* (sección «CPU hot-plugging»). Oracle VirtualBox User Manual. Consultado el 15 de diciembre de 2026, de https://www.virtualbox.org/manual/topics/AdvancedTopics.html

Podman. (s.f.). *podman(1)*. Podman Documentation. Consultado el 15 de diciembre de 2026, de https://docs.podman.io/en/latest/markdown/podman.1.html

Proxmox Server Solutions. (2025, 5 de agosto). *Proxmox Virtual Environment 9.0* [Comunicado de prensa]. Consultado el 15 de diciembre de 2026, de https://www.proxmox.com/en/about/company-details/press-releases/proxmox-virtual-environment-9-0

Proxmox Server Solutions. (s.f.). *Proxmox Virtual Environment: Pricing*. Consultado el 15 de diciembre de 2026, de https://www.proxmox.com/en/products/proxmox-virtual-environment/pricing

Rijkswaterstaat. (2025, 3 de julio). *Rijkswaterstaat wint kort geding tegen Broadcom over voortzetting van support*. Consultado el 15 de diciembre de 2026, de https://www.rijkswaterstaat.nl/nieuws/archief/2025/07/rijkswaterstaat-wint-kort-geding-tegen-broadcom-over-voortzetting-van-support

Robinson, D. (2025a, 22 de mayo). *VMware price hikes? Between 800 and 1,500%, claim Euro customers*. The Register. Consultado el 15 de diciembre de 2026, de https://www.theregister.com/2025/05/22/euro_cloud_body_ecco_says_broadcom_licensing_unfair

Robinson, D. (2025b, 30 de junio). *VMware must support crucial Dutch govt agency as it migrates off the platform, judge rules*. The Register. Consultado el 15 de diciembre de 2026, de https://www.theregister.com/2025/06/30/dutch_agency_wins_right_to/

Sharwood, S. (2025, 11 de septiembre). *VMware to lose 35 percent of workloads in three years – some to its friends at 'proper clouds'*. The Register. Consultado el 15 de diciembre de 2026, de https://www.theregister.com/2025/09/11/gartner_vmware_migration_advice/

Shenoy, P. (2024, 14 de febrero). *VMware: Business simplification, portfolio innovation and ecosystem standardization*. Broadcom. Consultado el 15 de diciembre de 2026, de https://www.broadcom.com/blog/vmware-by-broadcom-business-simplification

Su, C. (2024, 24 de septiembre). *Now in general availability: NVIDIA H100 GPUs in Microsoft Azure confidential virtual machines*. NVIDIA Blog. Consultado el 15 de diciembre de 2026, de https://blogs.nvidia.com/blog/azure-confidential-vm-h100-general-availability

WASI.dev. (s.f.). *Releases*. Consultado el 15 de diciembre de 2026, de https://wasi.dev/releases

Wiggers, K. (2025, 14 de enero). *AWS pledges to spend $5B in Mexico, launches new Mexico server region*. TechCrunch. Consultado el 15 de diciembre de 2026, de https://techcrunch.com/2025/01/14/aws-pledges-to-spend-5b-in-mexico-launches-new-mexico-server-region/

## Uso de IA

| Herramienta | Para qué |
|---|---|
| Claude | Consulta e investigación sobre las herramientas y servicios usados . |
