# Práctica 3 — Modelos de servicio y modelos de despliegue en la nube

**Sistemas Distribuidos · 7CV1 · Semestre 27/1 · ESCOM-IPN**
**Alumno:** Hernández Vargas Uriel Yair (`3nd3r-64`) · **Fecha:** 14 de diciembre de 2026

> **Estado.** Actividades 1, 2 y 5 completas. Las actividades 3 (capturas de las consolas) y 4
> (crear y eliminar un recurso) requieren sesión iniciada en las cuentas de nube y están
> marcadas como PENDIENTE con la lista exacta de capturas que faltan. El enunciado pide
> entregar en PDF: este archivo se exporta a PDF cuando estén las capturas.

---

## Actividad 1. Modelos de servicio

### 1.1 Los ocho modelos

| Modelo | Definición | Mejor caso de uso | Limitación |
|---|---|---|---|
| IaaS | Máquinas virtuales, discos y redes bajo demanda | Software que exige control del sistema operativo (un sistema heredado, una base con ajustes propios) | Parches, escalado y alta disponibilidad son trabajo tuyo |
| CaaS | Kubernetes gestionado: el proveedor opera el plano de control | Microservicios con varias réplicas, como el proyecto del equipo | Curva de aprendizaje alta; los nodos se pagan aunque no haya tráfico |
| PaaS | Plataforma que ejecuta tu aplicación o contenedor sin que veas servidores | Una API web con tráfico variable y equipo pequeño | Menos control; dependencia de la plataforma |
| FaaS | Funciones que se ejecutan por evento y se cobran por invocación | Tareas cortas y esporádicas: redimensionar una imagen al subirla | Arranque en frío, límites de duración, difícil de depurar |
| DBaaS | Base de datos con instalación, parches, respaldos y réplicas gestionados | Datos de producción sin administrador de bases de datos | Costo fijo por hora; versiones y extensiones limitadas |
| AIaaS | Modelos de IA por API o plataforma gestionada | Agregar resumen o clasificación de texto sin entrenar modelos | Costo por token difícil de prever; los datos salen a un tercero |
| SaaS | Aplicación completa por suscripción | Correo, ofimática, repositorios de código | Casi nula personalización; tus datos viven en el proveedor |
| XaaS | Término paraguas: cualquier capacidad entregada como servicio (seguridad, red, recuperación ante desastres) | Contratar una capacidad especializada en lugar de construirla | No es un modelo técnico, sino comercial |

### 1.2 Mapa conceptual

```mermaid
flowchart LR
    XAAS(["XaaS: todo como servicio — engloba a todos los demás"])
    subgraph ESC["Abstracción creciente: administras menos, controlas menos"]
        direction LR
        IAAS["IaaS<br/>tú: SO, runtime, app, datos"] --> CAAS["CaaS<br/>tú: imágenes y manifiestos"]
        CAAS --> PAAS["PaaS<br/>tú: app y datos"]
        PAAS --> FAAS["FaaS<br/>tú: solo la función"]
        FAAS --> SAAS["SaaS<br/>tú: uso y configuración"]
    end
    DBAAS["DBaaS<br/>PaaS especializado en datos"] -.-> PAAS
    AIAAS["AIaaS<br/>modelo ya entrenado por API:<br/>casi SaaS para desarrolladores"] -.-> SAAS
    IAAS -. "se construyen sobre" .- CAAS
    XAAS --- ESC
    XAAS --- DBAAS
    XAAS --- AIAAS
```

- **Progresión de abstracción:** de IaaS a SaaS el proveedor administra cada vez más capas
  (hardware → sistema operativo → runtime → aplicación) y tú cada vez menos.
- **CaaS** queda entre IaaS y PaaS: ya no instalas el orquestador, pero sigues decidiendo
  nodos, redes y manifiestos.
- **FaaS** está más allá de PaaS: ni siquiera hay un proceso tuyo corriendo de forma permanente.
- **DBaaS** es un PaaS especializado en datos; **AIaaS** se consume como un SaaS para
  desarrolladores (pides un resultado, no administras el modelo).
- **XaaS** no es un peldaño: es el nombre del conjunto.

### 1.3 Tabla comparativa

