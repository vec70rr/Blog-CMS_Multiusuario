# Práctica 4 — Proveedores de servicio en la nube

| | |
|---|---|
| **Institución** | Instituto Politécnico Nacional · Escuela Superior de Cómputo |
| **Unidad de aprendizaje** | Sistemas Distribuidos · grupo 7CV1 · semestre 27/1 |
| **Equipo** | Hernández Ramírez Lizandro (`vec70rr`) · González Tetuán Héctor David (`Another_Player`) · Hernández Vargas Uriel Yair (`3nd3r-64`) |
| **Proyecto del equipo** | Blog/CMS multiusuario en Google Cloud (GKE, `northamerica-south1`) |
| **Entrega** | Este archivo y su versión PDF `P4_Equipo_7CV1.pdf` (misma carpeta) |

> Capturas en [`evidencias/P04/`](../../evidencias/P04/); cada una lleva abajo una franja roja con su
> anotación. Precios en USD, bajo demanda y consultados en las calculadoras y páginas oficiales.
> El script de latencia está en [`latencia.py`](latencia.py) (solo biblioteca estándar de Python).

---

## Actividad 1: Tabla maestra de equivalencia de servicios

Los precios son de lista, bajo demanda y en USD, consultados el 15 de diciembre de 2026 en las páginas o API oficiales de precios de cada proveedor. Las regiones son AWS `mx-central-1`, Azure `mexicocentral` (ambas en Querétaro) y, para GCP, `us-central1`, porque la página oficial no muestra el precio de `northamerica-south1` sin la calculadora (no verificado para México). OCI tiene un solo precio global por SKU.

| Categoría | AWS | Azure | GCP | OCI | Mejor opción |
|---|---|---|---|---|---|
| **VMs propósito general** (2 vCPU, 8 GB) | **EC2 m7i.large**: 0.10584 USD/h (MX); m6i.large 0.1008 USD/h. Hipervisor Nitro; opción Graviton (Arm) m7g.large a 0.0857 USD/h. | **VM D2s_v5**: 0.106 USD/h (MX). Discos Premium SSD con SLA de 99.9 % en instancia única; red acelerada. | **Compute Engine e2-standard-2**: 0.0670 USD/h (us-central1). Descuento automático por uso sostenido de hasta 30 %; facturación por segundo. | **VM.Standard.E5.Flex** 1 OCPU (= 2 vCPU) + 8 GB: 0.046 USD/h (0.03 OCPU-h + 0.002 GB-h); E4.Flex 0.037 USD/h. CPU y RAM se eligen por separado. | **OCI**: la más barata (≈ 57 % menos que EC2 o Azure en MX) y con región en Querétaro y Monterrey. |
| **Serverless functions** | **Lambda**: 0.21 USD/1 M solicitudes + 0.0000175 USD/GB-s (MX). Gratis 1 M solicitudes y 400 000 GB-s al mes. Facturación por ms. | **Azure Functions** (Consumption): 0.20 USD/1 M + 0.000016 USD/GB-s (MX). Gratis 1 M y 400 000 GB-s. Flex Consumption: 0.40 USD/1 M, con integración a VNet. | **Cloud Run functions**: 0.40 USD/1 M solicitudes. Gratis 2 M solicitudes, 180 000 vCPU-s y 360 000 GiB-s al mes. Escala a cero. | **OCI Functions**: 0.20 USD/1 M + 0.00001417 USD/GB-s. Gratis 2 M invocaciones y 400 000 GB-s. Basado en el proyecto abierto Fn. | **OCI**: el GB-s más barato y el doble de invocaciones gratis que AWS o Azure. Si la carga ya vive en contenedores, Cloud Run. |
| **Almacenamiento objetos** | **S3 Standard**: 0.02415 USD/GB-mes (MX, primeros 50 TB). Durabilidad de 11 nueves; el ecosistema S3 es el estándar de facto. | **Blob Storage Hot LRS**: 0.02288 USD/GB-mes (MX). Niveles Hot, Cool, Cold y Archive; namespace jerárquico (Data Lake). | **Cloud Storage Standard**: ≈ 0.020 USD/GiB-mes (us-central1). Gratis 5 GB-mes solo en 3 regiones de EE. UU. | **Object Storage Standard**: 0.0255 USD/GB-mes. Los primeros 10 GB se cobran a 0 en la API (20 GB *Always Free*). | **Azure** para datos en México (el más barato verificado en Querétaro). GCP es más barato en EE. UU. |
| **BD relacional gestionada** (≈ 2 vCPU, 4 GB) | **RDS** MySQL/PostgreSQL db.t4g.medium: 0.068 USD/h (MX, Single-AZ). Opción Multi-AZ y Aurora. | **Azure Database for MySQL/PostgreSQL Flexible Server** B2s: 0.0748 USD/h (MX, solo cómputo). HA redundante por zona. | **Cloud SQL Enterprise**: 0.0413 USD/vCPU-h + 0.007 USD/GiB-h → ≈ 0.1106 USD/h para 2 vCPU + 4 GiB (cálculo propio, us-central1). HA cuesta el doble. | **OCI Database with PostgreSQL**: 0.098 USD/OCPU-h + 0.072 USD/GB-mes; **MySQL HeatWave**: 0.0366 USD/ECPU-h (precio de la forma mínima no verificado). Analítica en memoria integrada (HeatWave). | **AWS RDS**: el precio verificado más bajo en región México y la mayor variedad de motores. |
| **BD NoSQL** | **DynamoDB** on-demand: 0.655 USD/M escrituras, 0.1315 USD/M lecturas (MX). Clave-valor sin servidor con latencia de milisegundos de un dígito. | **Cosmos DB** serverless: 0.275 USD/M RU (MX); aprovisionado 0.0088 USD por 100 RU/s-h. Replicación global multirregión y varias API (NoSQL, MongoDB, Cassandra). | **Firestore**: 0.03 USD/100 000 lecturas, 0.09 USD/100 000 escrituras. Gratis 50 000 lecturas y 20 000 escrituras al día. | **NoSQL Database Cloud Service**: 0.0064 USD por unidad de lectura-mes, 0.1254 USD por unidad de escritura-mes. Gratis 133 M lecturas y 133 M escrituras al mes, 3 tablas de 25 GB. | **AWS DynamoDB**: la lectura bajo demanda más barata de las tres tarifas por solicitud y disponible en Querétaro. OCI si se cabe en su capa gratuita. |
| **Kubernetes gestionado** | **EKS**: 0.10 USD/h por clúster (≈ 73 USD/mes); 0.60 USD/h en soporte extendido. | **AKS**: nivel Free sin cargo de gestión; nivel Standard 0.10 USD/clúster-h (MX); LTS/Premium 0.60 USD/h. | **GKE**: 0.10 USD/clúster-h, con crédito de 74.40 USD/mes por cuenta de facturación que cubre 1 clúster zonal o Autopilot. Autopilot cobra por Pod (0.0445 USD/vCPU-h). | **OKE**: clúster mejorado 0.10 USD/clúster-h; clúster básico sin cargo de gestión (no verificado en fuente oficial hoy). | **GKE**: un clúster sale gratis con el crédito, y Autopilot elimina la gestión de nodos (Google creó Kubernetes). Es lo que usa nuestro proyecto en `northamerica-south1`. |
| **CDN** | **CloudFront**: 0.085 USD/GB (primeros 10 TB, EE. UU./Canadá). Gratis siempre 1 TB y 10 M solicitudes al mes; ahora también hay planes de tarifa fija (0, 15, 200 y 1 000 USD/mes). | **Azure Front Door Standard**: 35 USD/mes base + 0.0825 USD/GB (primeros 10 TB). CDN, WAF y balanceo global en un solo servicio. | **Cloud CDN**: 0.08 USD/GiB de salida desde caché en Norteamérica + 0.01 USD/GiB de llenado de caché. Integrado al balanceador HTTP(S) global. | Sin CDN propio de uso general: usa socios (Cloudflare, Akamai) y *Global CDN Connect* desde Object Storage. | **AWS CloudFront**: 1 TB/mes gratis permanente y sin cargo base. |
| **DNS gestionado** | **Route 53**: 0.50 USD/zona-mes + 0.40 USD/M consultas. Enrutamiento por latencia, geolocalización y *health checks*. | **Azure DNS**: 0.50 USD/zona-mes + 0.40 USD/M consultas. Zonas privadas y alias a recursos de Azure. | **Cloud DNS**: ≈ 0.20 USD/zona-mes + 0.40 USD/M consultas. Zonas públicas y privadas, DNSSEC. | **OCI DNS**: 0.85 USD/M consultas (precio por zona no verificado). Gestión de tráfico (*steering policies*). | **GCP Cloud DNS**: la zona cuesta 60 % menos e igual precio por consulta. |
| **IA generativa API** | **Amazon Bedrock**: p. ej. Amazon Nova Lite 0.06 USD/M tokens de entrada, 0.24 USD/M de salida (us-east-1). Catálogo de modelos de varios proveedores (Anthropic, Meta, Mistral, Amazon). | **Azure OpenAI (Azure AI Foundry)**: GPT-4o-mini (Global) 0.15 USD/M entrada, 0.60 USD/M salida. Acceso empresarial a modelos de OpenAI. | **Vertex AI (Gemini)**: Gemini 2.5 Flash 0.30 USD/M entrada, 2.50 USD/M salida. Modelos propios con contexto largo y TPU. | **OCI Generative AI**: Llama 4 Scout/Maverick 0.0018 USD por 10 000 transacciones; Cohere Large 0.0156 USD. Unidad distinta, no comparable directamente. | **AWS Bedrock**: el modelo pequeño más barato verificado y el catálogo más plural de proveedores de modelos. |
| **Monitoreo/observabilidad** | **CloudWatch**: logs 0.50 USD/GB ingestado; métricas personalizadas 0.30 USD/métrica-mes (primeras 10 000). | **Azure Monitor / Log Analytics**: 2.53 USD/GB ingestado (MX), primeros 5 GB gratis (periodicidad no verificada en la API). | **Cloud Logging**: 0.50 USD/GiB con **50 GiB gratis por proyecto al mes** y 30 días de retención; las métricas de Google Cloud no se cobran. | **OCI Monitoring**: 0.0025 USD/M datapoints (500 M gratis); **Logging**: 0.05 USD/GB-mes después de 10 GB gratis. | **GCP Cloud Logging**: mismo precio que CloudWatch, 5 veces menos que Azure y la mayor cuota gratuita de ingesta; integrado a GKE. |

