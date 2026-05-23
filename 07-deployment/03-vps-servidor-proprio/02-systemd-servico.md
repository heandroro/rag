# Systemd — Gerenciamento do Serviço

> Configurações avançadas de systemd para garantir que o serviço RAG seja confiável, se recupere de falhas e seja fácil de monitorar.

---

## Comandos essenciais

```bash
# Status do serviço
sudo systemctl status rag

# Iniciar / parar / reiniciar
sudo systemctl start rag
sudo systemctl stop rag
sudo systemctl restart rag

# Reload de configuração sem downtime (HUP signal)
sudo systemctl reload rag

# Ver logs em tempo real
sudo journalctl -u rag -f

# Ver últimas 100 linhas
sudo journalctl -u rag -n 100

# Logs de um período específico
sudo journalctl -u rag --since "2024-01-01" --until "2024-01-02"

# Habilitar na inicialização
sudo systemctl enable rag

# Desabilitar inicialização automática
sudo systemctl disable rag
```

---

## Service file completo com hardening

```ini
# /etc/systemd/system/rag.service
[Unit]
Description=RAG API Service
Documentation=https://github.com/sua-org/rag
After=network-online.target
Wants=network-online.target
# Se usa Docker para Qdrant:
# After=docker.service
# Requires=docker.service

[Service]
Type=exec
User=raguser
Group=raguser
WorkingDirectory=/opt/rag
EnvironmentFile=/opt/rag/.env

ExecStart=/opt/rag/venv/bin/gunicorn \
    --config /opt/rag/gunicorn.conf.py \
    api.main:app

# Reload graceful (SIGHUP sem downtime)
ExecReload=/bin/kill -s HUP $MAINPID

# Restart policy
Restart=on-failure
RestartSec=10s
StartLimitIntervalSec=60s
StartLimitBurst=3        # máximo 3 tentativas em 60 segundos

# Logging
StandardOutput=journal
StandardError=journal
SyslogIdentifier=rag

# Segurança (sandboxing)
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectControlGroups=yes
RestrictNamespaces=yes
ReadWritePaths=/opt/rag/logs /tmp

# Limites de recursos
LimitNOFILE=65536     # max file descriptors
MemoryMax=2G          # limite de RAM (ajustar conforme servidor)
CPUQuota=80%          # não monopolizar CPU

[Install]
WantedBy=multi-user.target
```

---

## Deploy sem downtime (rolling restart)

O Gunicorn suporta reload graceful: novos workers são iniciados com o novo código enquanto os antigos terminam as requisições em andamento.

```bash
# Workflow de deploy
cd /opt/rag
git pull origin main
source venv/bin/activate
pip install -r api/requirements.txt

# Reload graceful (não derruba conexões ativas)
sudo systemctl reload rag

# Verificar que está ok
sudo systemctl status rag
curl -s http://localhost:8000/health
```

---

## Monitoramento com journald

```bash
# Verificar erros das últimas 24h
sudo journalctl -u rag --since "24 hours ago" -p err

# Contar erros por hora (diagnóstico de problemas)
sudo journalctl -u rag --since "24 hours ago" | grep "ERROR" | \
  awk '{print $1, $2}' | cut -d: -f1 | uniq -c

# Exportar logs para análise
sudo journalctl -u rag --since "2024-01-01" -o json > rag_logs.json
```

---

## Script de healthcheck periódico

```bash
# /opt/rag/scripts/healthcheck.sh
#!/bin/bash
set -euo pipefail

HEALTH_URL="http://localhost:8000/health"
MAX_RETRIES=3
RETRY_DELAY=5

for i in $(seq 1 $MAX_RETRIES); do
    if curl -sf "$HEALTH_URL" > /dev/null 2>&1; then
        exit 0
    fi
    sleep $RETRY_DELAY
done

# Falha após N tentativas — logar e reiniciar
echo "$(date): healthcheck falhou após $MAX_RETRIES tentativas" >> /opt/rag/logs/healthcheck.log
systemctl restart rag
```

```ini
# /etc/systemd/system/rag-healthcheck.service
[Unit]
Description=RAG Healthcheck

[Service]
Type=oneshot
ExecStart=/opt/rag/scripts/healthcheck.sh
```

```ini
# /etc/systemd/system/rag-healthcheck.timer
[Unit]
Description=RAG Healthcheck Timer

[Timer]
OnBootSec=2min
OnUnitActiveSec=5min    # verificar a cada 5 minutos

[Install]
WantedBy=timers.target
```

```bash
chmod +x /opt/rag/scripts/healthcheck.sh
sudo systemctl enable --now rag-healthcheck.timer
```

---

## Múltiplos serviços com systemd (Qdrant + API)

```bash
# Subir toda a stack com um comando
sudo systemctl start qdrant rag nginx

# Ordem correta usando dependências no Unit
# (rag.service já tem After=qdrant.service se configurado)
```

---

## Leitura seguinte

- [HTTPS com Certbot](./03-https-certbot.md)
- [Cloud gerenciado AWS](../04-cloud/01-aws.md)
