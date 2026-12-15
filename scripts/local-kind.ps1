# Levanta TODO el sistema en un clúster Kubernetes local (kind) en Windows.
# Requisitos: Docker Desktop, kind, kubectl y helm instalados.
# Uso:  .\scripts\local-kind.ps1      ->  http://localhost:8080
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

function Invoke-Step($title, [scriptblock]$block) {
    Write-Host "== $title" -ForegroundColor Cyan
    & $block
    if ($LASTEXITCODE -ne 0) { throw "Falló: $title" }
}

if (-not (kind get clusters | Select-String -Quiet "^blog$")) {
    Invoke-Step "Crear clúster kind de 3 nodos" { kind create cluster --name blog --config k8s/overlays/local/kind-config.yaml }
}

foreach ($svc in "auth", "posts", "media", "gateway") {
    Invoke-Step "Construir imagen blog-$svc" { docker build -t "blog-${svc}:dev" "services/$svc" }
    Invoke-Step "Cargar imagen blog-$svc en kind" { kind load docker-image "blog-${svc}:dev" --name blog }
}

Invoke-Step "metrics-server (necesario para el autoescalado)" {
    kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
}
# kind usa certificados propios en el kubelet: metrics-server debe aceptarlos.
$msArgs = kubectl -n kube-system get deployment metrics-server -o "jsonpath={.spec.template.spec.containers[0].args}"
if ($msArgs -notmatch "kubelet-insecure-tls") {
    $patchFile = Join-Path $env:TEMP "metrics-server-patch.json"
    '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]' |
        Set-Content -Encoding ascii $patchFile
    Invoke-Step "Ajustar metrics-server para kind" {
        kubectl -n kube-system patch deployment metrics-server --type=json --patch-file $patchFile
    }
}

Invoke-Step "Operador de PostgreSQL (CloudNativePG)" {
    helm repo add cnpg https://cloudnative-pg.github.io/charts --force-update | Out-Null
    helm repo update | Out-Null
    helm upgrade --install cnpg cnpg/cloudnative-pg --namespace cnpg-system --create-namespace --wait
}

Invoke-Step "Namespaces" {
    kubectl create namespace blog --dry-run=client -o yaml | kubectl apply -f -
    kubectl create namespace observability --dry-run=client -o yaml | kubectl apply -f -
}

# Secretos aleatorios solo para el entorno local (no se guardan en ningún archivo).
function New-RandomText($bytes) {
    $buffer = New-Object byte[] $bytes
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($buffer)
    return [Convert]::ToBase64String($buffer)
}
if (-not (kubectl -n blog get secret blog-secrets --ignore-not-found -o name)) {
    kubectl -n blog create secret generic blog-secrets "--from-literal=JWT_SECRET=$(New-RandomText 48)"
}
if (-not (kubectl -n observability get secret grafana-admin --ignore-not-found -o name)) {
    kubectl -n observability create secret generic grafana-admin "--from-literal=password=$(New-RandomText 18)"
}
if (-not (kubectl -n blog get secret blog-admin --ignore-not-found -o name)) {
    # Hexadecimal: sin caracteres raros; con ella se registra el usuario "admin" del blog.
    kubectl -n blog create secret generic blog-admin "--from-literal=password=$(-join ((1..32) | ForEach-Object { '{0:x}' -f (Get-Random -Maximum 16) }))"
}

Invoke-Step "Aplicación" { kubectl apply -k k8s/overlays/local }
Invoke-Step "Observabilidad" { kubectl apply -k k8s/observability }

Write-Host "== Esperando a que todo esté listo..." -ForegroundColor Cyan
kubectl -n blog wait --for=condition=Ready cluster/blog-db --timeout=300s
foreach ($d in "auth", "posts", "media", "gateway") {
    kubectl -n blog rollout status "deployment/$d" --timeout=300s
}
Write-Host "Listo: http://localhost:8080   (API: http://localhost:8080/api/posts/docs)" -ForegroundColor Green