> **Actualizaciones respecto al manual (cifras de 2025):**
>
> - VM: en EE. UU., AWS y Azure siguen en 0.096 USD/h (m6i.large y D2s_v5 en us-east-1/eastus), pero en la región México cuestan 0.1008 y 0.106 USD/h. OCI bajó de ~0.050 a 0.046 USD/h (E5) o 0.037 USD/h (E4).
> - Lambda en México cuesta 0.21 USD/1 M, no 0.20.
>
> - S3 en México cuesta 0.02415 USD/GB y Azure Hot 0.02288, no 0.023 y 0.018.
> - Egress de Azure: ahora los primeros 100 GB/mes son gratis (el manual dice 5 GB); después cuesta 0.087 USD/GB desde México.
>
> - Egress de GCP Premium en Norteamérica: 0.12 USD/GiB hasta 1 TiB y 0.11 USD/GiB de 1 a 10 TiB.
> - Egress de OCI: 10 TB/mes gratis y luego 0.0085 USD/GB (origen Norteamérica).
>
> - AWS cobra 0.09 USD/GB después de 100 GB gratis.

### Preguntas

**¿Qué proveedor tiene el catálogo más amplio?**
AWS. Su página principal habla de "más de 240 servicios" y su infraestructura suma 127 zonas de disponibilidad en 40 regiones geográficas, con más anunciadas. Google Cloud anuncia "más de 150 productos" y 43 regiones con 130 zonas (página actualizada el 27 de marzo de 2026). Azure reporta más de 80 regiones en 34 países, la mayor cobertura geográfica, pero no encontramos una cifra oficial de número de servicios. OCI lista 45 regiones comerciales en su documentación. La amplitud de AWS se nota en la tabla: es el único con oferta propia y madura en las 10 categorías, mientras que OCI no tiene CDN propio. Además sigue siendo el mayor proveedor: según Synergy Research Group (TechInsights, 30 de octubre de 2026), en el tercer trimestre de 2026 tenía 26 % del mercado de infraestructura cloud, contra 19 % de Microsoft y 16 % de Google, en un mercado de 167.7 mil millones de USD que creció 55 % anual.
> Diferencia con el manual: el manual da ~30 % para AWS, 20–23 % para Azure y 12–13 % para Google (63 % entre los tres); en el tercer trimestre de 2026 son 26 %, 19 % y 16 % (61 %). AWS pasó de 36 regiones y 114 zonas a 40 y 127; Azure, de 60+ a 80+ regiones.

**¿Cuál ofrece la mejor integración con herramientas que ya usamos (GitHub, Office)?**
Azure. Microsoft compró GitHub en una operación de 7 500 millones de USD que cerró el 26 de octubre de 2018, y el mismo grupo desarrolla Microsoft 365, Entra ID (antes Azure AD) y Copilot. En la práctica, un flujo de GitHub Actions entra a Azure sin secretos de larga duración: usa OpenID Connect con la acción `azure/login@v2` y una credencial federada en una aplicación de Entra ID o en una identidad administrada (documentación de Microsoft Learn actualizada el 4 de diciembre de 2026). Las cuentas institucionales de Office 365 ya viven en Entra ID, así que el inicio de sesión único y los permisos se reutilizan. Las otras nubes también aceptan GitHub Actions por OIDC, pero ninguna comparte el directorio de identidades con Office como Azure.

**¿Cuál tiene la capa gratuita más generosa?**
Oracle Cloud, por ser permanente y por su volumen. Su *Always Free* incluye 2 VM AMD E2.1.Micro, 1 500 OCPU-hora y 9 000 GB-hora al mes de Ampere A1 (equivale a 2 OCPU y 12 GB de RAM encendidos todo el mes), 2 Autonomous AI Database de 20 GB, 200 GB de Block Volume, 20 GB de Object Storage y 10 TB de transferencia de salida al mes, sin fecha de expiración. Las demás nubes son más limitadas. Google Cloud da 300 USD de crédito por 90 días y, de forma permanente, una e2-micro y 5 GB de Cloud Storage, pero solo en tres regiones de EE. UU., además de 1 TiB de consultas de BigQuery al mes. Azure da 200 USD por 30 días, más de 20 servicios gratis por 12 meses y más de 65 siempre gratis. AWS cambió su modelo: ahora da hasta 200 USD en créditos (100 al registrarse y hasta 100 más al explorar servicios), un plan gratuito de máximo 6 meses y más de 30 servicios siempre gratis dentro de límites mensuales. Para el egress no hay comparación: 10 TB de OCI frente a 100 GB de AWS y Azure. Para un prototipo de corta duración, el crédito de 300 USD de GCP es el más alto en dinero.
> Diferencia con el manual: el manual da 4 OCPU y 24 GB de Ampere A1 y 10 GB de Object Storage en el *Always Free* de OCI; la documentación vigente da 1 500 OCPU-h / 9 000 GB-h al mes (2 OCPU y 12 GB) y 20 GB de Object Storage. La capa gratuita de AWS ya no son 12 meses de servicios, sino créditos de hasta 200 USD por un máximo de 6 meses.