| Modelo | Tú gestionas | Proveedor gestiona | Ejemplo AWS | Ejemplo Azure | Ejemplo GCP |
|---|---|---|---|---|---|
| IaaS | SO, parches, runtime, aplicación, datos, reglas de red | Hardware, virtualización, red física, energía | EC2 | Virtual Machines | Compute Engine |
| PaaS | Código o contenedor, datos, configuración | SO, runtime, escalado, parches, balanceo | Elastic Beanstalk / App Runner | App Service | App Engine / Cloud Run |
| SaaS | Usuarios, permisos, configuración | Toda la pila, incluida la aplicación | WorkMail / QuickSight | Microsoft 365 | Google Workspace |
| FaaS | El código de la función y sus disparadores | Ejecución, escalado a cero, disponibilidad | Lambda | Functions | Cloud Run functions |
| CaaS | Imágenes, manifiestos, nodos de trabajo | Plano de control de Kubernetes | EKS | AKS | GKE |
| DBaaS | Esquema, consultas, datos, usuarios | Instalación, parches, respaldos, réplicas | RDS / Aurora | Azure SQL Database | Cloud SQL |
| AIaaS | Prompts, datos, uso responsable | Modelo, GPU, inferencia | Bedrock | Azure OpenAI (AI Foundry) | Vertex AI |

En el proyecto del equipo usamos tres: CaaS (GKE) para los microservicios, almacenamiento de
objetos gestionado para las imágenes y, en el diseño inicial, PaaS (Cloud Run) y DBaaS (Cloud SQL).

## Actividad 2. Modelos de despliegue

### 2.1 Fichas

| Modelo | Definición (con mis palabras) | Ventajas | Desventajas | A quién le conviene | Ejemplo real |
|---|---|---|---|---|---|
| Público | Rentas capacidad en centros de datos de un tercero que compartes con otros clientes | Sin inversión inicial, elasticidad, catálogo enorme | Menos control; costo variable; dependencia del proveedor | Startups, proyectos escolares, cargas variables | Nuestro blog en Google Cloud (Querétaro) |
| Privado | Infraestructura tipo nube para una sola organización | Control total, cumplimiento, costo predecible a gran escala | Inversión y personal propios; escalar tarda | Bancos, gobierno, quien ya tiene centro de datos | Una nube OpenStack o Proxmox institucional |
| Híbrido | Privada y pública conectadas y administradas como un conjunto | Lo sensible se queda en casa; picos a la pública | Complejidad de red, identidad y operación | Salud, banca, manufactura con sistemas heredados | Azure Arc, AWS Outposts |
| Multi-cloud | Dos o más nubes públicas a la vez | Evita dependencia; lo mejor de cada una; resiliencia | Se duplican conocimientos, herramientas y costos de salida de datos | Empresas grandes con equipos de plataforma | Terraform desplegando en AWS y Azure |
| Distribuido | Servicios de un proveedor ejecutados en varias ubicaciones (incluso en tu edificio) con gestión central | Baja latencia y residencia de datos con la misma consola | Catálogo reducido; hardware dedicado caro | Empresas con sedes o requisitos locales | Azure Local, AWS Local Zones |
| Edge | Cómputo junto al origen de los datos | Respuesta en milisegundos; funciona con mala conexión | Capacidad limitada; muchos sitios que mantener | Manufactura, vehículos, telecomunicaciones, comercio | AWS Wavelength en redes 5G |
| Soberano | Nube cuyos datos, operación y personal están bajo la ley de un país | Cumplimiento legal, protección frente a leyes extranjeras | Más cara, menos servicios, lanzamientos tardíos | Gobierno, defensa, sectores regulados | AWS European Sovereign Cloud, Bleu (Francia) |
| Comunitario | Nube compartida por organizaciones con una misión común | Costos repartidos; reglas a la medida del gremio | Gobernanza compartida; escala limitada | Universidades, centros de investigación | Nubes académicas de supercómputo |

### 2.2 Preguntas

**a) ¿Por qué una empresa mexicana de salud preferiría nube híbrida?** Porque los expedientes
clínicos son datos personales sensibles según la LFPDPPP y la NOM-024 sobre expediente
electrónico, y el hospital responde por ellos aunque los procese un tercero. Con un modelo
híbrido el expediente y los sistemas que no pueden detenerse (urgencias, laboratorio) se
quedan en infraestructura propia, donde el hospital controla acceso y ubicación, mientras
que lo variable o no sensible (portal de citas, analítica con datos anonimizados, respaldos
cifrados) aprovecha la elasticidad de la nube pública. También pesa lo práctico: muchos
equipos médicos y sistemas heredados no se pueden migrar, y un hospital no puede depender
del enlace a internet para atender a un paciente.

