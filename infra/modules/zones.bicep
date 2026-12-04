// Shared private DNS zone names (public cloud), imported by main.bicep and network.bicep.

@export()
@description('Zone key -> private DNS zone name.')
var privateDnsZoneNames = {
  blob: 'privatelink.blob.${environment().suffixes.storage}'
  dfs: 'privatelink.dfs.${environment().suffixes.storage}'
  file: 'privatelink.file.${environment().suffixes.storage}'
  queue: 'privatelink.queue.${environment().suffixes.storage}'
  table: 'privatelink.table.${environment().suffixes.storage}'
  vault: 'privatelink.vaultcore.azure.net'
  acr: 'privatelink${environment().suffixes.acrLoginServer}'
  search: 'privatelink.search.windows.net'
  cognitive: 'privatelink.cognitiveservices.azure.com'
  openai: 'privatelink.openai.azure.com'
  aiservices: 'privatelink.services.ai.azure.com'
  postgres: 'privatelink.postgres.database.azure.com'
  servicebus: 'privatelink.servicebus.windows.net'
  amlapi: 'privatelink.api.azureml.ms'
  amlnotebooks: 'privatelink.notebooks.azure.net'
  sites: 'privatelink.azurewebsites.net'
}