---

## Actividad 2: Estimación de costos con calculadoras oficiales

**Escenario del manual:** 1 VM de 2 vCPU / 8 GB con 50 GB SSD 24/7, 100 GB de objetos, una base relacional gestionada de 2 vCPU / 4 GB con 20 GB, 500 GB de salida a internet y un balanceador. Todo en la **región de México (Querétaro)** de cada proveedor.

### Equivalencias elegidas en cada calculadora

| Componente | AWS (`mx-central-1`) | Azure (Mexico Central) | Google Cloud (`northamerica-south1`) |
|---|---|---|---|
| VM | EC2 **m6i.large** (2 vCPU, 8 GiB), Linux, 730 h + EBS **gp3 50 GB** | **D2s v5** (2 vCPU, 8 GB), Linux, 730 h + **Premium SSD P6** (64 GiB, el tamaño más cercano a 50) | **e2-standard-2** (2 vCPU, 8 GiB), 730 h + **SSD persistent disk 50 GiB** |
| Objetos | S3 Standard 100 GB + 50 000 PUT y 50 000 GET | Blob Hot LRS 100 GB + 5 × 10 000 escrituras y lecturas | Cloud Storage Standard regional 100 GiB |
| Base de datos | RDS for PostgreSQL **db.t4g.medium** (2 vCPU, 4 GiB), Single-AZ, gp3 20 GB | MySQL Flexible Server Burstable **B2S** (2 vCore, 4 GiB), 20 GB | Cloud SQL PostgreSQL Enterprise **personalizada 2 vCPU / 4 GB**, 20 GiB SSD |
| Salida a internet | 500 GB a internet | 500 GB (los primeros 100 GB gratis) | 500 GiB, nivel Premium, destino Norteamérica |
| Balanceador | Application Load Balancer, 500 GB procesados | Application Gateway Basic V2, 500 GB | Cloud Load Balancing regional, 1 regla, 550 GiB procesados |

### Tabla comparativa (USD por mes)

| Componente | Proveedor 1: **AWS** | Proveedor 2: **Azure** | Proveedor 3: **Google Cloud** |
|---|---|---|---|
| VM (cómputo + disco) | 73.58 + 4.20 = **77.78** | 77.38 + 11.23 = **88.61** | 53.32 + 9.27 = **62.59** |
| Almacenamiento de objetos | **2.70** | **2.59** | **2.60** |
| BD gestionada | **52.06** | **57.13** | **91.60** |
| Egress 500 GB | **45.00** | **34.80** | **59.88** |
| Balanceador de carga | **21.45** | **55.38** | **24.69** |
| **TOTAL MENSUAL** | **198.99** | **238.50** | **241.35** |
| Total anual | 2 387.88 | 2 862.00 | 2 896.23 |

Evidencias: `P04_A2_calc_aws_resumen.png`, `P04_A2_calc_aws_detalle.png`, `P04_A2_calc_azure_vm.png`, `P04_A2_calc_azure_resumen.png`, `P04_A2_calc_gcp.png`, `P04_A2_calc_gcp_resumen.png`. Estimación pública de Google Cloud: <https://cloud.google.com/products/calculator/estimate-preview/CiQ1ZWQxZjZmZS1lZWIzLTQyNzEtOTk1NS02NTZjNDZjNjljYzAQAQ%3D%3D>.

![AWS resumen](../../evidencias/P04/P04_A2_calc_aws_resumen.png)
![AWS detalle](../../evidencias/P04/P04_A2_calc_aws_detalle.png)
![Azure VM](../../evidencias/P04/P04_A2_calc_azure_vm.png)
![Azure resumen](../../evidencias/P04/P04_A2_calc_azure_resumen.png)
![GCP panel](../../evidencias/P04/P04_A2_calc_gcp.png)
![GCP resumen](../../evidencias/P04/P04_A2_calc_gcp_resumen.png)

**Notas para leer la tabla.**
- No hay un ganador absoluto: Google Cloud tiene la VM más barata (−20 % frente a AWS), pero la base de datos más cara (+76 %) y la salida a internet más cara (0.12 USD/GiB). Azure tiene la salida más barata porque regala 100 GB, pero su Application Gateway cuesta más del doble que los balanceadores de los otros dos.
- La calculadora de Google no ofrece `northamerica-south1` como origen de transferencia; se usó `us-central1`, que tiene la misma tarifa de origen Norteamérica. En su módulo de balanceo, los campos de datos dicen «per second», pero el total (24.69) corresponde a 550 GiB al mes.
- En Azure se usó Application Gateway Basic V2, el nivel más barato de su balanceador de capa 7. Un Azure Load Balancer Standard (capa 4) costaría menos, pero no es equivalente a los balanceadores de aplicación de los otros dos.

### Ahorro: proveedor más barato contra el más caro

- **Más barato: AWS, 198.99 USD/mes. Más caro: Google Cloud, 241.35 USD/mes.**
- Diferencia: 42.36 USD/mes → **508.32 USD al año** (17.5 % del costo de Google Cloud).
- **¿Justifica cambiarse si ya estuviéramos en el más caro?** No, por sí solo. Migrar esta arquitectura cuesta horas de ingeniería: base de datos, DNS, pruebas, ventana de corte y aprender otra consola y otro modelo de permisos. Si eso suma unos 40 o 50 h de trabajo, el ahorro de 508 USD al año tarda más de un año en pagarse, y además hay riesgo de interrupción. El cambio tendría sentido si la factura fuera 10 veces mayor o si ya estuviéramos rediseñando el sistema. Antes de migrar, conviene usar los descuentos del proveedor actual, como muestra el siguiente punto.

### La arquitectura del más caro con compromisos de 1 año

Google Cloud no vende «instancias reservadas»: su equivalente son los **descuentos por compromiso de uso (CUD)**. En la misma calculadora se aplicó un **CUD de recursos de 1 año** a la VM y un **CUD de Cloud SQL de 1 año** a la base de datos (`P04_A2_calc_gcp_cud1.png`):

| | Bajo demanda | Con CUD de 1 año | Ahorro |
|---|---|---|---|
| VM e2-standard-2 + disco | 62.59 | 42.86 | −31.5 % |
| Cloud SQL | 91.60 | 69.63 | −24.0 % |
| Objetos, egress y balanceador (no tienen compromiso) | 87.16 | 87.16 | 0 % |
| **Total mensual** | **241.35** | **199.65** | **−17.3 %** |
| **Total anual** | 2 896.23 | 2 395.80 | **500.43 USD** |

Con el compromiso, Google Cloud queda prácticamente igual que AWS bajo demanda (199.65 contra 198.99), sin migrar nada. El costo es quedarse obligado a pagar un año aunque se apaguen los recursos. Además, el descuento no cubre la salida a internet ni el balanceador, que son el 36 % de la factura.

![GCP con CUD de 1 año](../../evidencias/P04/P04_A2_calc_gcp_cud1.png)

---

## Actividad 3: Análisis de SLAs y disponibilidad

### Tabla de nueves

La inactividad máxima permitida se obtiene con:

$$\text{Inactividad máx.} = (1 - \text{SLA}) \times \text{minutos del periodo}$$

donde el año tiene 365 días (525 600 min) y el mes tiene 30 días (43 200 min). Ejemplo para 99.9 %: $(1 - 0.999) \times 525\,600 = 525.6$ min/año.

