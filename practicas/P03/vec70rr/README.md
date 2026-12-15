# Práctica 3 — Modelos de servicio y modelos de despliegue en la nube

| | |
|---|---|
| **Institución** | Instituto Politécnico Nacional · Escuela Superior de Cómputo |
| **Unidad de aprendizaje** | Sistemas Distribuidos · grupo 7CV1 · semestre 27/1 |
| **Alumno** | Hernández Ramírez Lizandro (`vec70rr`) |
| **Proveedores usados** | Google Cloud (proyecto `blog-cms-7cv1-vec70rr`, crédito de prueba) y Azure for Students |
| **Entrega** | Este archivo y su versión PDF `P3_HernandezRamirezLizandro_7CV1.pdf` (misma carpeta) |

> Reporte individual. Las capturas están en [`evidencias/P03/`](../../../evidencias/P03/) con el nombre
> `P03_<actividad>_<proveedor>_<servicio>_vec70rr.png`; cada captura de consola lleva abajo una
> franja roja con su anotación. El código de la función de la actividad 4 está en [`funcion/`](funcion/).

---

## Actividad 1: Investigación y mapa conceptual de modelos de servicio

El NIST definió en 2011 solo tres modelos de servicio (IaaS, PaaS y SaaS) y cuatro de despliegue (Mell y Grance, 2011). Los otros cinco modelos de esta actividad (FaaS, CaaS, DBaaS, AIaaS y XaaS) no son categorías del NIST: son nombres comerciales para ofertas que, técnicamente, caen dentro de alguno de los tres originales o entre dos de ellos. Por eso los ordeno según cuánto de la pila administra el proveedor.

### 1.1 Investigación de los ocho modelos

| Modelo | Definición | Proveedor gestiona / usuario gestiona | Servicios reales (distintos proveedores) | Mejor caso de uso | Limitación |
| ----- | ----- | ----- | ----- | ----- | ----- |
| **IaaS** | Renta de cómputo, almacenamiento y red virtualizados por hora o por segundo. | **Proveedor:** centro de datos, hardware, red física e hipervisor. **Usuario:** sistema operativo, parches, middleware, *runtime*, aplicación, datos y firewall de la VM. | Amazon EC2, Azure Virtual Machines, Google Compute Engine, OCI Compute | Migrar tal cual (*lift and shift*) un sistema heredado que necesita un SO o configuración específicos. | El usuario sigue siendo administrador de sistemas: si no parcha el SO o deja un puerto abierto, la falla es suya. |
| **PaaS** | Plataforma donde subo el código y el proveedor se encarga de compilarlo, desplegarlo y escalarlo. | **Proveedor:** todo lo de IaaS más SO, *runtime*, balanceo y escalado. **Usuario:** código, configuración de la app y datos. | Azure App Service, Google App Engine, AWS Elastic Beanstalk, Render | Aplicación web estándar (API REST, sitio con backend) de un equipo pequeño sin personal de operaciones. | Dependencia del proveedor (*lock-in*): versiones de lenguaje y límites los decide él. Ejemplo: en febrero de 2026 Salesforce anunció que Heroku entraba en un modelo de «ingeniería de sostenimiento» y que los contratos empresariales nuevos solo se ofrecerían «en casos limitados» (Heroku, 2026); quien depende de esa plataforma no decide su futuro. |
| **SaaS** | Aplicación terminada que se usa desde el navegador o una app y se paga por usuario o suscripción. | **Proveedor:** toda la pila, incluida la aplicación. **Usuario:** sus datos, sus usuarios y la configuración funcional (permisos, flujos). | Microsoft 365, Google Workspace, Salesforce Sales Cloud, Amazon Connect | Correo, ofimática, CRM o centro de contacto: funciones que no diferencian al negocio. | Personalización limitada y los datos quedan en el formato del proveedor; migrar a otro SaaS cuesta. |
| **FaaS** | Funciones cortas que se ejecutan solo cuando ocurre un evento (petición HTTP, archivo subido, mensaje en cola); se cobra por invocación y tiempo de ejecución. | **Proveedor:** servidores, SO, *runtime*, escalado automático (incluso a cero). **Usuario:** el código de cada función, sus permisos y los *triggers*. | AWS Lambda, Azure Functions, Google Cloud Run functions (antes Cloud Functions; renombrado en agosto de 2024, Google Cloud, 2024b) | Procesar eventos esporádicos: redimensionar una imagen al subirla a un *bucket*, un *webhook* o una tarea programada. | Arranque en frío (*cold start*), tiempo máximo de ejecución y dificultad para depurar flujos repartidos en muchas funciones. |
| **CaaS** | Ejecución y orquestación gestionada de contenedores, normalmente con Kubernetes. | **Proveedor:** plano de control de Kubernetes, actualizaciones del clúster y, en modos *autopilot*/Fargate, también los nodos. **Usuario:** imágenes, manifiestos (Deployments, Services, Ingress), escalado de la app y datos. | Amazon EKS, Azure Kubernetes Service (AKS), Google Kubernetes Engine (GKE), Red Hat OpenShift | Sistemas de varios servicios que deben ser portables entre nubes. Es lo que usamos en el proyecto del equipo (Blog/CMS multiusuario en GKE, región `northamerica-south1`). | Curva de aprendizaje alta; un clúster mal dimensionado cuesta aunque no tenga tráfico. |
| **DBaaS** | Base de datos administrada: el proveedor instala, respalda, replica y actualiza el motor. | **Proveedor:** servidores, motor, parches, respaldos automáticos, réplicas y *failover*. **Usuario:** esquema, consultas, índices, usuarios y datos. | Amazon RDS / Aurora, Azure SQL Database / Cosmos DB, Google Cloud SQL / AlloyDB, MongoDB Atlas | Cualquier app que necesite una base relacional o NoSQL confiable sin un DBA de tiempo completo. | Menos control fino (parámetros del motor, extensiones) y costo alto si se sobredimensiona; mover terabytes fuera tiene costo de salida. |
| **AIaaS** | Modelos de IA (lenguaje, visión, voz) o plataformas de entrenamiento consumidos por API o consola. | **Proveedor:** GPUs/TPUs, el modelo base, su servicio y escalado. **Usuario:** *prompts*, datos de ajuste (*fine-tuning*), integración en su app y control de lo que envía. | Amazon Bedrock, Azure OpenAI, Google Vertex AI, OpenAI API | Agregar capacidades de IA generativa (resúmenes, *chatbots*, extracción de datos) sin comprar GPUs. | Costo variable por *token*, salidas no deterministas y riesgo de enviar datos personales a un tercero. Flexera (2026) reporta que 53 % de los líderes cloud ve la seguridad y el cumplimiento como su principal reto en IA. |
| **XaaS** | «Todo como servicio»: término paraguas para cualquier capacidad de TI vendida por suscripción. | Depende de la variante; la regla común es que el proveedor opera la capacidad y el usuario la consume y configura. | DRaaS: Azure Site Recovery, AWS Elastic Disaster Recovery. SECaaS: CrowdStrike Falcon, Zscaler. HaaS: Dell APEX | Convertir gastos de capital (comprar equipo) en gasto operativo mensual para funciones de soporte: respaldo, seguridad, red. | Muchos contratos con muchos proveedores: facturación y gobernanza se fragmentan. |

