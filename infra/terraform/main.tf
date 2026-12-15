# Infraestructura del Blog CMS en Google Cloud (puntos extra: infraestructura como código).
#   terraform init && terraform apply     -> crea todo
#   terraform destroy                      -> borra todo (para no gastar crédito)

locals {
  bucket_name   = "${var.project_id}-blog-media"
  master_cidr   = "172.16.0.0/28"
  node_tag      = "blog-gke-node"
  developer_roles = [
    "roles/container.developer",     # usar kubectl, sin poder borrar el clúster
    "roles/artifactregistry.writer", # subir imágenes
    "roles/monitoring.viewer",
    "roles/logging.viewer",
  ]
}

# ---------- APIs necesarias ----------
resource "google_project_service" "apis" {
  for_each = toset([
    "cloudresourcemanager.googleapis.com", # asignar roles del proyecto
    "compute.googleapis.com",
    "container.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "iam.googleapis.com",
    "storage.googleapis.com",
  ])
  service            = each.value
  disable_on_destroy = false
}

# ---------- Red segmentada (Fase 5) ----------
resource "google_compute_network" "vpc" {
  name                    = "blog-vpc"
  auto_create_subnetworks = false
  depends_on              = [google_project_service.apis]
}

# Subred privada: los nodos NO tienen IP pública.
resource "google_compute_subnetwork" "nodes" {
  name                     = "blog-nodes"
  region                   = var.region
  network                  = google_compute_network.vpc.id
  ip_cidr_range            = "10.10.0.0/20"
  private_ip_google_access = true # llegar a Cloud Storage y Artifact Registry sin salir a internet

  secondary_ip_range {
    range_name    = "pods"
    ip_cidr_range = "10.20.0.0/16"
  }
  secondary_ip_range {
    range_name    = "services"
    ip_cidr_range = "10.30.0.0/20"
  }
}

# Salida a internet solo de ida (descargar imágenes públicas), sin exponer los nodos.
resource "google_compute_router" "router" {
  name    = "blog-router"
  region  = var.region
  network = google_compute_network.vpc.id
}

resource "google_compute_router_nat" "nat" {
  name                               = "blog-nat"
  router                             = google_compute_router.router.name
  region                             = var.region
  nat_ip_allocate_option             = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"
}

# El plano de control debe poder llamar al webhook del operador de PostgreSQL (puerto 9443).
resource "google_compute_firewall" "master_to_webhooks" {
  name          = "blog-master-to-webhooks"
  network       = google_compute_network.vpc.id
  direction     = "INGRESS"
  source_ranges = [local.master_cidr]
  target_tags   = [local.node_tag]
  allow {
    protocol = "tcp"
    ports    = ["9443"]
  }
}

# ---------- Identidades de menor privilegio (Fase 5) ----------
# Cuenta de los nodos: solo escribir logs/métricas y leer imágenes.
resource "google_service_account" "nodes" {
  account_id   = "blog-gke-nodes"
  display_name = "Nodos del clúster blog"
}

resource "google_project_iam_member" "nodes" {
  for_each = toset([
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
    "roles/monitoring.viewer",
    "roles/stackdriver.resourceMetadata.writer",
    "roles/artifactregistry.reader",
  ])
  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.nodes.email}"
  depends_on = [google_project_service.apis]
}

# Cuenta del servicio media: SOLO objetos del bucket de imágenes.
resource "google_service_account" "media" {
  account_id   = "blog-media"
  display_name = "media-service (Workload Identity)"
}

resource "google_storage_bucket_iam_member" "media_objects" {
  bucket = google_storage_bucket.media.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.media.email}"
}

# Enlace Workload Identity: la ServiceAccount de Kubernetes blog/media puede actuar como blog-media.
resource "google_service_account_iam_member" "media_workload_identity" {
  service_account_id = google_service_account.media.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "serviceAccount:${var.project_id}.svc.id.goog[blog/media]"
  depends_on         = [google_container_cluster.blog]
}

# Integrantes del equipo: permisos de desarrollo, no de dueño.
resource "google_project_iam_member" "developers" {
  for_each = {
    for pair in setproduct(var.team_developers, local.developer_roles) :
    "${pair[0]}|${pair[1]}" => { user = pair[0], role = pair[1] }
  }
  project = var.project_id
  role    = each.value.role
  member  = "user:${each.value.user}"
  depends_on = [google_project_service.apis]
}

# ---------- Almacenamiento de objetos ----------
resource "google_storage_bucket" "media" {
  name                        = local.bucket_name
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced" # el bucket nunca puede hacerse público
  force_destroy               = true       # proyecto escolar: permite terraform destroy

  versioning {
    enabled = true
  }
  lifecycle_rule {
    condition {
      days_since_noncurrent_time = 30
    }
    action {
      type = "Delete"
    }
  }
  depends_on = [google_project_service.apis]
}

# ---------- Registro de imágenes ----------
resource "google_artifact_registry_repository" "blog" {
  repository_id = "blog"
  location      = var.region
  format        = "DOCKER"
  depends_on    = [google_project_service.apis]
}

# ---------- Secretos gestionados ----------
# Solo se crea el "contenedor" del secreto; el valor lo genera scripts/gke-secrets.sh
# para que nunca quede escrito en Git ni en el estado de Terraform.
resource "google_secret_manager_secret" "jwt" {
  secret_id = "blog-jwt-secret"
  replication {
    auto {}
  }
  depends_on = [google_project_service.apis]
}

# ---------- Clúster de Kubernetes (GKE) ----------
resource "google_container_cluster" "blog" {
  name     = "blog-gke"
  location = var.zones[0]            # clúster zonal: su cuota de gestión la cubre la capa gratuita
  node_locations = slice(var.zones, 1, length(var.zones)) # nodos también en la segunda zona

  network    = google_compute_network.vpc.id
  subnetwork = google_compute_subnetwork.nodes.id

  remove_default_node_pool = true
  initial_node_count       = 1
  deletion_protection      = false

  datapath_provider = "ADVANCED_DATAPATH" # Dataplane V2: hace cumplir las NetworkPolicy

  ip_allocation_policy {
    cluster_secondary_range_name  = "pods"
    services_secondary_range_name = "services"
  }

  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = false
    master_ipv4_cidr_block  = local.master_cidr
  }

  dynamic "master_authorized_networks_config" {
    for_each = length(var.admin_cidrs) > 0 ? [1] : []
    content {
      dynamic "cidr_blocks" {
        for_each = var.admin_cidrs
        content {
          cidr_block = cidr_blocks.value
        }
      }
    }
  }

  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }

  release_channel {
    channel = "REGULAR"
  }

  depends_on = [google_project_service.apis]
}

resource "google_container_node_pool" "main" {
  name     = "main"
  cluster  = google_container_cluster.blog.name
  location = google_container_cluster.blog.location

  initial_node_count = var.nodes_per_zone_min
  autoscaling {
    min_node_count = var.nodes_per_zone_min
    max_node_count = var.nodes_per_zone_max
  }
  management {
    auto_repair  = true # si un nodo deja de responder, GKE lo recrea
    auto_upgrade = true
  }

  node_config {
    machine_type    = var.machine_type
    disk_size_gb    = 30
    disk_type       = "pd-standard"
    service_account = google_service_account.nodes.email
    oauth_scopes    = ["https://www.googleapis.com/auth/cloud-platform"]
    tags            = [local.node_tag]

    workload_metadata_config {
      mode = "GKE_METADATA"
    }
    shielded_instance_config {
      enable_secure_boot          = true
      enable_integrity_monitoring = true
    }
  }
}