| SLA | Disponibilidad anual | Inactividad máx/año | Inactividad máx/mes |
|---|---|---|---|
| **99 %** | 0.99 | 5 256 min (87.6 h ≈ 3.65 días) | 432 min (7.2 h) |
| **99.9 %** | 0.999 | 525.6 min (8.76 h) | 43.2 min |
| **99.95 %** | 0.9995 | 262.8 min (4.38 h) | 21.6 min |
| **99.99 %** | 0.9999 | 52.56 min | 4.32 min |
| **99.999 %** | 0.99999 | 5.256 min (≈ 5 min 15 s) | 0.432 min (≈ 26 s) |

Cada nueve adicional divide la inactividad permitida entre 10. Ojo: los proveedores miden el SLA **por mes**, no por año, así que el valor que cuenta contractualmente es la última columna.

### SLAs oficiales de VM consultados

**Google Cloud — Compute Engine SLA** (https://cloud.google.com/compute/sla, última modificación: 14 de octubre de 2026)

| Caso (nivel de red Premium) | SLO mensual | Crédito si no se cumple |
|---|---|---|
| Instancias en varias zonas | ≥ 99.99 % | 10 % (99–99.99 %), 25 % (95–99 %), 100 % (< 95 %) |
| Instancia individual, familia optimizada para memoria | ≥ 99.95 % | 10 %, 25 % o 100 % según el tramo |
| Instancia individual, demás familias (p. ej. E2, N2) | ≥ 99.9 % | 10 % (95–99.9 %), 25 % (90–95 %), 100 % (< 90 %) |
| Balanceo de carga | ≥ 99.99 % | igual que varias zonas |

> Diferencia con el manual: el manual indica 99.5 % para una VM individual de GCP; el SLA vigente da 99.9 % (99.95 % en familias optimizadas para memoria).

**Microsoft Azure — Virtual Machines**, en el *Service Level Agreement for Microsoft Online Services (WW)*, edición del 1 de diciembre de 2026 (https://www.microsoft.com/licensing/docs/view/Service-Level-Agreements-SLA-for-Online-Services)

| Caso | Conectividad mensual garantizada | Crédito |
|---|---|---|
| 2+ VM en 2+ zonas de disponibilidad de la misma región | 99.99 % | 10 % (< 99.99 %), 25 % (< 99 %), 100 % (< 95 %) |
| 2+ VM en el mismo conjunto de disponibilidad o grupo de hosts dedicados | 99.95 % | 10 %, 25 %, 100 % |
| VM individual con Premium SSD, Premium SSD v2 o Ultra Disk | 99.9 % | 10 % (< 99.9 %), 25 % (< 99 %), 100 % (< 95 %) |
| VM individual con Standard SSD | 99.5 % | 10 % (< 99.5 %), 25 % (< 95 %), 100 % (< 90 %) |
| VM individual con Standard HDD | 95 % | 10 % (< 95 %), 25 % (< 92 %), 100 % (< 90 %) |

Si una VM individual combina tipos de disco, aplica el SLA del disco más bajo. Las cifras de Azure coinciden con el manual (95 a 99.9 % individual, 99.99 % multizona).

### Respuestas

**a) ¿Por qué Azure da 95 % a una VM individual con HDD y 99.99 % a multi-AZ? ¿Qué arquitectura se necesita?**

Una VM individual es un punto único de falla. Si se cae el host físico, el rack o la zona, o si hay mantenimiento del hipervisor, la VM deja de responder y no hay otra instancia que atienda. Encima, el disco Standard HDD es el almacenamiento más barato de Azure y no tiene garantías de latencia ni de IOPS, así que Microsoft solo se compromete al 95 % (hasta 36 horas de caída en un mes de 30 días). Con Standard SSD sube a 99.5 % y con Premium SSD a 99.9 %: el tipo de disco es justo lo que distingue esos tres niveles. El 99.99 % no se le promete a una máquina sino a un **conjunto**: Azure solo lo garantiza cuando hay dos o más VM repartidas en dos o más zonas de disponibilidad de la misma región, y se cuenta como caída solo el minuto en que *ninguna* tiene conectividad. Como cada zona tiene energía, enfriamiento y red independientes, es muy poco probable que fallen todas a la vez. La arquitectura mínima es: (1) al menos dos VM idénticas en zonas distintas, de preferencia con un *Virtual Machine Scale Set* zonal; (2) un Azure Load Balancer Standard con sondeos de salud, que también tiene SLA de 99.99 % (el Basic no tiene SLA); (3) una aplicación sin estado, con sesiones en caché o base de datos; y (4) los datos replicados entre zonas (almacenamiento ZRS y base de datos gestionada con alta disponibilidad redundante por zona). Hay que considerar que la disponibilidad de la aplicación es el producto de sus componentes en serie: VM 99.99 % × balanceador 99.99 % × base de datos 99.99 % ≈ 99.97 %. Por eso cada capa necesita su propia redundancia.

**b) Ingresos de 10 000 USD/hora con SLA 99.9 %: pérdida potencial anual. ¿Conviene pagar 99.99 %?**

- Inactividad permitida con 99.9 %: $0.001 \times 8\,760 \text{ h} = 8.76 \text{ h/año}$.
- Pérdida potencial: $8.76 \text{ h} \times 10\,000 \text{ USD/h} = 87\,600 \text{ USD/año}$.
- Con 99.99 %: $0.0001 \times 8\,760 = 0.876 \text{ h/año}$ → $0.876 \times 10\,000 = 8\,760 \text{ USD/año}$.
- Diferencia: $87\,600 - 8\,760 = 78\,840 \text{ USD/año}$ (≈ 6 570 USD/mes).

Subir a 99.99 % se justifica si el costo extra (segunda zona, balanceador, réplica de base de datos, operación) es menor que unos 78 840 USD al año. Para una aplicación que factura 87.6 millones de USD al año (10 000 × 8 760 h), duplicar algunas VM y la base de datos cuesta mucho menos que eso, así que sí conviene. Además, el crédito del SLA no compensa nada: si la VM cae por debajo del 99.9 %, Google o Microsoft devuelven entre 10 % y 100 % de la factura **de ese servicio**, no los ingresos perdidos. Una VM de unos cientos de dólares al mes nunca cubre 87 600 USD de ventas. El SLA es un incentivo para el proveedor, no un seguro para el cliente; la protección real viene de la arquitectura.

**c) Incidente CrowdStrike del 19 de julio de 2024: qué falló y qué lección deja**

No falló la nube de Azure como tal, sino un agente de seguridad de terceros que corre en modo kernel en Windows. Según el análisis de causa raíz de CrowdStrike (6 de agosto de 2024), el sensor Falcon 7.11 incluía un *Template Type* de IPC que definía 21 campos de entrada, pero el código que invocaba al intérprete de contenido le pasaba solo 20. El 19 de julio se desplegaron dos nuevas instancias de plantilla en el *Channel File 291*, una de las cuales usaba por primera vez el campo 21 con un criterio distinto de comodín. El validador de contenido revisó la actualización suponiendo 21 entradas y la aprobó; en los equipos, el intérprete intentó leer el campo 21, hizo una lectura fuera de límites de memoria y el sistema se cayó con pantalla azul. La actualización se publicó a las 04:09 UTC y se revirtió a las 05:27 UTC (78 minutos). Solo afectó equipos Windows con sensor 7.11 o superior que estaban en línea en esa ventana; Linux y macOS no usan ese archivo. Microsoft estimó 8.5 millones de dispositivos Windows afectados, menos del 1 % de todas las máquinas Windows (Weston, 2024). La aseguradora Parametrix estimó pérdidas directas de 5 400 millones de USD para empresas del Fortune 500, sin contar a Microsoft. Según CrowdStrike, hasta el 29 de julio ~99 % de los sensores Windows estaban de nuevo en línea. Las lecciones para diseñar arquitecturas resilientes son tres. Primero, la redundancia por zonas no protege contra fallas **correlacionadas**: todas las VM de todas las zonas tenían el mismo agente y recibieron la misma actualización a la vez, así que el 99.99 % multi-AZ no sirvió. Hacen falta diversidad (otro sistema operativo, otra región o un plan de respaldo distinto) y la capacidad de reconstruir desde imágenes limpias. Segundo, los cambios de configuración y contenido deben desplegarse por etapas: canario, anillos y reversión automática. Esa fue precisamente la mitigación que adoptó CrowdStrike, que además dio a sus clientes control sobre cuándo reciben el contenido de respuesta rápida. Tercero, hay que diseñar la recuperación pensando en que la falla impide arrancar: acceso de consola fuera de banda, llaves de cifrado accesibles y procedimientos probados, porque muchos equipos tuvieron que repararse manualmente uno por uno.

