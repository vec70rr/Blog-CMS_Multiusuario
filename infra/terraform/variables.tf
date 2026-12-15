variable "project_id" {
  description = "ID del proyecto de Google Cloud (no el nombre)."
  type        = string
}

variable "region" {
  description = "Región. northamerica-south1 = Querétaro, México."
  type        = string
  default     = "northamerica-south1"
}

variable "zones" {
  description = "Dos zonas de la región: los nodos se reparten entre ambas."
  type        = list(string)
  default     = ["northamerica-south1-a", "northamerica-south1-b"]
}

variable "machine_type" {
  description = "Tipo de máquina de los nodos del clúster."
  type        = string
  default     = "e2-standard-2"
}

variable "nodes_per_zone_min" {
  type    = number
  default = 1
}

variable "nodes_per_zone_max" {
  type    = number
  default = 2
}

variable "admin_cidrs" {
  description = "IPs públicas (CIDR) que pueden usar kubectl contra el clúster. Vacío = cualquier IP (solo para pruebas)."
  type        = list(string)
  default     = []
}

variable "team_developers" {
  description = "Cuentas de Google de los integrantes que NO son dueños del proyecto (reciben permisos mínimos de desarrollo)."
  type        = list(string)
  default     = []
}