### 1.2 Mapa conceptual

```mermaid
flowchart TB
    XAAS["XaaS: todo como servicio<br/>(paraguas de toda oferta cloud;<br/>incluye DRaaS, SECaaS, NaaS, HaaS)"]

    subgraph ESCALA["Progresión de abstracción: hacia abajo, el proveedor gestiona más"]
        direction TB
        ONP["On-premises<br/>el usuario gestiona todo"]
        IAAS["IaaS<br/>VM, disco, red"]
        CAAS["CaaS<br/>contenedores + Kubernetes"]
        PAAS["PaaS<br/>runtime gestionado"]
        FAAS["FaaS<br/>funciones por evento"]
        SAAS["SaaS<br/>aplicación terminada"]
        ONP --> IAAS --> CAAS --> PAAS --> FAAS --> SAAS
    end

    DBAAS["DBaaS<br/>PaaS especializado en datos"]
    AIAAS["AIaaS<br/>de plataforma (Vertex AI) a API lista (OpenAI API)"]

    PAAS -. "especialización" .-> DBAAS
    PAAS -. "plataforma de ML" .-> AIAAS
    AIAAS -. "modelo vía API se parece a" .-> SAAS
    IAAS -. "GPUs rentadas" .-> AIAAS

    XAAS --- ESCALA
    XAAS --- DBAAS
    XAAS --- AIAAS
```

**Explicación.** La columna central responde la primera pregunta: de IaaS a SaaS el proveedor va absorbiendo capas (hardware → SO → *runtime* → escalado → aplicación) y el usuario pierde control pero gana velocidad. Las dos preguntas siguientes tienen respuesta menos limpia. CaaS queda entre IaaS y PaaS porque el proveedor opera Kubernetes, pero yo sigo definiendo la imagen y la red del contenedor. FaaS queda entre PaaS y SaaS: ni siquiera veo un servidor o un proceso continuo, solo mi función. DBaaS no está en la escala sino que sale de PaaS: es una plataforma gestionada para un solo tipo de *runtime*, el motor de base de datos. AIaaS abarca un rango: rentar GPUs para entrenar es casi IaaS, una plataforma como Vertex AI es PaaS, y una API de modelo listo se consume como SaaS. Por último, XaaS no es un escalón sino el contenedor de todos: cualquier modelo anterior (y otros como DRaaS o SECaaS) es un caso particular de «X como servicio».

### 1.3 Tabla comparativa

| Modelo | Tú gestionas | Proveedor gestiona | Ejemplo AWS | Ejemplo Azure | Ejemplo GCP |
| ----- | ----- | ----- | ----- | ----- | ----- |
| **IaaS** | SO, parches, middleware, *runtime*, app, datos, reglas de firewall | Centro de datos, hardware, red física, hipervisor | Amazon EC2 | Azure Virtual Machines | Compute Engine |
| **PaaS** | Código, configuración de la app, datos | Lo anterior + SO, *runtime*, despliegue, balanceo, escalado | AWS Elastic Beanstalk | Azure App Service | App Engine |
| **SaaS** | Datos, usuarios, permisos y configuración funcional | Toda la pila, incluida la aplicación | Amazon Connect | Microsoft 365 / Dynamics 365 (nube de Microsoft) | Google Workspace |
| **FaaS** | Código de cada función, *triggers*, permisos | Servidores, SO, *runtime*, escalado a cero, cobro por invocación | AWS Lambda | Azure Functions | Cloud Run functions |
| **CaaS** | Imágenes de contenedor, manifiestos, escalado de la app, datos | Plano de control de Kubernetes, actualizaciones y (en modo gestionado) nodos | Amazon EKS / ECS con Fargate | Azure Kubernetes Service (AKS) | Google Kubernetes Engine (GKE) |
| **DBaaS** | Esquema, consultas, índices, usuarios, datos | Motor, parches, respaldos, réplicas, *failover* | Amazon RDS / Aurora | Azure SQL Database / Cosmos DB | Cloud SQL / AlloyDB |
| **AIaaS** | *Prompts*, datos de ajuste, integración, control de datos enviados | Infraestructura GPU/TPU, modelos base, servicio y escalado | Amazon Bedrock | Azure OpenAI | Vertex AI |