**d) ¿Qué significa que OCI ofrezca SLAs de rendimiento además de disponibilidad? Ejemplo**

Un SLA de disponibilidad solo promete que el recurso **responde**. Una VM que contesta pero tarda diez veces más de lo normal, o un disco que entrega una fracción de sus IOPS, cuenta como "disponible" y no genera crédito. Oracle presenta sus SLAs en tres dimensiones: disponibilidad, gestionabilidad (que las operaciones del plano de control, como crear, escalar o adjuntar volúmenes, funcionen) y rendimiento. La documentación oficial de Block Volume indica que las cifras de rendimiento publicadas (por ejemplo, el nivel *Balanced* da 60 IOPS/GB hasta 25 000 IOPS por volumen y *Higher Performance* da 75 IOPS/GB hasta 50 000) están respaldadas por la sección 3.6 del *Oracle PaaS and IaaS Public Cloud Services Pillar Document*. El SLA de IOPS aplica a los niveles Balanced, Higher Performance y Ultra High Performance (no a Lower Cost), en volúmenes sin formato y con un mínimo de núcleos en la VM. Fuentes secundarias reportan que el compromiso es entregar más del 90 % del rendimiento publicado durante el 99.9 % del tiempo del mes; no pude confirmarlo en el documento de Oracle porque oracle.com bloqueó la consulta automatizada (no verificado). Un ejemplo donde esto es crítico es la base de datos transaccional de una pasarela de pagos o del punto de venta de una cadena retail durante el Buen Fin. Si el disco baja de 25 000 a 5 000 IOPS, la base de datos sigue "arriba", pero cada transacción espera en cola, los tiempos de respuesta pasan de milisegundos a segundos, las terminales expiran y se pierden ventas. Con un SLA solo de disponibilidad, el cliente no tendría ningún derecho a compensación; con uno de rendimiento puede medir IOPS contra lo contratado y reclamar créditos. Además, el SLA le da al cliente una cifra contractual para dimensionar la capacidad. Hay que leer las exclusiones: el propio documento de Oracle advierte que el rendimiento baja con cifrado en tránsito, con algunos sistemas de archivos y con herramientas de seguridad que hacen E/S en el disco (incluido Windows Defender ATP).

---

## Actividad 4: Comparación práctica de regiones México

### Regiones de México en las consolas

![Región de México en Google Cloud](../../evidencias/P04/P04_A4_region_gcp.png)
![Región de México en Azure](../../evidencias/P04/P04_A4_region_azure.png)

### Mediciones de latencia

Medí desde la misma conexión doméstica, en el mismo momento. **gcping.com, la herramienta del manual para GCP, está descontinuada** (`P04_A4_gcping_descontinuado.png`) y cloudping.info ya no tiene extremos de Google Cloud. Por eso, para GCP desplegué dos servicios mínimos de Cloud Run (imagen pública `hello`), uno en `northamerica-south1` y otro en `us-east4` (Virginia), y los medí con `latencia.py`. El script abre una conexión HTTPS, hace una petición de calentamiento y luego 20 peticiones sobre la misma conexión, y reporta la mediana; así no cuenta el DNS ni el saludo TLS. Con el mismo script medí también los extremos regionales públicos de OCI (Object Storage) y de AWS (DynamoDB, los mismos que usa cloudping), para comparar contra las herramientas web. Al terminar borré los dos servicios de Cloud Run (`P04_A4_sondas_eliminadas.png`).

| Proveedor | Latencia a México (ms) | Latencia a EE. UU. — Virginia (ms) | Reducción (%) | Herramienta |
|---|---|---|---|---|
| **AWS** | 16 (`mx-central-1`) | 73 (`us-east-1`) | **78 %** | cloudping.info |
| **AWS** (verificación) | 9.7 | 63.3 | 85 % | `latencia.py` |
| **Azure** | 21 (Mexico Central) | 67 (East US) | **69 %** | azurespeed.com (51 regiones, 10 rondas) |
| **GCP** | 20.4 (`northamerica-south1`) | 75.6 (`us-east4`) | **73 %** | `latencia.py` sobre Cloud Run |
| **OCI** | 8.9 (`mx-queretaro-1`) | 60.4 (`us-ashburn-1`) | **85 %** | `latencia.py` sobre Object Storage |

Reducción = (EE. UU. − México) / EE. UU. Los valores de GCP son más altos porque cada petición pasa por el frente de Google y despierta un contenedor de Cloud Run. Las herramientas de navegador suman además el tiempo propio del navegador. Comparadas entre sí, las mediciones dan el mismo orden de magnitud: **de 9 a 21 ms a Querétaro contra 60 a 76 ms a Virginia**, entre 3.5 y 7 veces menos.

![Terminal](../../evidencias/P04/P04_A4_latencia_terminal.png)
![Azure 1](../../evidencias/P04/P04_A4_latencia_azure.png)
![Azure 2](../../evidencias/P04/P04_A4_latencia_azure_2.png)
![AWS 1](../../evidencias/P04/P04_A4_latencia_aws.png)
![AWS 2](../../evidencias/P04/P04_A4_latencia_aws_2.png)
![gcping descontinuado](../../evidencias/P04/P04_A4_gcping_descontinuado.png)
![Sondas eliminadas](../../evidencias/P04/P04_A4_sondas_eliminadas.png)

### ¿Por qué importa la latencia?

Cada viaje de ida y vuelta se paga varias veces por operación: la conexión TCP, el saludo TLS, la petición y las consultas encadenadas. Con 55 ms de diferencia por viaje (75.6 contra 20.4 ms en nuestra medición de GCP), una página que hace 10 llamadas en serie a la API tarda más de medio segundo extra solo por la distancia. Hay dos tipos de aplicación donde esa diferencia es inaceptable:

1. **Pagos y servicios financieros en tiempo real.** Una terminal punto de venta o un pago con SPEI encadena autorización, antifraude y confirmación. Los 40 a 60 ms extra por cada salto alargan la espera en caja, y en operaciones bursátiles o de cambio de divisas ese margen significa perder el precio.
2. **Aplicaciones interactivas: videojuegos en línea, videollamadas y telemedicina.** En un juego competitivo, la diferencia entre 20 y 75 ms de *ping* se nota en cada acción. En voz y video se suma al retraso de codificación y hace que las personas se interrumpan. En telemedicina con equipo remoto, la latencia afecta directamente la precisión.

**Soberanía de datos.** Que los cuatro hiperescaladores estén en Querétaro resuelve la **residencia**: los datos pueden guardarse y procesarse en México, como exigen la CNBV a las instituciones financieras y las políticas de algunas dependencias de gobierno. No resuelve la **soberanía**. Los operadores son empresas estadounidenses sujetas a leyes como la CLOUD Act, que puede obligarlas a entregar datos aunque estén en México. Además, algunos servicios (IA gestionada, ciertos respaldos o la consola misma) pueden procesar datos fuera de la región. Hay un efecto más: todo se concentra en la misma zona geográfica. Para recuperación ante desastres dentro del país, Querétaro no ofrece una segunda región independiente; solo OCI tiene una segunda región (Monterrey).

