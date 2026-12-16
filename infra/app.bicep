targetScope = 'resourceGroup'

@description('Existing Container Apps managed environment in this resource group.')
param environmentName string
@description('HTTPS container registry image, by digest or immutable tag.')
param image string
param registryServer string
param appName string = 'meridian'
param location string = resourceGroup().location
@description('Existing private Blob container, Key Vault, and user-assigned identities must be provisioned before deployment.')
param storageAccountName string
param blobContainer string = 'career'
param vaultName string
param apiIdentityName string
param workerIdentityName string
@secure()
param apiDatabaseUrl string
@secure()
param workerDatabaseUrl string
@secure()
param bootstrapToken string
@secure()
param sessionSecret string
param approvedModelHosts string = ''

resource env 'Microsoft.App/managedEnvironments@2024-03-01' existing = { name: environmentName }
resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' existing = { name: storageAccountName }
resource vault 'Microsoft.KeyVault/vaults@2023-07-01' existing = { name: vaultName }
resource apiId 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = { name: apiIdentityName }
resource workerId 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' existing = { name: workerIdentityName }
var publicUrl = 'https://${appName}.${env.properties.defaultDomain}'
var shared = [
  { name: 'MERIDIAN_BLOB_URL', value: storage.properties.primaryEndpoints.blob }
  { name: 'MERIDIAN_CONTAINER', value: blobContainer }
  { name: 'MERIDIAN_VAULT_URL', value: vault.properties.vaultUri }
  { name: 'MERIDIAN_PUBLIC_URL', value: publicUrl }
  { name: 'MERIDIAN_MODEL_HOSTS', value: approvedModelHosts }
  { name: 'DATABASE_URL', secretRef: 'postgres' }
]
resource web 'Microsoft.App/containerApps@2024-03-01' = {
  name: appName
  location: location
  identity: { type: 'UserAssigned', userAssignedIdentities: { '${apiId.id}': {} } }
  properties: {
    managedEnvironmentId: env.id
    configuration: {
      ingress: { external: true, targetPort: 8000, allowInsecure: false }
      registries: [{ server: registryServer, identity: apiId.id }]
      secrets: [
        { name: 'postgres', value: apiDatabaseUrl }
        { name: 'bootstrap', value: bootstrapToken }
        { name: 'session', value: sessionSecret }
      ]
    }
    template: {
      containers: [{
        name: 'web'
        image: image
        resources: { cpu: json('1.0'), memory: '2Gi' }
        env: concat(shared, [
          { name: 'AZURE_CLIENT_ID', value: apiId.properties.clientId }
          { name: 'MERIDIAN_BOOTSTRAP_TOKEN', secretRef: 'bootstrap' }
          { name: 'MERIDIAN_SESSION_SECRET', secretRef: 'session' }
          { name: 'MERIDIAN_INLINE_WORKER', value: '0' }
        ])
      }]
      scale: { minReplicas: 1, maxReplicas: 2 }
    }
  }
}
resource worker 'Microsoft.App/containerApps@2024-03-01' = {
  name: '${appName}-worker'
  location: location
  identity: { type: 'UserAssigned', userAssignedIdentities: { '${workerId.id}': {} } }
  properties: {
    managedEnvironmentId: env.id
    configuration: {
      registries: [{ server: registryServer, identity: workerId.id }]
      secrets: [{ name: 'postgres', value: workerDatabaseUrl }]
    }
    template: {
      containers: [{
        name: 'worker'
        image: image
        command: ['python', '-m', 'server.worker']
        resources: { cpu: json('1.0'), memory: '2Gi' }
        env: concat(shared,[{ name: 'AZURE_CLIENT_ID', value: workerId.properties.clientId }])
      }]
      scale: { minReplicas: 1, maxReplicas: 1 }
    }
  }
}
output workspaceUrl string = publicUrl
