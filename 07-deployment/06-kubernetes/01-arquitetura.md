# RAG em Kubernetes — Arquitetura

> Manifests Kubernetes para um sistema RAG em produção: Deployment, Service, ConfigMap, Secret, Ingress, PersistentVolumeClaim e HPA.

---

## Quando Kubernetes faz sentido para RAG

- Produto com múltiplas equipes e serviços interdependentes
- Necessidade de escalonamento automático baseado em carga
- Alta disponibilidade com múltiplas réplicas
- Ambiente multi-tenant com isolamento por namespace
- Já existe cluster K8s na organização

**Não use K8s** se você tem uma única API e uma equipe pequena — VPS com Docker Compose é mais simples e mais barato.

---

## Arquitetura dos componentes

```
Ingress (nginx-ingress / cert-manager)
    │
    ├── Service: rag-api → Deployment: rag-api (2–10 pods)
    │                          │
    │                          ├── ConfigMap: rag-config
    │                          └── Secret: rag-secrets
    │
    └── Service: qdrant → StatefulSet: qdrant (1–3 pods)
                               │
                               └── PersistentVolumeClaim: qdrant-storage
```

---

## Namespace

```yaml
# namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: rag
  labels:
    app: rag
```

---

## ConfigMap — configurações não-sensíveis

```yaml
# configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: rag-config
  namespace: rag
data:
  QDRANT_URL: "http://qdrant:6333"
  EMBEDDING_MODEL: "text-embedding-3-small"
  LLM_MODEL: "gpt-4o-mini"
  RETRIEVER_K: "5"
  LOG_LEVEL: "info"
```

---

## Secret — dados sensíveis

```yaml
# secret.yaml
# NUNCA versionar com valores reais — use sealed-secrets ou external-secrets
apiVersion: v1
kind: Secret
metadata:
  name: rag-secrets
  namespace: rag
type: Opaque
stringData:
  OPENAI_API_KEY: "sk-..."      # substituir por referência ao vault
  API_TOKEN: "token-secreto"
```

---

## Deployment da API RAG

```yaml
# deployment-api.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: rag-api
  namespace: rag
  labels:
    app: rag-api
spec:
  replicas: 2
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
          image: sua-registry/rag-api:1.0.0    # fixar versão, nunca :latest em prod
          ports:
            - containerPort: 8000
          envFrom:
            - configMapRef:
                name: rag-config
            - secretRef:
                name: rag-secrets
          resources:
            requests:
              cpu: "250m"
              memory: "512Mi"
            limits:
              cpu: "1000m"
              memory: "1Gi"
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 10
            periodSeconds: 10
            failureThreshold: 3
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 30
            periodSeconds: 30
            failureThreshold: 3
      # Segurança
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
```

---

## Service da API RAG

```yaml
# service-api.yaml
apiVersion: v1
kind: Service
metadata:
  name: rag-api
  namespace: rag
spec:
  selector:
    app: rag-api
  ports:
    - port: 80
      targetPort: 8000
  type: ClusterIP    # expor via Ingress, não diretamente
```

---

## StatefulSet do Qdrant

```yaml
# statefulset-qdrant.yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: qdrant
  namespace: rag
spec:
  serviceName: qdrant
  replicas: 1     # aumentar para cluster Qdrant (requer configuração adicional)
  selector:
    matchLabels:
      app: qdrant
  template:
    metadata:
      labels:
        app: qdrant
    spec:
      containers:
        - name: qdrant
          image: qdrant/qdrant:v1.7.4
          ports:
            - containerPort: 6333    # REST
            - containerPort: 6334    # gRPC
          volumeMounts:
            - name: qdrant-storage
              mountPath: /qdrant/storage
          resources:
            requests:
              cpu: "250m"
              memory: "512Mi"
            limits:
              cpu: "2000m"
              memory: "4Gi"
          readinessProbe:
            httpGet:
              path: /healthz
              port: 6333
            initialDelaySeconds: 15
            periodSeconds: 10
  volumeClaimTemplates:
    - metadata:
        name: qdrant-storage
      spec:
        accessModes: ["ReadWriteOnce"]
        resources:
          requests:
            storage: 20Gi
        storageClassName: standard    # ajustar para o seu cloud provider
```

---

## Service do Qdrant

```yaml
# service-qdrant.yaml
apiVersion: v1
kind: Service
metadata:
  name: qdrant
  namespace: rag
spec:
  selector:
    app: qdrant
  ports:
    - name: rest
      port: 6333
      targetPort: 6333
    - name: grpc
      port: 6334
      targetPort: 6334
  type: ClusterIP    # nunca expor Qdrant diretamente à internet
```

---

## Ingress com TLS

```yaml
# ingress.yaml — requer nginx-ingress e cert-manager instalados
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: rag-ingress
  namespace: rag
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "120"
    nginx.ingress.kubernetes.io/limit-rps: "10"     # rate limiting
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - api.seudominio.com
      secretName: rag-tls
  rules:
    - host: api.seudominio.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: rag-api
                port:
                  number: 80
```

---

## HPA — Horizontal Pod Autoscaler

```yaml
# hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: rag-api-hpa
  namespace: rag
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: rag-api
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 80
```

---

## Deploy

```bash
# Aplicar todos os manifests
kubectl apply -f namespace.yaml
kubectl apply -f configmap.yaml
kubectl apply -f secret.yaml
kubectl apply -f statefulset-qdrant.yaml
kubectl apply -f service-qdrant.yaml
kubectl apply -f deployment-api.yaml
kubectl apply -f service-api.yaml
kubectl apply -f ingress.yaml
kubectl apply -f hpa.yaml

# Verificar status
kubectl get pods -n rag
kubectl get svc -n rag
kubectl describe ingress rag-ingress -n rag
```

---

## Leitura seguinte

- [Helm chart de exemplo](./02-helm-exemplo.md)
- [Segurança em RAG](../../08-seguranca/02-boas-praticas.md)