---

## Actividad 5: Plan de migración y ensayo integrador

### Parte A — Plan de migración (empresa retail, 200 empleados)

#### Asignación de las 7 Rs

| Componente on-premises | R elegida | Servicio destino (Azure, región México Central) | Justificación |
|---|---|---|---|
| Servidor web Apache + PHP/Laravel (50 000 visitas/día) | **Replatform** | Azure App Service para Linux (PHP), con redespliegue desde el repositorio | Laravel corre sin cambios en un PaaS de PHP. Se elimina la administración del sistema operativo y de Apache, y se gana escalado automático y despliegue continuo. 50 000 visitas/día equivalen a ~0.6 visitas/s en promedio (50 000 / 86 400), una carga baja que no justifica reescribir (Refactor). Solo se ajusta la configuración: variables de entorno, sesiones y archivos subidos hacia almacenamiento externo. |
| Base de datos MySQL 5.7 (100 GB) | **Replatform** | Azure Database for MySQL – Flexible Server, actualizando a MySQL 8.0 | Pasar a servicio gestionado da respaldos, parches y alta disponibilidad por zona sin administrar servidores. Conviene subir de versión en la migración: Microsoft fijó el fin del soporte estándar de 5.7 en Flexible Server el 31 de marzo de 2026, y el soporte extendido se cobra por vCore-hora desde el 1 de agosto de 2026. |
| Servidor de archivos (2 TB de documentos) | **Rehost** | Azure Files (recursos compartidos SMB), con Azure File Sync durante la transición | Los usuarios siguen viendo una unidad de red SMB; no se cambian procesos ni permisos (se integran con Entra ID / AD). La copia inicial de 2 TB se hace en línea con File Sync o con Azure Data Box si el enlace es lento. |
| Exchange Server | **Repurchase** | Exchange Online (Microsoft 365) | Mantener un Exchange propio no aporta valor a una empresa retail. El SaaS elimina hardware, parches y respaldos de correo, y se migra por buzones con la migración híbrida o por lotes nativa de Microsoft 365. |
| App de inventario en Visual Basic 6 (sin soporte) | **Repurchase** (con Rehost temporal) | Reemplazo por un módulo de inventario SaaS (p. ej. Dynamics 365 Business Central); mientras tanto, VM Windows en Azure | VB6 no tiene soporte, nadie puede mantener el código y reescribirlo (Refactor) cuesta más que comprar una solución de inventario estándar. Mientras se migran los datos y se capacita al personal, la aplicación corre tal cual en una VM (Rehost). Al terminar el corte, la VM y el código se **retiran** (Retire). |

#### Proveedor recomendado: Microsoft Azure

1. **Integración con lo que ya existe.** El correo pasa a Exchange Online, y las identidades de los 200 empleados quedan en Entra ID. El mismo directorio sirve para Azure Files, App Service y la VM de transición, con inicio de sesión único y un solo lugar para dar de alta y de baja usuarios. Ningún otro proveedor resuelve el componente de correo y la infraestructura con el mismo contrato y la misma identidad.
2. **Disponibilidad en México y SLA.** La región México Central (Querétaro) está disponible desde el 7 de mayo de 2024 con zonas de disponibilidad. Así los datos de clientes y ventas permanecen en el país y la latencia hacia las tiendas es baja. El SLA vigente garantiza 99.99 % para VM en dos o más zonas, 99.99 % para Load Balancer Standard y 99.9 % para una VM individual con Premium SSD.
3. **Precio.** En la región México, Azure tiene el almacenamiento de objetos más barato verificado (Blob Hot LRS: 0.02288 USD/GB-mes contra 0.02415 de S3), relevante para los 2 TB de documentos y respaldos. Los primeros 100 GB/mes de egress son gratis (después 0.087 USD/GB) y MySQL Flexible Server B2s cuesta 0.0748 USD/h.
4. **Ecosistema Windows.** La aplicación VB6 y el servidor de archivos dependen de Windows; Azure es la plataforma natural para correrlos durante la transición y para aprovechar las licencias de Windows Server existentes con Azure Hybrid Benefit.

#### Costo mensual estimado (calculadora oficial de Azure, región Mexico Central)

| Componente | Configuración en la calculadora | Costo mensual (USD) |
|---|---|---|
| Web Laravel | App Service Linux, Premium V3 **P1v3** (2 vCPU, 8 GB) × **2 instancias**, 730 h | 248.93 |
| Base de datos | Azure Database for MySQL Flexible Server, General Purpose **D2ds v5** (2 vCore), **128 GB**, **con alta disponibilidad** | 307.01 |
| Archivos | **Azure Files** HDD (Standard), LRS, Provisioned v2, **2 048 GiB** (Azure File Sync: el primer servidor no tiene costo adicional) | 67.63 |
| Inventario VB6 (transitorio) | VM Windows **B2s** (2 vCPU, 4 GB) con **Premium SSD P10 (128 GiB)**, 730 h, más **200 GB** de salida a internet (los primeros 100 GB gratis) | 69.66 |
| Respaldos | Azure Backup, política estándar, 1 VM de 128 GB | 15.29 |
| **Subtotal Azure (calculadora)** | | **708.51** |
| Correo | **Exchange Online (Plan 1)**: 4.00 USD por usuario al mes, pago anual × **200 usuarios** (precio de la página oficial de Microsoft 365; no está en la calculadora de Azure) | 800.00 |
| **TOTAL MENSUAL** | | **≈ 1 508.51** |

Evidencias: `P04_A5_calc_azure_migracion.png` (resumen de la calculadora) y `P04_A5_precio_exchange.png` (precio de Exchange Online). Los 200 GB de salida a internet representan todo el tráfico de salida del sitio; la calculadora los pide dentro de un módulo de VM, así que se cargaron ahí. El volumen de egress es una suposición: con 50 000 visitas/día y ~130 KB por visita salen ≈ 200 GB/mes; hay que ajustarlo con el tamaño real de las páginas. Casi la mitad del total es el correo, que hoy la empresa ya paga en licencias, hardware y administración de Exchange.

#### Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| **Incompatibilidades al pasar de MySQL 5.7 a 8.0**: palabras reservadas nuevas, juego de caracteres por defecto `utf8mb4`, autenticación `caching_sha2_password` y cambios en `GROUP BY`. Pueden romper consultas de Laravel o del sistema VB6. | Restaurar una copia de producción en un servidor de prueba en 8.0, ejecutar ahí las pruebas de la aplicación y el *upgrade checker* de MySQL Shell, y migrar con replicación (Azure Database Migration Service) para que el corte final dure minutos. Antes del corte se documenta un plan de reversión hacia el servidor original. |
| **Pérdida de continuidad de la operación de tiendas durante el corte** (inventario y correo detenidos, datos desfasados entre el sistema viejo y el nuevo). | Migrar por fases y en ventanas de bajo tráfico, nunca en temporada alta (Buen Fin, diciembre): primero archivos con sincronización continua, luego correo por lotes de buzones en coexistencia híbrida y al final la base de datos. El sistema VB6 sigue en paralelo hasta validar el inventario en el nuevo sistema, y se hace un ensayo completo del corte antes de la fecha real. |

### Parte B — Ensayo integrador

**Nube, Querétaro y nuestras decisiones como futuros ingenieros**