**Nota sobre cifras del manual.** La tabla 3.1 del manual cita cifras de mercado por modelo (IaaS 83.6 mil millones de dólares, SaaS 247.2 mil millones, DBaaS 23.84 mil millones, CAGR de AIaaS de 40–48 %) sin indicar la fuente, así que no las pude verificar en una fuente primaria y no las uso. Sí verifiqué: 82 % de los usuarios de contenedores corre Kubernetes en producción (CNCF, 2026), más de 70 % de los clientes de AWS que monitorea Datadog usa al menos un servicio *serverless* (Datadog, s. f.) y Heroku anunció su modelo de sostenimiento en febrero de 2026 (Heroku, 2026); la frase del manual «Heroku en declive» es una lectura de ese anuncio, no un dato medido. El dato de Datadog es de su reporte actualizado en agosto de 2023; no encontré una edición más reciente.

---

## Actividad 2: Análisis comparativo de modelos de despliegue

El NIST reconoce cuatro modelos de despliegue: privado, comunitario, público e híbrido (Mell y Grance, 2011). Multi-cloud, distribuido, edge y soberano no son categorías del NIST; son respuestas a problemas que aparecieron después (dependencia de un solo proveedor, latencia, leyes de datos).

### 2.1 Fichas de los ocho modelos

#### Nube pública

- **Definición:** Infraestructura de un proveedor que muchos clientes comparten (multiinquilino) y que cualquiera puede rentar con una tarjeta o un convenio; cada quien paga lo que consume.
- **Ventajas:** No hay inversión inicial; capacidad casi ilimitada; cientos de servicios gestionados listos; regiones en todo el mundo, incluida Querétaro.
- **Desventajas:** El costo puede crecer sin control (Flexera, 2026, reporta que 85 % de las organizaciones considera la gestión del gasto su mayor reto); dependencia del proveedor; el usuario no controla dónde exactamente corre el hardware dentro de la región.
- **A quién beneficia:** *Startups*, equipos pequeños y empresas con demanda variable o estacional.
- **Ejemplo real:** El proyecto de mi equipo (Blog/CMS multiusuario) corre en GKE y Cloud Storage en la región `northamerica-south1` de Google Cloud en Querétaro, abierta el 4 de diciembre de 2024 (Google Cloud, 2024a).

#### Nube privada

- **Definición:** Infraestructura con modelo de autoservicio y automatización de nube, pero dedicada a una sola organización, en su propio centro de datos o en uno rentado.
- **Ventajas:** Control total del hardware, la red y la ubicación de los datos; costo predecible para cargas estables; aislamiento físico.
- **Desventajas:** Requiere inversión de capital y personal especializado; la capacidad es finita; se queda atrás en servicios gestionados (IA, bases de datos) frente a la pública.
- **A quién beneficia:** Bancos, gobierno, defensa y organizaciones con cargas grandes y estables.
- **Ejemplo real:** CERN opera una de las nubes OpenStack más grandes del mundo para procesar los datos del LHC; también Nutanix y VMware Cloud Foundation se usan como base de nubes privadas corporativas.

#### Nube híbrida

- **Definición:** Combinación de infraestructura privada (o local) y nube pública que se administran como un solo entorno, de modo que las cargas y los datos pueden moverse o conectarse entre ambas.
- **Ventajas:** Lo sensible o heredado se queda en casa y lo elástico se va a la pública; permite migrar por etapas; aprovecha inversiones ya hechas.
- **Desventajas:** Es la arquitectura más difícil de operar: dos modelos de seguridad, red y costos; necesita herramientas de gestión unificada.
- **A quién beneficia:** Empresas medianas y grandes con sistemas heredados y datos regulados (salud, banca, manufactura).
- **Ejemplo real:** Es la arquitectura dominante: 73 % de las organizaciones encuestadas por Flexera (2026) opera entornos híbridos, tres puntos más que el año anterior. Herramientas típicas: AWS Outposts, Azure Arc y Google Distributed Cloud.

#### Multi-cloud

- **Definición:** Uso simultáneo de servicios de dos o más proveedores de nube pública, ya sea por estrategia o porque cada área eligió uno distinto.
- **Ventajas:** Menor dependencia de un solo proveedor; se elige el mejor servicio de cada uno; resiliencia ante caídas regionales; mejor posición para negociar precios.
- **Desventajas:** Más complejidad, varias consolas y modelos de permisos, costos de transferencia de datos entre nubes y equipos que deben dominar varias plataformas.
- **A quién beneficia:** Empresas grandes, empresas que crecieron por adquisiciones y proveedores de software que deben estar donde están sus clientes.
- **Ejemplo real:** Oracle AI Database@Google Cloud, que pone bases de datos Oracle (Exadata) dentro de la región de Google Cloud en Querétaro, se anunció como disponible en México el 27 de octubre de 2026, con Banco Actinver como cliente (Oracle, 2026). A escala personal, yo uso Google Cloud para el proyecto del equipo y Azure for Students (región Mexico Central) para las prácticas.

#### Nube distribuida

- **Definición:** Servicios de un proveedor de nube pública que se ejecutan en varias ubicaciones físicas fuera de sus regiones principales (centros de datos del cliente, ciudades, operadores), pero que el proveedor sigue operando y gestionando desde un solo plano de control.
- **Ventajas:** Mismas APIs y herramientas que la nube pública con los datos o el cómputo en el lugar requerido; el proveedor se encarga de actualizar y operar.
- **Desventajas:** Catálogo de servicios más pequeño que en una región completa; contratos y hardware costosos; dependencia fuerte de un solo proveedor.
- **A quién beneficia:** Organizaciones que necesitan nube pública pero con requisitos de ubicación o latencia: gobiernos, telecomunicaciones, industria.
- **Ejemplo real:** AWS abrió Local Zones en Querétaro en 2023, antes de su región completa (Amazon, 2025); también Oracle Dedicated Region y Azure Local siguen este modelo.

