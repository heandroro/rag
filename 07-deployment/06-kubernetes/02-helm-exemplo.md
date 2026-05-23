# Helm Chart — Exemplo Prático

> Empacotar todos os manifests Kubernetes do sistema RAG em um Helm chart parametrizável e reutilizável por ambiente.

---

## Por que Helm

- Parametrizar a mesma configuração para dev/staging/produção com `values.yaml`
- Rollback com um único comando (`helm rollback`)
- Versionamento do deployment como pacote
- Reutilização: instalar múltiplas instâncias do mesmo chart (multi-tenant)

---

## Estrutura do chart

```
charts/rag/
├── Chart.yaml
├── values.yaml              # valores padrão
├── values-staging.yaml      # overrides para staging
├── values-prod.yaml         # overrides para produção
└── templates/
    ├── _helpers.tpl
    ├── namespace.yaml
    ├── configmap.yaml
    ├── secret.yaml
    ├── deployment-api.yaml
    ├── service-api.yaml
    ├── statefulset-qdrant.yaml
    ├── service-qdrant.yaml
    ├── ingress.yaml
    └── hpa.yaml
```

---

## Chart.yaml

```yaml
apiVersion: v2
name: rag
description: Sistema RAG com LangChain e Qdrant
type: application
version: 1.0.0
appVersion: "1.0.0"
maintainers:
  - name: sua-equipe
keywords:
  - rag
  - llm
  - vector-search
```

---

## values.yaml

```yaml
# Valores padrão (desenvolvimento)
namespace: rag

image:
  repository: sua-registry/rag-api
  tag: "latest"
  pullPolicy: IfNotPresent

api:
  replicaCount: 1
  resources:
    requests:
      cpu: "250m"
      memory: "512Mi"
    limits:
      cpu: "1000m"
      memory: "1Gi"

qdrant:
  image: qdrant/qdrant:v1.7.4
  storage:
    size: "10Gi"
    storageClass: "standard"
  resources:
    requests:
      cpu: "250m"
      memory: "512Mi"
    limits:
      cpu: "2000m"
      memory: "4Gi"

config:
  embeddingModel: "text-embedding-3-small"
  llmModel: "gpt-4o-mini"
  retrieverK: "5"
  logLevel: "info"

ingress:
  enabled: true
  host: "api.seudominio.com"
  tlsEnabled: true
  clusterIssuer: "letsencrypt-prod"
  rateLimit: "10"

hpa:
  enabled: false
  minReplicas: 1
  maxReplicas: 5
  targetCPUUtilization: 70

# Segredos: passar via --set ou sealed-secrets
secrets:
  openaiApiKey: ""
  apiToken: ""
```

---

## values-prod.yaml

```yaml
# Override para produção — usar com: helm upgrade --values values-prod.yaml
image:
  tag: "1.2.3"      # versão específica em produção
  pullPolicy: Always

api:
  replicaCount: 3

qdrant:
  storage:
    size: "100Gi"
    storageClass: "ssd"   # storage class de SSD em produção
  resources:
    requests:
      memory: "2Gi"
    limits:
      memory: "8Gi"

config:
  logLevel: "warning"

hpa:
  enabled: true
  minReplicas: 3
  maxReplicas: 20
```

---

## templates/_helpers.tpl

```
{{/*
Nome completo do release
*/}}
{{- define "rag.fullname" -}}
{{- printf "%s-%s" .Release.Name .Chart.Name | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Labels padrão
*/}}
{{- define "rag.labels" -}}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}
```

---

## templates/deployment-api.yaml

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "rag.fullname" . }}-api
  namespace: {{ .Values.namespace }}
  labels:
    {{- include "rag.labels" . | nindent 4 }}
    app: rag-api
spec:
  replicas: {{ .Values.api.replicaCount }}
  selector:
    matchLabels:
      app: rag-api
  template:
    metadata:
      labels:
        app: rag-api
    spec:
      containers:
        - name: rag-api
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          imagePullPolicy: {{ .Values.image.pullPolicy }}
          ports:
            - containerPort: 8000
          envFrom:
            - configMapRef:
                name: {{ include "rag.fullname" . }}-config
            - secretRef:
                name: {{ include "rag.fullname" . }}-secrets
          resources:
            {{- toYaml .Values.api.resources | nindent 12 }}
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 10
            periodSeconds: 10
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 30
            periodSeconds: 30
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
```

---

## Comandos de uso

```bash
# Instalar (primeira vez)
helm install rag ./charts/rag \
  --namespace rag \
  --create-namespace \
  --set secrets.openaiApiKey="sk-..." \
  --set secrets.apiToken="meu-token"

# Upgrade para nova versão
helm upgrade rag ./charts/rag \
  --values charts/rag/values-prod.yaml \
  --set image.tag="1.3.0" \
  --set secrets.openaiApiKey="sk-..."

# Rollback para versão anterior
helm rollback rag 1

# Ver histórico de releases
helm history rag

# Remover (com volumes)
helm uninstall rag --namespace rag

# Dry-run — ver o que seria aplicado
helm upgrade rag ./charts/rag --dry-run --debug
```

---

## Sealed Secrets — segredos versionados com segurança

[Sealed Secrets](https://github.com/bitnami-labs/sealed-secrets) permite versionar segredos criptografados no Git:

```bash
# Instalar o controller
helm repo add sealed-secrets https://bitnami-labs.github.io/sealed-secrets
helm install sealed-secrets sealed-secrets/sealed-secrets -n kube-system

# Criar sealed secret a partir de um secret comum
kubectl create secret generic rag-secrets \
  --dry-run=client \
  --from-literal=OPENAI_API_KEY=sk-... \
  -o yaml | kubeseal --format yaml > charts/rag/templates/sealed-secret.yaml

# O sealed-secret pode ser versionado no Git com segurança
# O controller K8s decripta automaticamente usando a chave privada do cluster
```

---

## Leitura seguinte

- [RLS com pgvector (segurança)](../../08-seguranca/01-rls-pgvector.md)
- [Boas práticas de segurança](../../08-seguranca/02-boas-praticas.md)