Para nuestro proyecto de titulación elegiríamos Google Cloud, y no por lealtad de marca: es la nube en la que ya desplegamos nuestro Blog/CMS multiusuario sobre GKE en la región `northamerica-south1`, en Querétaro. Pesaron tres razones. La primera es el costo de arranque: Google da 300 USD de crédito durante 90 días y, en GKE, un crédito de 74.40 USD al mes que cubre la tarifa de administración de un clúster zonal o Autopilot. Un estudiante puede así practicar con Kubernetes real sin pagar el plano de control. La segunda es la curva de aprendizaje: Kubernetes nació en Google, y lo que aprendemos en GKE (manifiestos, *deployments*, servicios) se transfiere casi sin cambios a EKS, AKS u OKE. La tercera es la cercanía: la región mexicana nos permite medir latencias de pocos milisegundos desde la Ciudad de México y mantener los datos en el país. Sí reconocemos el límite: si el proyecto tuviera que seguir en línea después de la titulación sin presupuesto, la mejor opción sería Oracle Cloud, cuya capa *Always Free* incluye 2 OCPU Ampere con 12 GB de RAM, 200 GB de disco y 10 TB de transferencia al mes sin fecha de expiración. En certificaciones, AWS conserva la ventaja de mercado: según Synergy Research Group, en el tercer trimestre de 2026 tenía 26 % del mercado mundial, contra 19 % de Microsoft y 16 % de Google. Por eso, para la vida laboral, tener una certificación de AWS o Azure complementaría bien la experiencia práctica que ya tenemos en GCP.

La apertura de regiones en Querétaro cambia el panorama laboral de los egresados de ISC. Hoy los cuatro grandes proveedores tienen región en el país: Oracle (en Querétaro y Monterrey), Microsoft desde el 7 de mayo de 2024, Google desde el 4 de diciembre de 2024 y AWS desde el 14 de enero de 2025, con un compromiso de inversión de más de 5 000 millones de USD a 15 años. Google estima que la adopción de la nube asociada a su región generará más de 100 000 empleos y más de 11 000 millones de USD de aportación al PIB para 2030. Para nosotros eso significa que la demanda ya no se limita a "saber usar la nube" desde un corporativo extranjero. Habrá empresas mexicanas, bancos y dependencias de gobierno que, por residencia de datos y latencia, migren cargas que antes no podían salir del país, y que necesitarán ingenieros que diseñen arquitecturas multizona, calculen costos con FinOps y cumplan regulación local. Además, buena parte de esos empleos no estarán en el centro de datos, sino en los clientes que construyen sobre él.

Sobre la estrategia multinube en una PyME mexicana, nuestra postura es que es viable solo en su forma ligera. Según el *State of the Cloud Report* 2026 de Flexera, 88 % de las organizaciones ya usa varias nubes, pero el mismo informe calcula que 29 % del gasto en nube no genera un beneficio medible. Ese desperdicio crece cuando se duplican equipos, herramientas y contratos. Un multinube "activo-activo", con la misma aplicación replicada en dos proveedores, le exige a una PyME personal que domine dos plataformas y pagar transferencia entre ellas: AWS cobra 0.09 USD por GB de salida después de los primeros 100 GB, y Google, 0.12 USD por GiB en Norteamérica. Para una empresa de 20 personas eso es caro y riesgoso. Lo razonable es un multinube "natural": correo y ofimática en un SaaS (Microsoft 365 o Google Workspace), la carga principal en un solo proveedor bien elegido y, a lo sumo, los respaldos en otro proveedor barato como protección ante fallas o ante el bloqueo de un proveedor. El incidente de CrowdStrike del 19 de julio de 2024, que dejó fuera de servicio 8.5 millones de equipos Windows, mostró que la diversidad tecnológica sí protege. Pero para una PyME esa protección se consigue mejor con respaldos fuera del proveedor principal y procedimientos de recuperación probados que con dos nubes completas en producción. El multinube completo, con portabilidad mediante contenedores y Terraform, es una herramienta para empresas grandes con equipos de plataforma; para una PyME, la prioridad es dominar un proveedor y conocer su factura.

*Conteo de palabras del ensayo (sin título): 695 palabras*

---

## Conclusiones del equipo

Las tres calculadoras, configuradas con la misma arquitectura en la región de México, dieron totales cercanos: de 199 a 241 USD al mes. El orden se invierte según el componente: Google Cloud gana en cómputo y pierde en base de datos y salida a internet, y Azure gana en salida y pierde en balanceo. Por eso elegir proveedor por «el más barato» sin desglosar es un error. Además, un compromiso de 1 año en el proveedor más caro lo empata con el más barato sin migrar. Las mediciones de latencia confirmaron con datos propios lo que promete el manual: tener la región en Querétaro reduce la latencia entre 69 % y 85 %. También encontramos herramientas del manual que ya no existen (gcping.com) y cifras de 2025 que cambiaron, como el SLA de VM individual de GCP, que hoy es 99.9 %. Leer la fuente vigente es parte del trabajo.

## Referencias

Amazon Web Services. (s. f.-a). *Amazon Bedrock pricing*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/bedrock/pricing/

Amazon Web Services. (s. f.-b). *Amazon CloudFront pricing: Pay-as-you-go*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/cloudfront/pricing/pay-as-you-go/

Amazon Web Services. (s. f.-c). *Amazon CloudWatch pricing*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/cloudwatch/pricing/

Amazon Web Services. (s. f.-d). *Amazon DynamoDB on-demand pricing*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/dynamodb/pricing/on-demand/

Amazon Web Services. (s. f.-e). *Amazon EC2 On-Demand pricing*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/ec2/pricing/on-demand/

Amazon Web Services. (s. f.-f). *Amazon EKS pricing*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/eks/pricing/

Amazon Web Services. (s. f.-g). *Amazon RDS pricing*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/rds/pricing/

Amazon Web Services. (s. f.-h). *Amazon Route 53 pricing*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/route53/pricing/

Amazon Web Services. (s. f.-i). *Amazon S3 pricing*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/s3/pricing/

Amazon Web Services. (s. f.-j). *AWS Free Tier*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/free/

Amazon Web Services. (s. f.-k). *AWS global infrastructure*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/about-aws/global-infrastructure/

Amazon Web Services. (s. f.-l). *AWS Lambda pricing*. Consultado el 15 de diciembre de 2026, de https://aws.amazon.com/lambda/pricing/

Amazon Web Services. (2025, 14 de enero). *AWS launches infrastructure region in Mexico* [Comunicado de prensa]. Nasdaq. Consultado el 15 de diciembre de 2026, de https://www.nasdaq.com/press-release/aws-launches-infrastructure-region-mexico-2025-01-14

Axios. (2024, 24 de julio). *Fortune 500 lost an estimated $5.4B in CrowdStrike outage*. Consultado el 15 de diciembre de 2026, de https://www.axios.com/2024/07/24/fortune-500-crowdstrike-outage-impact

Beastute. (s. f.). *OCI performance SLAs explained for enterprise workloads*. Consultado el 15 de diciembre de 2026, de https://www.beastute.com/blog/performance-service-level-agreements-by-oracle-cloud-infrastructure

CrowdStrike. (2024a, 6 de agosto). *External technical root cause analysis — Channel File 291* [PDF]. Consultado el 15 de diciembre de 2026, de https://crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf

CrowdStrike. (2024b, 20 de julio). *Falcon update for Windows hosts: Technical details*. Consultado el 15 de diciembre de 2026, de https://www.crowdstrike.com/en-us/blog/falcon-update-for-windows-hosts-technical-details/

DatacenterDynamics. (s. f.). *AWS launches $5bn cloud region in Mexico*. Consultado el 15 de diciembre de 2026, de https://datacenterdynamics.com/en/news/aws-launches-5bn-cloud-region-in-mexico

