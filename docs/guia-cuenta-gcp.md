# Guía: revisar la cuenta de Google Cloud, el crédito y la alerta de presupuesto

> **Estado del equipo al 1 de diciembre de 2026** (Práctica 1): la cuenta de `vec70rr` tiene
> la prueba gratuita activa con 5 344 MXN (≈ 300 USD) sin usar, **vence el 25 de enero de
> 2027**, y su alerta de presupuesto está configurada. El proyecto se despliega en esa cuenta;
> los otros dos integrantes entran con permisos mínimos (`team_developers` en Terraform) y
> deben configurar la alerta de presupuesto en su propia cuenta con esta guía.

Google Cloud **no tiene una «cuenta de estudiante» automática** como Azure. Hay dos formas
de tener crédito:

| Tipo | Monto | Cómo se obtiene | Vigencia |
|---|---|---|---|
| Prueba gratuita (Free Trial) | 300 USD | Al activar la cuenta en <https://cloud.google.com/free> con una tarjeta (solo verifica identidad) | 90 días desde la activación |
| Crédito educativo | Variable | Cupón que el profesor solicita a Google y reparte; se canjea con el correo institucional | Según el cupón |

Si la prueba se activó al inicio del semestre (31 de agosto), **venció hacia el 29 de
noviembre**. Por eso lo primero es revisar el estado real.

## 1. ¿Tengo crédito y cuánto?

1. Entra a <https://console.cloud.google.com> con la cuenta que usaste.
2. Menú ☰ → **Facturación (Billing)**. Si dice «No tienes cuentas de facturación», la prueba
   nunca se activó: ve al paso 3.
3. En la cuenta de facturación → **Créditos (Credits)**: aparece el saldo, el nombre del
   crédito («Free Trial») y su **fecha de vencimiento**.
4. En **Descripción general (Overview)** se ve si la cuenta está **Activa** o **Cerrada**.

| Lo que ves | Qué significa | Qué hacer |
|---|---|---|
| Crédito con saldo y fecha futura | Todo bien | Paso 2 |
| Crédito vencido / cuenta cerrada | Terminó la prueba de 90 días | Paso 3, opciones B o C |
| No hay cuenta de facturación | Nunca se activó | Paso 3, opción A |

## 2. Alerta de presupuesto (obligatoria en el curso)

*Billing → Budgets & alerts → Create budget*

1. Nombre `P1-<usuario>-gcp`; periodo mensual; todos los proyectos y servicios.
2. En **Credits**, **desmarca «Promotions and others»**. Si queda marcado, el gasto neto
   siempre será 0 y la alerta nunca sonará.
3. Monto 5 USD. Umbrales: 50 %, 90 % y 100 % del gasto real y 100 % del pronóstico.
4. Captura la lista y el detalle (sin datos de tarjeta) → `evidencias/`.

Cada integrante con cuenta propia hace lo mismo en la suya.

## 3. Si no hay crédito

- **A. Nunca activé la prueba:** <https://cloud.google.com/free> → *Comenzar gratis*. Pide
  tarjeta; no cobra al terminar el crédito a menos que actives manualmente la cuenta de pago.
- **B. Mi prueba venció:** usar la cuenta de otro integrante cuya prueba siga vigente o que
  aún no la haya activado (solo hay una prueba por persona), y agregar a los demás con
  permisos mínimos (`team_developers` en Terraform).
- **C. Preguntar al profesor** si hay cupones educativos de Google Cloud.
- **D. Último recurso:** el proyecto corre igual en un clúster local (kind). No sustituye a la
  nube para la rúbrica, pero permite ensayar todo.

No conviertas la cuenta a pago «para probar»: a partir de ahí los cargos son reales.

## 4. Crear el proyecto

1. Selector de proyectos (arriba) → **Proyecto nuevo** → nombre `blog-cms-7cv1`. Anota el
   **ID del proyecto** (no el nombre): se usa en Terraform.
2. Verifica que el proyecto esté vinculado a la cuenta de facturación con crédito.
3. Abre **Cloud Shell** (ícono `>_`) y sigue el [README](../README.md), sección 3.

## 5. Límites de la cuenta de prueba que afectan al proyecto

- Cuota de CPUs por región reducida: por eso el clúster usa 2–4 nodos de 2 vCPU.
- Si `terraform apply` falla por cuota o porque la región de México no está disponible para
  la cuenta, cambia en `terraform.tfvars` a `us-central1` (está comentado en el ejemplo).
- Los errores de cuota aparecen en *IAM y administración → Cuotas*.
