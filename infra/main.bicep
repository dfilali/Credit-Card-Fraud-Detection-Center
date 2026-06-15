param location string = resourceGroup().location
param environmentName string = 'finshield-env'
param storageAccountName string = 'finshieldstore${uniqueString(resourceGroup().id)}'
param fileShareName string = 'duckdb-share'
param registryName string = 'finshieldregistry${uniqueString(resourceGroup().id)}'
param apiAppName string = 'finshield-api'
param dashboardAppName string = 'finshield-dashboard'

param apiImage string = 'mcr.microsoft.com/azuredocs/aci-helloworld:latest'
param dashboardImage string = 'mcr.microsoft.com/azuredocs/aci-helloworld:latest'

// 1. Azure Container Registry (ACR)
resource registry 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: registryName
  location: location
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: true
  }
}

// 2. Storage Account for Persistent DuckDB storage
resource storageAccount 'Microsoft.Storage/storageAccounts@2023-01-01' = {
  name: storageAccountName
  location: location
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    accessTier: 'Hot'
  }
}

// Storage File Share
resource fileServices 'Microsoft.Storage/storageAccounts/fileServices@2023-01-01' = {
  name: 'default'
  parent: storageAccount
}

resource share 'Microsoft.Storage/storageAccounts/fileServices/shares@2023-01-01' = {
  name: fileShareName
  parent: fileServices
  properties: {
    shareQuota: 5
  }
}

// 3. Azure Container Apps Managed Environment
resource environment 'Microsoft.App/managedEnvironments@2023-05-01' = {
  name: environmentName
  location: location
  properties: {
    zoneRedundant: false
  }
}

// Connect File Share to Container App Environment
resource envStorage 'Microsoft.App/managedEnvironments/storages@2023-05-01' = {
  name: 'duckdbstorage'
  parent: environment
  properties: {
    azureFile: {
      accountName: storageAccount.name
      accountKey: storageAccount.listKeys().keys[0].value
      shareName: fileShareName
      accessMode: 'ReadWrite'
    }
  }
}

// 4. FastAPI API Container App
resource apiApp 'Microsoft.App/containerApps@2023-05-01' = {
  name: apiAppName
  location: location
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: false // Internal only within ACA environment
        targetPort: 8000
        transport: 'auto'
      }
      secrets: [
        {
          name: 'registry-password'
          value: registry.listCredentials().passwords[0].value
        }
      ]
      registries: [
        {
          server: '${registry.name}.azurecr.io'
          username: registry.name
          passwordSecretRef: 'registry-password'
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'api-service'
          image: apiImage
          env: [
            {
              name: 'PYTHONUNBUFFERED'
              value: '1'
            }
          ]
          resources: {
            cpu: json('0.5')
            memory: '1.0Gi'
          }
          volumeMounts: [
            {
              volumeName: 'duckdb-volume'
              mountPath: '/app/data'
            }
          ]
        }
      ]
      volumes: [
        {
          name: 'duckdb-volume'
          storageType: 'AzureFile'
          storageName: 'duckdbstorage'
        }
      ]
    }
  }
}

// 5. Streamlit Dashboard Container App
resource dashboardApp 'Microsoft.App/containerApps@2023-05-01' = {
  name: dashboardAppName
  location: location
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true // Exposed to public internet
        targetPort: 8501
        transport: 'auto'
      }
      secrets: [
        {
          name: 'registry-password'
          value: registry.listCredentials().passwords[0].value
        }
      ]
      registries: [
        {
          server: '${registry.name}.azurecr.io'
          username: registry.name
          passwordSecretRef: 'registry-password'
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'dashboard-service'
          image: dashboardImage
          env: [
            {
              name: 'PYTHONUNBUFFERED'
              value: '1'
            }
            {
              name: 'API_URL'
              value: 'http://${apiApp.name}' // Internal ACA service discovery DNS
            }
          ]
          resources: {
            cpu: json('0.5')
            memory: '1.0Gi'
          }
        }
      ]
    }
  }
}

output acrLoginServer string = registry.properties.loginServer
output dashboardUrl string = 'https://${dashboardApp.properties.configuration.ingress.fqdn}'