**b) Ventaja y desafío del multi-cloud.** La ventaja es no depender de un solo proveedor: si
sube precios, recorta su capa gratuita (como hizo Oracle en 2026) o sufre una caída regional,
hay alternativa y poder de negociación; además se puede tomar lo mejor de cada uno. El
desafío principal es la complejidad operativa: cada nube tiene su identidad, su red, su
facturación y sus nombres, de modo que el equipo necesita dominar varias plataformas y pagar
el tráfico de datos entre ellas. Para un equipo de tres personas como el nuestro es inviable;
por eso buscamos portabilidad de otra forma, con contenedores y Kubernetes estándar.

**c) Regiones en Querétaro y soberanía de datos.** Que AWS, Azure, Google y Alibaba tengan
región en Querétaro resuelve la **residencia**: los datos pueden guardarse y procesarse en
territorio nacional, con menor latencia. No resuelve por sí solo la **soberanía**: los
operadores son empresas extranjeras sujetas a leyes de su país (por ejemplo, la CLOUD Act de
Estados Unidos puede obligarlas a entregar datos aunque estén en México), y no todos los
servicios existen en la región mexicana, así que una parte del procesamiento puede salir del
país sin que el cliente lo note. Tampoco basta para cumplir la LFPDPPP, porque la ley no
exige una ubicación sino obligaciones del responsable: aviso de privacidad, consentimiento,
medidas de seguridad, contrato con el encargado y control de las transferencias. La región
local facilita cumplir; el cumplimiento sigue siendo de quien trata los datos.

**d) Cuándo conviene el edge.** Cuando la respuesta debe llegar en milisegundos, cuando el
volumen de datos hace caro o lento enviarlo todo, o cuando la conexión no es confiable.
En **manufactura**, una cámara de inspección en la línea debe rechazar una pieza defectuosa
antes de que avance; no puede esperar el viaje de ida y vuelta a un centro de datos. En
**transporte y vehículos conectados**, frenar o esquivar se decide a bordo. Otros casos:
tiendas que deben seguir cobrando sin internet y telecomunicaciones con 5G. La nube central
sigue siendo mejor para entrenar modelos, almacenar históricos y todo lo que no sea urgente.

## Actividad 3. Exploración de proveedores — PENDIENTE

Requiere sesión iniciada en dos proveedores. Capturas por tomar (mínimo 10, anotadas), en
`evidencias/P03/` con el nombre `P03_A3_<proveedor>_<servicio>_3nd3r-64.png`:

| # | Captura | Proveedor 1: Google Cloud | Proveedor 2: _(Azure u Oracle)_ |
|---|---|---|---|
| 1 | Panel de inicio | ☐ | ☐ |
| 2 | IaaS | ☐ Compute Engine | ☐ |
| 3 | PaaS | ☐ App Engine / Cloud Run | ☐ |
| 4 | FaaS | ☐ Cloud Run functions | ☐ |
| 5 | CaaS | ☐ GKE | ☐ |
| 6 | DBaaS | ☐ Cloud SQL | ☐ |
| 7 | AIaaS | ☐ Vertex AI | ☐ |
| 8 | Selector de regiones con México | ☐ northamerica-south1 | ☐ |

Por cada servicio se anota: nombre, modelo, si tiene capa gratuita y para qué lo usaría.

## Actividad 4. Creación de un recurso — PENDIENTE

Opción elegida: _(A: máquina virtual con nginx, o B: función serverless que devuelve JSON)_.
Requiere crear un recurso en la cuenta, comprobar que funciona, capturar al menos 5 pasos y
**eliminarlo** con captura de la eliminación. No se ha hecho: crea recursos con cargo al
crédito y debe hacerlo el titular de la cuenta.

## Actividad 5. Ensayo: el mercado de la nube y lo que significa para México

El mercado de infraestructura en la nube dejó de crecer como una industria madura y volvió a
crecer como una nueva. Según Synergy Research Group, en el tercer trimestre de 2026 el gasto
mundial en servicios de infraestructura en la nube llegó a 167.7 mil millones de dólares en
un solo trimestre, 55 % más que un año antes. El reparto sigue encabezado por tres empresas:
Amazon con 26 %, Microsoft con 19 % y Google con 16 %. Lo interesante es el movimiento: AWS
perdió tres puntos respecto al 29 % de 2025, Microsoft bajó uno y Google ganó tres. El líder
sigue siendo líder, pero ya no crece más rápido que el mercado.