#### Edge computing

- **Definición:** Procesar los datos cerca de donde se generan (fábrica, antena celular, tienda, vehículo) en lugar de mandarlos a una región lejana, y enviar a la nube solo lo resumido.
- **Ventajas:** Latencia de pocos milisegundos; funciona aunque se caiga el enlace; reduce el ancho de banda y lo que sale del sitio.
- **Desventajas:** Muchos equipos repartidos que hay que mantener, actualizar y proteger físicamente; recursos limitados en cada nodo.
- **A quién beneficia:** Manufactura, telecomunicaciones, comercio minorista, salud y transporte.
- **Ejemplo real:** AWS Wavelength (cómputo dentro de la red 5G de operadores como Verizon), Azure Local y Google Distributed Cloud Edge.

#### Nube soberana

- **Definición:** Nube cuyos datos, operación y personal quedan bajo la jurisdicción de un país o bloque, de forma que ninguna ley extranjera pueda obligar a entregar los datos ni cortar el servicio.
- **Ventajas:** Cumplimiento de leyes de residencia de datos y de seguridad nacional; reduce el riesgo geopolítico.
- **Desventajas:** Más cara; menos servicios o servicios que llegan después; la soberanía real depende de quién opera y de quién es dueño del software.
- **A quién beneficia:** Gobiernos, defensa, sector salud y financiero en jurisdicciones con leyes estrictas (sobre todo la Unión Europea).
- **Ejemplo real:** AWS European Sovereign Cloud, disponible desde el 15 de enero de 2026 en Brandeburgo, Alemania, separada del resto de regiones de AWS y operada gradualmente solo por residentes de la UE (Amazon, 2026).

#### Nube comunitaria

- **Definición:** Infraestructura compartida por varias organizaciones con los mismos requisitos (regulación, misión o seguridad), que se reparten su costo y su gobierno.
- **Ventajas:** Costo dividido; cumplimiento diseñado para el sector; facilita colaborar entre organizaciones parecidas.
- **Desventajas:** Gobierno compartido lento; pocas opciones de proveedor; hoy suele absorberse en ofertas soberanas o sectoriales.
- **A quién beneficia:** Dependencias de gobierno, universidades y centros de investigación, consorcios de salud.
- **Ejemplo real:** AWS GovCloud (US), reservada a agencias de gobierno de EE. UU. y sus contratistas; en investigación, federaciones académicas como la EGI Federated Cloud en Europa.

### 2.2 Preguntas

**a) ¿Por qué una empresa mexicana del sector salud podría preferir una nube híbrida en lugar de una nube pública?**

Porque sus datos más valiosos son, por ley, los más delicados. La nueva Ley Federal de Protección de Datos Personales en Posesión de los Particulares (publicada en el DOF el 20 de marzo de 2025, última reforma del 14 de noviembre de 2025) define como dato sensible el «estado de salud presente o futuro» y la información genética (art. 2, fr. VI), exige consentimiento expreso y por escrito para tratarlos (art. 8) y obliga a medidas de seguridad acordes con «la sensibilidad de los datos» (art. 18) (Cámara de Diputados, 2025). Un hospital no puede delegar esa responsabilidad: aunque el proveedor de nube sea su «persona encargada», el responsable ante la Secretaría Anticorrupción y Buen Gobierno (la autoridad que sustituyó al INAI) sigue siendo el hospital. Además, un hospital tiene sistemas heredados (expediente clínico, PACS de imagenología, equipo médico conectado) que no se migran fácilmente, y estudios de imagen de varios gigabytes que conviene tener cerca. Con una nube híbrida mantiene el expediente y las imágenes en infraestructura propia o dedicada, y usa la pública para lo que sí aprovecha su elasticidad: portal de citas, analítica con datos anonimizados, respaldo cifrado o modelos de IA. No es una posición minoritaria: 73 % de las organizaciones encuestadas en 2026 ya opera de forma híbrida (Flexera, 2026). La desventaja es que operar dos entornos exige más personal y una gestión de seguridad unificada, pero para salud ese costo suele ser menor que el riesgo legal y reputacional.

**b) ¿Qué ventaja tiene el modelo multi-cloud sobre depender de un solo proveedor? ¿Cuál es su principal desafío?**

La ventaja principal es no quedar a merced de las decisiones de un solo proveedor: precios, cambios de catálogo, caídas regionales o el retiro de un producto. El caso de Heroku lo ilustra: en febrero de 2026 Salesforce lo pasó a «ingeniería de sostenimiento» y restringió los contratos empresariales nuevos (Heroku, 2026), y quien había construido todo sobre esa plataforma ahora tiene que planear una migración que no eligió. Multi-cloud también permite tomar lo mejor de cada uno; por ejemplo, Banco Actinver usa bases de datos Oracle dentro de Google Cloud en Querétaro (Oracle, 2026). La adopción sigue subiendo, aunque Flexera (2026) advierte que con frecuencia es «involuntaria»: cada área contrata su nube sin una estrategia común. Ahí está el principal desafío: la complejidad operativa. Cada proveedor tiene su modelo de identidad, red, facturación y nombres de servicios; mover datos entre nubes cuesta (tarifas de salida); y el equipo necesita dominar varias plataformas. Por eso se usan capas de abstracción como Kubernetes (82 % de los usuarios de contenedores ya lo corre en producción según CNCF, 2026) e infraestructura como código con Terraform u OpenTofu. Si esa capa no existe, multi-cloud se vuelve dos o tres veces el trabajo sin el beneficio de la portabilidad.

**c) Con la apertura de regiones de AWS, Azure, GCP y Alibaba en Querétaro, ¿qué implicaciones tiene para la soberanía de datos en México? ¿Será suficiente para cumplir con la LFPDPPP?**

