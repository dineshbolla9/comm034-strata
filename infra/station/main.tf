variable "group" { type = string }
variable "region" { type = string }
variable "suffix" { type = string }

resource "azurerm_storage_account" "field" {
  name                             = "stfield${var.suffix}"
  location                         = var.region
  resource_group_name              = var.group
  account_tier                     = "Standard"
  account_replication_type         = "LRS"
  min_tls_version                  = "TLS1_2"
  allow_nested_items_to_be_public  = false
  cross_tenant_replication_enabled = false
}
resource "azurerm_storage_table" "readings" {
  name                 = "Readings"
  storage_account_name = azurerm_storage_account.field.name
}
resource "azurerm_storage_container" "files" {
  for_each              = toset(["packages", "snapshots"])
  name                  = each.value
  storage_account_id    = azurerm_storage_account.field.id
  container_access_type = "private"
}
resource "azurerm_user_assigned_identity" "scribe" {
  name                = "scribe-${var.suffix}"
  location            = var.region
  resource_group_name = var.group
}
resource "azurerm_role_assignment" "edit" {
  for_each                         = toset(["Storage Blob Data Contributor", "Storage Table Data Contributor"])
  scope                            = azurerm_storage_account.field.id
  role_definition_name             = each.value
  principal_id                     = azurerm_user_assigned_identity.scribe.principal_id
  skip_service_principal_aad_check = true
}
output "storage" {
  value = {
    id       = azurerm_storage_account.field.id
    name     = azurerm_storage_account.field.name
    packages = "${azurerm_storage_account.field.primary_blob_endpoint}packages"
  }
}
output "writer" {
  value = {
    id     = azurerm_user_assigned_identity.scribe.id
    client = azurerm_user_assigned_identity.scribe.client_id
  }
}
