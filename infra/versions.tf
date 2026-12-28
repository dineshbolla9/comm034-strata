terraform {
  required_version = ">= 1.9.0, < 2.0.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "4.81.0"
    }
  }
}

variable "subscription" { type = string }
variable "tenant" { type = string }
variable "region" { default = "spaincentral" }
variable "group" { default = "rg-strata-study" }
variable "schedule" { default = "0 0 */8 * * *" }

provider "azurerm" {
  features {}
  tenant_id                       = var.tenant
  subscription_id                 = var.subscription
  resource_provider_registrations = "none"
}