Primero corrijo las fechas del manual con las fuentes oficiales: Oracle fue el primero, en junio de 2022 (Oracle, 2022); Azure abrió Mexico Central en mayo de 2024 (Microsoft, 2024); Google Cloud abrió el 4 de diciembre de 2024 (Google Cloud, 2024a); AWS abrió Mexico (Central) el 14 de enero de 2025 con un compromiso de más de 5,000 millones de dólares a 15 años (Amazon, 2025), y Alibaba Cloud lanzó su región el 18 de febrero de 2025, con una sola zona de disponibilidad (Alibaba Cloud, 2025). La implicación positiva es la **residencia de datos**: una empresa mexicana ya puede tener sus datos físicamente en el país con menor latencia, algo que antes exigía irse a Texas o Virginia. Pero residencia no es soberanía. Estas regiones las operan empresas con sede en EE. UU. o China, sujetas a leyes de su país (por ejemplo, la CLOUD Act estadounidense) que pueden obligarlas a entregar datos aunque estén en Querétaro. Europa lo entendió así y por eso AWS tuvo que crear una nube aparte, con entidad y personal europeos (Amazon, 2026). En cuanto a la LFPDPPP de 2025, la ley **no exige** que los datos se guarden en México: regula al responsable, no la ubicación. Permite transferencias nacionales e internacionales con consentimiento o en los supuestos del art. 36, y al proveedor de nube lo trata como «persona encargada», que procesa datos por cuenta del responsable (art. 2, fr. XII). Además, la nueva ley no tiene un artículo específico sobre cómputo en la nube (Cámara de Diputados, 2025). Por eso, elegir una región en Querétaro **no basta** para cumplir: el responsable sigue obligado a tener aviso de privacidad, consentimiento (expreso para datos sensibles), medidas de seguridad, contrato con el proveedor que lo obligue a la confidencialidad (art. 20) y aviso inmediato de vulneraciones (art. 19). La región local ayuda a cumplir y simplifica auditorías, pero el cumplimiento depende de cómo se configura y contrata el servicio, no de dónde está el edificio.

**d) ¿En qué escenarios el edge computing ofrece ventajas sobre el cloud centralizado? Menciona al menos dos industrias.**

El edge gana cuando la respuesta tiene que llegar en milisegundos, cuando el enlace no es confiable o cuando mandar todos los datos crudos a la nube es caro o no está permitido. **Manufactura:** en el Bajío hay plantas automotrices y aeroespaciales donde una cámara de inspección de calidad genera video continuo; procesarlo en un servidor de la planta permite detener la línea al instante, mientras que a la nube solo se mandan los defectos y las métricas. Si se cae internet, la línea sigue funcionando. **Salud:** un monitor de paciente o un equipo de imagen que detecta una anomalía no puede depender de la ida y vuelta a una región; el análisis local da la alerta inmediata y, de paso, el dato sensible sale menos del hospital, lo que ayuda con el art. 18 de la LFPDPPP. **Telecomunicaciones y comercio:** los operadores ponen cómputo en sus centrales 5G (AWS Wavelength es el ejemplo de este modelo) y las tiendas usan cómputo local para cobro sin cajero o inventario por visión. Incluso dentro de México hay un punto intermedio: AWS instaló Local Zones en Querétaro en 2023 (Amazon, 2025), lo cual acerca cómputo a la industria sin llegar a ser edge en la planta. Para cargas sin requisitos de latencia, como reportes nocturnos o entrenamiento de modelos, la nube centralizada sigue siendo más barata y sencilla.

---

## Actividad 3: Exploración práctica de proveedores cloud

Exploré las consolas de **Google Cloud** (proyecto del equipo) y **Azure for Students** (suscripción del IPN). Son 16 capturas: el panel de inicio y un servicio de cada modelo en cada proveedor, más el selector de regiones con México. Solo abrí las páginas; no habilité APIs ni creé recursos en esta actividad.

| Modelo | Google Cloud | Azure | Capa gratuita (GCP / Azure) | Para qué lo usaría en un proyecto real |
|---|---|---|---|---|
| IaaS | Compute Engine | Virtual Machines | 1 e2-micro al mes solo en regiones de EE. UU. / 750 h al mes de B1s, B2pts o B2ats el primer año | Un servidor con control total del SO, p. ej. una VM con nginx o un sistema heredado |
| PaaS | Cloud Run | App Service | 2 M solicitudes al mes / plan F1 (60 min de CPU al día) | Publicar el gateway o una API del blog sin operar servidores |
| FaaS | Cloud Run functions | Azure Functions | 2 M invocaciones al mes (cuota de Cloud Run) / 1 M ejecuciones al mes en el plan de consumo | Redimensionar las portadas al subirlas o notificar a un autor cuando recibe un comentario |
| CaaS | Google Kubernetes Engine | Azure Kubernetes Service | Crédito de 74.40 USD al mes que cubre el plano de control de un clúster zonal / plano de control gratis en el nivel Free (sin SLA) | Lo que usa el proyecto del equipo: 3 microservicios con réplicas, HPA y PDB |
| DBaaS | Cloud SQL | Azure SQL Database | Sin capa permanente (prueba de 30 días) / 100 000 vCore-segundos al mes por base de datos | PostgreSQL gestionado con respaldos y alta disponibilidad en lugar de operarlo dentro del clúster |
| AIaaS | Vertex AI (hoy «Plataforma de Gemini») | Azure OpenAI en Microsoft Foundry | Pago por token / pago por token | Resumir publicaciones o moderar comentarios con un modelo de lenguaje |
| Región de México | `northamerica-south1` (Querétaro) | Mexico Central (Querétaro) | — | Menor latencia y residencia de los datos en el país |