Quien ocupa ese espacio son Oracle y los llamados *neoclouds*, proveedores como CoreWeave que
no ofrecen un catálogo de doscientos servicios sino una sola cosa: GPUs para inteligencia
artificial, disponibles ya. Synergy estima que los servicios de GPU y de plataformas de IA
generativa crecen alrededor de 165 % al año. Ese crecimiento tiene un costo: CoreWeave
proyectó entre 30 y 35 mil millones de dólares de inversión para 2026 y opera con una deuda
muy alta, lo que muestra que el negocio depende de que la demanda de IA no se detenga.

La IA generativa explica casi todo. Entrenar y servir modelos exige centros de datos
completos, con energía y enfriamiento que antes no existían; por eso Microsoft anunció 80 mil
millones de dólares en un solo año fiscal. No es entusiasmo: quien no tenga capacidad
instalada no podrá vender el servicio, y los clientes de IA terminan comprando también
almacenamiento, bases de datos y red. La nube pasó de alquilar servidores a alquilar
capacidad de cómputo para modelos, y el propio catálogo lo refleja con el modelo AIaaS.

Para México el cambio es concreto. En menos de tres años abrieron región en Querétaro Azure
(2024), Google Cloud (2024), AWS (2025) y Alibaba (2025), además de las dos de Oracle. Esto
significa menor latencia para usuarios nacionales, posibilidad de mantener los datos en el
país y, sobre todo, demanda de personas que sepan operar esa infraestructura. En las
prácticas comprobamos el matiz: México cuesta entre 7 y 9 % más que Estados Unidos y no
todos los servicios están disponibles; la IA gestionada, por ejemplo, aún no tiene región
mexicana en Google Cloud.

Como futuro egresado de ISC, veo la oportunidad en tres grupos de competencias. Primero, lo
que no cambia entre proveedores: Linux, redes, contenedores y Kubernetes, que es lo que
usamos en el proyecto integrador. Segundo, infraestructura como código y control de costos:
saber crear y destruir un entorno con Terraform y leer una factura vale tanto como saber
programar. Tercero, seguridad y confiabilidad: permisos mínimos, secretos fuera del código y
objetivos de servicio medibles. Una certificación de entrada en cualquiera de los tres
grandes ayuda a abrir la puerta, pero lo que hará la diferencia es poder explicar por qué se
eligió una arquitectura y cuánto cuesta, que es justo lo que este curso nos obliga a hacer.

*(500 palabras)*

## Conclusiones personales

Antes de esta práctica veía IaaS, PaaS y SaaS como tres cajas separadas. Ahora los entiendo
como una escala de cuánto delego: el proyecto mismo se movió en ella, de un diseño con Cloud
Run y Cloud SQL a uno con Kubernetes, y cada paso cambió qué administramos y cuánto pagamos.
En despliegue, la lección fue distinguir residencia de soberanía: tener el centro de datos
en Querétaro no cambia quién lo opera ni bajo qué leyes.

## Referencias

- Amazon Web Services. (2025). *Now Open — AWS Mexico (Central) Region*. https://aws.amazon.com/blogs/aws/now-open-aws-mexico-central-region/
- CRN Asia. (2026). *Cloud Market Share Q3: Google Cloud Gains As AWS Loses Ground*. https://www.crnasia.com/news-network/2026/cloud-market-share-q3-google-cloud-gains-as-aws-loses-ground-anthropic-and-spacex-crack-into-top-10
- Data Center Dynamics. (2026). *Synergy: Enterprise cloud infrastructure spending jumped 55% YoY in Q3*. https://www.datacenterdynamics.com/en/news/synergy-enterprise-cloud-infrastructure-spending-jumped-55-yoy-in-q3/
- Flexera. (2025). *State of the Cloud Report 2025*. https://flexera.com
- Google Cloud. (2026). *Google Cloud documentation*. https://cloud.google.com/docs
- Mell, P. y Grance, T. (2011). *The NIST Definition of Cloud Computing (SP 800-145)*. NIST. https://doi.org/10.6028/NIST.SP.800-145
- Synergy Research Group. (2026). *Neocloud Market Forecast to Approach $400B by 2031*. https://srgresearch.com/articles/neocloud-market-forecast-to-approach-400b-by-2031-driven-by-surging-ai-infrastructure-demand

## Uso de IA

| Herramienta | Para qué |
|---|---|
| Claude Code (Anthropic) | Buscar las cifras de mercado, redactar el borrador de las actividades 1, 2 y 5 y el mapa conceptual. Debo revisarlo y poder explicarlo; las actividades 3 y 4 las hago yo en mis cuentas. |
