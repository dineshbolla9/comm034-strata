locals {
  suffix = substr(sha256("${var.group}@${var.subscription}"), 0, 10)
  root   = "${path.module}/.."
  manifest = sort(concat(
    ["web.py", "reading.py", "indexer.py", "survey.py", "storage.py",
      "function_app.py", "host.json", "stop.txt", "requirements.txt",
    "model.sql", "views.sql"],
  tolist(fileset(local.root, "{notes,templates,static}/*"))))
  build = sha256(join("", [for file in local.manifest : filesha256("${local.root}/${file}")]))
}
resource "azurerm_resource_group" "field" {
  name     = var.group
  location = var.region
}
module "station" {
  source = "./station"
  suffix = local.suffix
  group  = azurerm_resource_group.field.name
  region = azurerm_resource_group.field.location
}
resource "azurerm_service_plan" "shelf" {
  name                = "shelf-${local.suffix}"
  resource_group_name = azurerm_resource_group.field.name
  location            = azurerm_resource_group.field.location
  os_type             = "Linux"
  sku_name            = "FC1"
}
resource "azurerm_function_app_flex_consumption" "strata" {
  name                   = "strata-${local.suffix}"
  location               = azurerm_resource_group.field.location
  resource_group_name    = azurerm_resource_group.field.name
  service_plan_id        = azurerm_service_plan.shelf.id
  runtime_name           = "python"
  runtime_version        = "3.12"
  instance_memory_in_mb  = 2048
  maximum_instance_count = 40
  https_only             = true
  site_config { minimum_tls_version = "1.2" }
  storage_container_type            = "blobContainer"
  storage_container_endpoint        = module.station.storage.packages
  storage_authentication_type       = "UserAssignedIdentity"
  storage_user_assigned_identity_id = module.station.writer.id
  identity {
    type         = "SystemAssigned, UserAssigned"
    identity_ids = [module.station.writer.id]
  }
  app_settings = {
    STRATA_STORE                       = module.station.storage.name
    STRATA_WRITER                      = module.station.writer.client
    STRATA_CRON                        = var.schedule
    STRATA_BUILD                       = local.build
    AzureWebJobsStorage__accountName   = module.station.storage.name
    AzureWebJobsStorage__credential    = "managedidentity"
    PYTHON_ISOLATE_WORKER_DEPENDENCIES = "1"
    PYTHON_THREADPOOL_THREAD_COUNT     = "5"
    OPENBLAS_NUM_THREADS               = "1"
  }
  depends_on = [module.station]
}
resource "azurerm_role_assignment" "monitor" {
  scope                            = module.station.storage.id
  principal_id                     = azurerm_function_app_flex_consumption.strata.identity[0].principal_id
  role_definition_name             = "Storage Blob Data Owner"
  skip_service_principal_aad_check = true
}
resource "terraform_data" "package" {
  triggers_replace = [local.build, var.schedule, filesha256("ship.py"),
  azurerm_function_app_flex_consumption.strata.id]
  depends_on = [azurerm_role_assignment.monitor]
  provisioner "local-exec" {
    command = "python ship.py"
    environment = {
      STRATA_TARGET = jsonencode({
        subscription = var.subscription, tenant = var.tenant, group = var.group,
        store        = module.station.storage.name, manifest = local.manifest,
        build        = local.build, schedule = var.schedule,
        name         = azurerm_function_app_flex_consumption.strata.name
      })
    }
  }
}
output "url" {
  value = "https://${azurerm_function_app_flex_consumption.strata.default_hostname}"
}