| # | Captura | Qué muestra |
|---|---|---|
| 1 | ![](../../../evidencias/P03/P03_A3_gcp_inicio_vec70rr.png) | Google Cloud: panel de inicio del proyecto |
| 2 | ![](../../../evidencias/P03/P03_A3_gcp_iaas-compute-engine_vec70rr.png) | IaaS: Compute Engine |
| 3 | ![](../../../evidencias/P03/P03_A3_gcp_paas-cloud-run_vec70rr.png) | PaaS: Cloud Run |
| 4 | ![](../../../evidencias/P03/P03_A3_gcp_faas-functions_vec70rr.png) | FaaS: «Escribir una función» en Cloud Run |
| 5 | ![](../../../evidencias/P03/P03_A3_gcp_caas-gke_vec70rr.png) | CaaS: GKE |
| 6 | ![](../../../evidencias/P03/P03_A3_gcp_dbaas-cloud-sql_vec70rr.png) | DBaaS: Cloud SQL |
| 7 | ![](../../../evidencias/P03/P03_A3_gcp_aiaas-vertex-ai_vec70rr.png) | AIaaS: Vertex AI / Gemini |
| 8 | ![](../../../evidencias/P03/P03_A3_gcp_region-mexico_vec70rr.png) | Selector de región con `northamerica-south1 (México)` |
| 9 | ![](../../../evidencias/P03/P03_A3_azure_inicio_vec70rr.png) | Azure: página de inicio del portal |
| 10 | ![](../../../evidencias/P03/P03_A3_azure_iaas-virtual-machines_vec70rr.png) | IaaS: Virtual Machines |
| 11 | ![](../../../evidencias/P03/P03_A3_azure_paas-app-service_vec70rr.png) | PaaS: App Service |
| 12 | ![](../../../evidencias/P03/P03_A3_azure_faas-functions_vec70rr.png) | FaaS: Azure Functions |
| 13 | ![](../../../evidencias/P03/P03_A3_azure_caas-aks_vec70rr.png) | CaaS: Centro de Kubernetes (AKS) |
| 14 | ![](../../../evidencias/P03/P03_A3_azure_dbaas-sql-database_vec70rr.png) | DBaaS: Azure SQL Database |
| 15 | ![](../../../evidencias/P03/P03_A3_azure_aiaas-openai_vec70rr.png) | AIaaS: Azure OpenAI en Microsoft Foundry |
| 16 | ![](../../../evidencias/P03/P03_A3_azure_region-mexico_vec70rr.png) | Selector de región con `(Mexico) Mexico Central` |

**Observaciones.** En las dos consolas el modelo FaaS ya no es un producto aparte. En Google Cloud, «Cloud Functions» redirige a Cloud Run, donde una función es un servicio más («Escribir una función»). En Azure, las funciones son un tipo de App Service. La IA también cambió de nombre: Vertex AI aparece como «Plataforma de Gemini» y Azure OpenAI vive dentro de Microsoft Foundry.

## Actividad 4: Creación de un recurso en la nube (opción B, FaaS)

Creé una **función HTTP en Python 3.12 con Cloud Run functions**, en la región de México (`northamerica-south1`). Recibe el parámetro `nombre` y devuelve un JSON con el nombre, la fecha y hora de la Ciudad de México, el proveedor y un mensaje de bienvenida. La desplegué con `gcloud` (fuente → Buildpacks → contenedor) y la revisé en la consola. Al final la borré junto con todo lo que el despliegue creó.

| Paso | Qué hice | Evidencia |
|---|---|---|
| 1 | Código de la función (`funcion/main.py`) y dependencias (`functions-framework`) | `P03_A4_01_codigo.png` |
| 2 | Habilitar las APIs de Cloud Run y Cloud Build | `P03_A4_02_apis.png` |
| 3 | Desplegar con `gcloud run deploy bienvenida --source funcion --function bienvenida --base-image python312 --region northamerica-south1 --allow-unauthenticated --max-instances 1`, y probar con `curl` | `P03_A4_03_despliegue.png` |
| 4 | Revisar la función en la consola (pestaña Fuente) | `P03_A4_04_consola_codigo.png` |
| 5 | Disparador HTTP: ingress «Todo», URL HTTPS pública e invocador `allUsers` | `P03_A4_05_consola_trigger.png`, `P03_A4_05b_consola_seguridad.png` |
| 6 | Invocar desde el navegador con `?nombre=Lizandro Hernández` | `P03_A4_06_navegador_json.png` |
| 7 | Borrar el servicio, el repositorio de Artifact Registry, el bucket del código fuente y el permiso temporal; verificar que todo quedó en 0 y que la URL responde 404 | `P03_A4_07_eliminacion.png` |
| 8 | Comprobar en la consola que la lista de servicios quedó vacía | `P03_A4_08_consola_eliminada.png` |

![Código](../../../evidencias/P03/P03_A4_01_codigo.png)
![APIs](../../../evidencias/P03/P03_A4_02_apis.png)
![Despliegue](../../../evidencias/P03/P03_A4_03_despliegue.png)
![Consola: fuente](../../../evidencias/P03/P03_A4_04_consola_codigo.png)
![Consola: disparador HTTP](../../../evidencias/P03/P03_A4_05_consola_trigger.png)
![Consola: seguridad](../../../evidencias/P03/P03_A4_05b_consola_seguridad.png)
![Resultado JSON en el navegador](../../../evidencias/P03/P03_A4_06_navegador_json.png)
![Eliminación](../../../evidencias/P03/P03_A4_07_eliminacion.png)
![Consola después de borrar](../../../evidencias/P03/P03_A4_08_consola_eliminada.png)

