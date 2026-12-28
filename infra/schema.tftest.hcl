# Only the provider schema is real. No subscription is contacted.
mock_provider "azurerm" {}
variables {
  subscription = "00000000-0000-0000-0000-000000000001"
  tenant       = "00000000-0000-0000-0000-000000000002"
}
run "default_survey" {
  command = plan
  assert {
    condition     = azurerm_resource_group.field.name == "rg-strata-study" && azurerm_service_plan.shelf.sku_name == "FC1"
    error_message = "Unexpected group or plan."
  }
  assert {
    condition     = azurerm_function_app_flex_consumption.strata.app_settings["STRATA_CRON"] == "0 0 */8 * * *"
    error_message = "Check the reporting interval."
  }
  assert {
    condition     = azurerm_function_app_flex_consumption.strata.https_only && length(local.manifest) == 19 && contains(local.manifest, "model.sql") && contains(local.manifest, "views.sql")
    error_message = "Review HTTPS and the packaged SQL files."
  }
  assert {
    condition     = azurerm_function_app_flex_consumption.strata.storage_authentication_type == "UserAssignedIdentity"
    error_message = "Check the package reader."
  }
}
run "overrides" {
  command = plan
  variables {
    region   = "germanywestcentral"
    group    = "rg-strata-sandbox"
    schedule = "0 */2 * * * *"
  }
  assert {
    condition     = azurerm_function_app_flex_consumption.strata.app_settings["STRATA_CRON"] == var.schedule && azurerm_function_app_flex_consumption.strata.resource_group_name == var.group && azurerm_function_app_flex_consumption.strata.location == var.region
    error_message = "An override did not reach the function."
  }
}