Flexera. (2026, 18 de marzo). *State of the Cloud Report: Cloud entwickelt sich vom Kostenfaktor zum Werttreiber* [Comunicado de prensa]. Consultado el 15 de diciembre de 2026, de https://www.flexera.com/de/about-us/press-center/cloud-entwickelt-sich-vom-kostenfaktor-zum-werttreiber

Google Cloud. (2024, 4 de diciembre). *Google Cloud announces 41st cloud region in Mexico*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/blog/products/infrastructure/google-cloud-announces-41st-cloud-region-in-mexico

Google Cloud. (2026a, 14 de octubre). *Compute Engine service level agreement (SLA)*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/compute/sla

Google Cloud. (2026b, 27 de marzo). *Cloud locations*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/about/locations

Google Cloud. (s. f.-a). *Cloud CDN pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/cdn/pricing

Google Cloud. (s. f.-b). *Cloud DNS pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/dns/pricing

Google Cloud. (s. f.-c). *Cloud Run pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/run/pricing

Google Cloud. (s. f.-d). *Cloud SQL pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/sql/pricing

Google Cloud. (s. f.-e). *Cloud Storage pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/storage/pricing

Google Cloud. (s. f.-f). *Firestore pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/firestore/pricing

Google Cloud. (s. f.-g). *Free cloud features and trial offer*. Consultado el 15 de diciembre de 2026, de https://docs.cloud.google.com/free/docs/free-cloud-features

Google Cloud. (s. f.-h). *General-purpose machine family pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/products/compute/pricing/general-purpose

Google Cloud. (s. f.-i). *Google Cloud Observability pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/stackdriver/pricing

Google Cloud. (s. f.-j). *Google Cloud products*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/products

Google Cloud. (s. f.-k). *Google Kubernetes Engine pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/kubernetes-engine/pricing

Google Cloud. (s. f.-l). *Network pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/vpc/network-pricing

Google Cloud. (s. f.-m). *Vertex AI generative AI pricing*. Consultado el 15 de diciembre de 2026, de https://cloud.google.com/vertex-ai/generative-ai/pricing

Microsoft. (2018, 26 de octubre). *Microsoft completes GitHub acquisition*. Official Microsoft Blog. Consultado el 15 de diciembre de 2026, de https://blogs.microsoft.com/blog/2018/10/26/microsoft-completes-github-acquisition/

Microsoft. (2024, 7 de mayo). *General availability: Microsoft Azure now available from new cloud region in Mexico*. Azure Updates. Consultado el 15 de diciembre de 2026, de https://azure.microsoft.com/de-de/updates/general-availability-microsoft-azure-now-available-from-new-cloud-region-in-mexico/

Microsoft. (2026a, 1 de diciembre). *Service level agreement for Microsoft Online Services (WW)*. Consultado el 15 de diciembre de 2026, de https://www.microsoft.com/licensing/docs/view/Service-Level-Agreements-SLA-for-Online-Services

Microsoft. (2026b, 4 de diciembre). *Use GitHub Actions to connect to Azure with OpenID Connect*. Microsoft Learn. Consultado el 15 de diciembre de 2026, de https://learn.microsoft.com/en-us/azure/developer/github/connect-from-azure-openid-connect

Microsoft. (2026c, 20 de octubre). *Azure Kubernetes Service (AKS) Free, Standard, and Premium pricing tiers*. Microsoft Learn. Consultado el 15 de diciembre de 2026, de https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers

Microsoft. (s. f.-a). *Azure free account*. Consultado el 15 de diciembre de 2026, de https://azure.microsoft.com/en-us/pricing/purchase-options/azure-account

Microsoft. (s. f.-b). *Azure global infrastructure*. Consultado el 15 de diciembre de 2026, de https://azure.microsoft.com/en-us/explore/global-infrastructure/

Microsoft. (s. f.-c). *Azure retail prices API* [Conjunto de datos]. Consultado el 15 de diciembre de 2026, de https://prices.azure.com/api/retail/prices

Microsoft Tech Community. (s. f.). *Announcing extended support for Azure Database for MySQL*. Consultado el 15 de diciembre de 2026, de https://techcommunity.microsoft.com/blog/adformysql/announcing-extended-support-for-azure-database-for-mysql/4442924

Oracle. (s. f.-a). *Always Free resources*. Oracle Cloud Infrastructure Documentation. Consultado el 15 de diciembre de 2026, de https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm

Oracle. (s. f.-b). *Block Volume performance*. Oracle Cloud Infrastructure Documentation. Consultado el 15 de diciembre de 2026, de https://docs.oracle.com/en-us/iaas/Content/Block/Concepts/blockvolumeperformance.htm

Oracle. (s. f.-c). *Configuring CDN for Media Streams*. Oracle Cloud Infrastructure Documentation. Consultado el 15 de diciembre de 2026, de https://docs.oracle.com/en-us/iaas/Content/media-services/mediastreams/configure-cdn.htm

Oracle. (s. f.-d). *Oracle Cloud Infrastructure service level agreement (SLA)*. Consultado el 15 de diciembre de 2026, de https://www.oracle.com/cloud/sla/

Oracle. (2026, 10 de diciembre). *Oracle Cloud price list API* [Conjunto de datos]. Consultado el 15 de diciembre de 2026, de https://apexapps.oracle.com/pls/apex/cetools/api/v1/products/?currencyCode=USD

Oracle. (s. f.-e). *Regions and availability domains*. Oracle Cloud Infrastructure Documentation. Consultado el 15 de diciembre de 2026, de https://docs.oracle.com/en-us/iaas/Content/General/Concepts/regions.htm

TechInsights. (2026, 30 de octubre). *Cloud infrastructure services market: Q3 2026 update* [Datos de Synergy Research Group]. Consultado el 15 de diciembre de 2026, de https://techinsights.com/blog/global-cloud-market-q3-2026-growth

Weston, D. (2024, 20 de julio). *Helping our customers through the CrowdStrike outage*. Official Microsoft Blog. Consultado el 15 de diciembre de 2026, de https://blogs.microsoft.com/blog/2024/07/20/helping-our-customers-through-the-crowdstrike-outage/

Amazon Web Services. (2026). *AWS Pricing Calculator*. https://calculator.aws/. Consultado el 15 de diciembre de 2026.

Google Cloud. (2026). *Google Cloud Pricing Calculator*. https://cloud.google.com/products/calculator. Consultado el 15 de diciembre de 2026.

Microsoft. (2026). *Calculadora de precios de Azure*. https://azure.microsoft.com/es-mx/pricing/calculator/. Consultado el 15 de diciembre de 2026.

Microsoft. (2026). *Compare Microsoft Exchange Online plans*. https://www.microsoft.com/en-us/microsoft-365/exchange/compare-microsoft-exchange-online-plans. Consultado el 15 de diciembre de 2026.

Azure Speed Test. (2026). *Azure latency test*. https://www.azurespeed.com/Azure/Latency. Consultado el 15 de diciembre de 2026.

cloudping.info. (2026). *HTTP ping to cloud provider regions*. https://www.cloudping.info/. Consultado el 15 de diciembre de 2026.

## Uso de IA

| Herramienta | Para qué |
|---|---|
| Claude | Consulta e investigación sobre las herramientas y servicios usados . |

## Contribución

| Integrante | Qué hizo |
|---|---|
| vec70rr (Hernández Ramírez Lizandro) | Actividades 1 a 5: tabla de equivalencias, las tres calculadoras con el análisis de ahorro y de compromisos, análisis de SLAs, capturas de regiones, mediciones de latencia (`latencia.py`), plan de migración con su estimación y ensayo |
| Another_Player (González Tetuán Héctor David) | *(por completar)* |
| 3nd3r-64 (Hernández Vargas Uriel Yair) | *(por completar)* |