**Problema y solución.** El primer despliegue falló en la compilación y el registro no mostraba ningún error. La causa estaba en el endurecimiento del proyecto (Fase 5): Cloud Build usa la cuenta de servicio predeterminada de Compute, y a esa cuenta le habíamos quitado el rol Editor. Le asigné solo el rol mínimo de compilación, `roles/run.builder`, mientras duró la práctica, y lo retiré en el paso 7. Así comprobé que el modelo de mínimo privilegio funciona: un servicio que nadie autorizó no puede construir nada.

**Costo.** La función usó un solo contenedor, con un máximo de una instancia y unas cuantas invocaciones. Todo entra en la capa gratuita de Cloud Run (2 M solicitudes al mes) y de Cloud Build. El cargo es de centavos y se paga con el crédito de prueba.

---

## Actividad 5: Análisis del mercado cloud y reflexión

### La nube que aprendí y la que está llegando

Al empezar esta práctica creía que el mercado de la nube ya estaba decidido entre tres empresas; los datos recientes dicen otra cosa. Según Synergy Research Group, en el tercer trimestre de 2026 el gasto mundial en servicios de infraestructura cloud llegó a 167.7 mil millones de dólares, 55 % más que un año antes (TechInsights, 2026). AWS sigue al frente con 26 %, Microsoft tiene 19 % y Google 16 %. Los tres juntos aún concentran 61 %, pero AWS perdió tres puntos en un año y Google ganó tres (CRN, 2026). Todo 2025 sumó 419 mil millones (Synergy Research Group, 2026a).

Lo que más me sorprendió es quién viene detrás. Oracle ya tiene 4 %, al nivel de Alibaba, y en el top 10 aparecen empresas que no son nubes tradicionales: SpaceX/xAI con 3 % y Anthropic y CoreWeave con 2 % cada una (CRN, 2026). CoreWeave es el ejemplo de *neocloud*: no ofrece cientos de servicios, renta GPU a quien entrena modelos. Synergy reporta que los *neoclouds* superaron los 25 mil millones de dólares en 2025 y proyecta cerca de 400 mil millones para 2031 (Synergy Research Group, 2026b). El mercado ya no se reparte solo por quién tiene más servicios, sino por quién tiene capacidad de cómputo para IA.

Ese es el segundo punto: la IA generativa está reescribiendo el negocio. Synergy calcula que el mercado creció 185 % desde el lanzamiento de ChatGPT y que los servicios específicos de IA ya son cerca de un tercio del total (TechInsights, 2026). La razón por la que Microsoft anunció en enero de 2025 una inversión de unos 80 mil millones de dólares en centros de datos para IA en su año fiscal 2025 (Smith, 2025) es que la demanda superaba su capacidad. Esa cifra ya quedó corta: en el trimestre de julio a septiembre de 2026 gastó 45.2 mil millones en uno solo, Azure creció 48 % y su directora financiera estimó unos 170 mil millones para el año calendario 2026 (Fortune, 2026). Para mí también es una apuesta: si la demanda de IA se enfría, esos centros de datos serán capacidad ociosa. Flexera (2026) ya registra un aumento en el gasto desperdiciado en la nube, el primero en cinco años, impulsado en parte por la IA.

El tercer punto es el que me toca directamente. En menos de tres años Querétaro pasó a tener regiones de Oracle, Microsoft, Google, AWS y Alibaba. El proyecto de mi equipo corre en GKE en `northamerica-south1` y para esta práctica uso Azure en Mexico Central, ambos a unos 200 km de la ESCOM. AWS estima que su región aportará unos 10 mil millones de dólares al PIB y más de 7,000 empleos anuales en su cadena de proveedores (Amazon, 2025); Google habla de más de 100,000 empleos para 2030 (Google Cloud, 2024a). Son proyecciones de las propias empresas, no datos medidos.

Para aprovecharlo, creo que necesito competencias concretas, no solo nombres de servicios. La primera es Kubernetes, porque 82 % de quienes usan contenedores ya lo corre en producción y 66 % aloja ahí cargas de IA generativa (CNCF, 2026). La segunda es infraestructura como código (Terraform) para no depender de una sola consola. La tercera es FinOps, porque 85 % de las organizaciones dice que controlar el gasto es su mayor reto (Flexera, 2026). La cuarta es seguridad y protección de datos, sobre todo conocer la nueva LFPDPPP. Una región en Querétaro no sirve de mucho si los ingenieros mexicanos solo la consumimos; la oportunidad real es diseñar y operar sistemas sobre ella.

*Conteo de palabras del ensayo (sin título ni esta línea): 594.*

---

## Conclusiones personales

Al recorrer las consolas entendí que los modelos de servicio no son cajas separadas sino niveles de delegación, y que los proveedores mueven sus productos entre esos niveles. Google ya trata una función como un servicio más de Cloud Run, y Azure trata las funciones como un tipo de App Service. Crear la función fue la parte más útil. En unos minutos tuve un servicio HTTPS público en Querétaro sin administrar un servidor, pero el primer intento falló por un permiso, y eso me recordó que en la nube la seguridad la sigo configurando yo. Sobre el despliegue, me quedo con la diferencia entre residencia y soberanía. Que haya regiones en Querétaro facilita cumplir la ley, pero no cambia quién opera la infraestructura.

## Referencias

Alibaba Cloud. (2025, 18 de febrero). *Alibaba Cloud launches Mexico region to drive digital transformation and innovation* [Comunicado de prensa]. https://www.alibabacloud.com/blog/alibaba-cloud-launches-mexico-region-to-drive-digital-transformation-and-innovation_601995. Consultado el 15 de diciembre de 2026.

Amazon. (2025, 14 de enero). *AWS launches infrastructure region in Mexico* [Comunicado de prensa]. https://press.aboutamazon.com/2025/1/aws-launches-infrastructure-region-in-mexico. Consultado el 15 de diciembre de 2026.

