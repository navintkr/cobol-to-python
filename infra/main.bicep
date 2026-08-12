targetScope = 'subscription'

@minLength(1)
@maxLength(64)
@description('Name of the azd environment; used to derive resource names.')
param environmentName string

@minLength(1)
@description('Primary location for all resources.')
param location string

@description('Azure SQL administrator login.')
param sqlAdminLogin string = 'storeadmin'

@secure()
@description('Azure SQL administrator password.')
param sqlAdminPassword string

@description('Provision an Azure SQL server + database. Off by default for policy-restricted (e.g. MCAPS sandbox) subscriptions.')
param deployAzureSql bool = false

var tags = { 'azd-env-name': environmentName }
var resourceToken = toLower(uniqueString(subscription().id, environmentName, location))

resource rg 'Microsoft.Resources/resourceGroups@2022-09-01' = {
  name: 'rg-${environmentName}'
  location: location
  tags: tags
}

module resources 'resources.bicep' = {
  name: 'resources'
  scope: rg
  params: {
    location: location
    tags: tags
    resourceToken: resourceToken
    sqlAdminLogin: sqlAdminLogin
    sqlAdminPassword: sqlAdminPassword
    deployAzureSql: deployAzureSql
  }
}

output AZURE_LOCATION string = location
output WEB_URI string = resources.outputs.webUri
output FUNCTION_URI string = resources.outputs.functionUri
output SQL_SERVER_FQDN string = resources.outputs.sqlServerFqdn
output AZURE_SQL_DATABASE string = resources.outputs.sqlDatabaseName
