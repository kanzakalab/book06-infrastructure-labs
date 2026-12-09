# Optional step: the Nilgiri environment as Terraform. Provider blocks and versions live in VERSIONS.md.
module "network" {
  source      = "./modules/network"
  environment = var.environment
  egress      = "none"            # Nilgiri: no route to the internet
}

module "cluster" {
  source      = "./modules/cluster"
  environment = var.environment
  cpu_nodes   = 2
  gpu_nodes   = 2
  gpu_taint   = true
  network_id  = module.network.id
}

module "database" {
  source            = "./modules/postgres"
  environment       = var.environment
  encrypted         = true
  deletion_protect  = true
  network_id        = module.network.id
}

moved {
  from = module.db
  to   = module.database
}