Amazon. (2026, 15 de enero). *AWS launches AWS European Sovereign Cloud and announces expansion across Europe* [Comunicado de prensa]. https://press.aboutamazon.com/2026/1/aws-launches-aws-european-sovereign-cloud-and-announces-expansion-across-europe. Consultado el 15 de diciembre de 2026.

Cámara de Diputados del H. Congreso de la Unión. (2025). *Ley Federal de Protección de Datos Personales en Posesión de los Particulares* (Nueva ley publicada en el DOF el 20 de marzo de 2025; última reforma DOF 14-11-2025). https://www.diputados.gob.mx/LeyesBiblio/pdf/LFPDPPP.pdf. Consultado el 15 de diciembre de 2026.

Cloud Native Computing Foundation. (2026, 20 de enero). *Kubernetes established as the de facto “operating system” for AI as production use hits 82% in 2025 CNCF Annual Cloud Native Survey* [Comunicado de prensa]. https://www.cncf.io/announcements/2026/01/20/kubernetes-established-as-the-de-facto-operating-system-for-ai-as-production-use-hits-82-in-2025-cncf-annual-cloud-native-survey/. Consultado el 15 de diciembre de 2026.

CRN. (2026). *Cloud market share Q3: Google Cloud gains as AWS loses ground; Anthropic and SpaceX crack into top 10*. https://www.crnasia.com/news-network/2026/cloud-market-share-q3-google-cloud-gains-as-aws-loses-ground-anthropic-and-spacex-crack-into-top-10. Consultado el 15 de diciembre de 2026.

Datadog. (s. f.). *The state of serverless* (actualizado en agosto de 2023). https://www.datadoghq.com/state-of-serverless/. Consultado el 15 de diciembre de 2026.

Flexera. (2026, 18 de marzo). *Flexera finds cloud value is rising while AI waste grows* [Comunicado de prensa sobre el *2026 State of the Cloud Report*]. https://www.flexera.com/about-us/press-center/flexera-finds-cloud-value-is-rising-while-ai-waste-grows. Consultado el 15 de diciembre de 2026.

Fortune. (2026, 28 de octubre). *Microsoft’s cloud growth accelerates, and so too does the spending*. https://fortune.com/2026/10/28/microsofts-cloud-growth-accelerates-and-so-too-does-the-spending/. Consultado el 15 de diciembre de 2026.

Google Cloud. (2024a, 4 de diciembre). *¡Hola Mexico! Google Cloud region in Querétaro now open*. Google Cloud Blog. https://cloud.google.com/blog/products/infrastructure/google-cloud-announces-41st-cloud-region-in-mexico. Consultado el 15 de diciembre de 2026.

Google Cloud. (2024b, agosto). *Cloud Functions is now Cloud Run functions: Event-driven programming in one unified serverless platform*. Google Cloud Blog. https://cloud.google.com/blog/products/serverless/google-cloud-functions-is-now-cloud-run-functions. Consultado el 15 de diciembre de 2026.

Heroku. (2026, 6 de febrero). *An update on Heroku*. Heroku Blog. https://www.heroku.com/blog/an-update-on-heroku/. Consultado el 15 de diciembre de 2026.

Mell, P. y Grance, T. (2011). *The NIST definition of cloud computing* (NIST Special Publication 800-145). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.SP.800-145. Consultado el 15 de diciembre de 2026.

Microsoft. (2024, 7 de mayo). *General availability: Microsoft Azure now available from new cloud region in Mexico*. Azure Updates. https://azure.microsoft.com/de-de/updates/general-availability-microsoft-azure-now-available-from-new-cloud-region-in-mexico/. Consultado el 15 de diciembre de 2026.

Oracle. (2022, 30 de junio). *Oracle becomes first hyperscaler to open a cloud region in Mexico* [Comunicado de prensa]. https://www.oracle.com/news/announcement/oracle-becomes-first-hyperscaler-to-open-a-cloud-region-in-mexico-2022-06-30. Consultado el 15 de diciembre de 2026.

Oracle. (2026, 27 de octubre). *Oracle AI Database@Google Cloud now available in Mexico* [Comunicado de prensa]. https://www.oracle.com/news/announcement/ai-world-oracle-ai-database-google-cloud-now-available-in-mexico-2026-10-27/. Consultado el 15 de diciembre de 2026.

Smith, B. (2025, 3 de enero). *The golden opportunity for American AI*. Microsoft On the Issues. https://blogs.microsoft.com/on-the-issues/2025/01/03/the-golden-opportunity-for-american-ai/. Consultado el 15 de diciembre de 2026.

Synergy Research Group. (2026a, 5 de febrero). *GenAI helps drive quarterly cloud revenues to $119 billion as growth rate jumped yet again in Q4*. https://www.srgresearch.com/articles/genai-helps-drive-quarterly-cloud-revenues-to-119-billion-as-growth-rate-jumped-yet-again-in-q4. Consultado el 15 de diciembre de 2026.

Synergy Research Group. (2026b, 2 de abril). *Neocloud market forecast to approach $400B by 2031, driven by surging AI infrastructure demand*. https://srgresearch.com/articles/neocloud-market-forecast-to-approach-400b-by-2031-driven-by-surging-ai-infrastructure-demand. Consultado el 15 de diciembre de 2026.

TechInsights. (2026, 30 de octubre). *Global cloud market reaches $167.7 billion in Q3 2026 as growth hits 55%* [Análisis con datos de Synergy Research Group]. https://www.techinsights.com/node/61958. Consultado el 15 de diciembre de 2026.

Google Cloud. (2026). *Deploy functions with Cloud Run (gcloud run deploy --function)*. https://cloud.google.com/run/docs/deploy-functions. Consultado el 15 de diciembre de 2026.

## Uso de IA

| Herramienta | Para qué |
|---|---|
| Claude | Consulta e investigación sobre las herramientas y servicios usados . |
