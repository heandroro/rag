# Gunicorn + Nginx em VPS

> Deploy de um sistema RAG em produção em servidor próprio ou VPS, com Gunicorn como servidor WSGI/ASGI e Nginx como reverse proxy.

---

## Arquitetura

```
Internet
    │
    ▼
 Nginx (porta 80/443)
    │   → HTTPS termination
    │   → Rate limiting
    │   → Compressão gzip
    ▼
Gunicorn (porta 8000, unix socket)
    │   → Worker pool
    │   → Restart automático de workers
    ▼
FastAPI app (RAG pipeline)
    │
    ├── Qdrant (porta 6333, container Docker)
    └── OpenAI API (externo)
```

---

## Pré-requisitos no servidor

```bash
# Ubuntu 22.04 / Debian 12
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3.11 python3.11-venv python3-pip nginx certbot python3-certbot-nginx git curl

# Verificar Python
python3.11 --version
```

---

## Estrutura de deployment

```
/opt/rag/
├── .env                    # variáveis de produção (chmod 600)
├── venv/                   # virtualenv
├── api/
│   ├── main.py
│   └── ...
├── logs/
│   ├── gunicorn_access.log
│   └── gunicorn_error.log
└── storage/
    └── (backups locais)
```

---

## Configurar o ambiente

```bash
# Criar diretório e usuário de serviço
sudo useradd --system --no-create-home --shell /bin/false raguser
sudo mkdir -p /opt/rag
sudo chown raguser:raguser /opt/rag

# Como raguser (ou com sudo su)
cd /opt/rag
git clone https://github.com/sua-org/seu-repo.git .

# Criar virtualenv e instalar dependências
python3.11 -m venv venv
source venv/bin/activate
pip install -r api/requirements.txt
pip install gunicorn uvicorn[standard]

# Configurar .env
cp .env.example .env
chmod 600 .env
nano .env   # preencher OPENAI_API_KEY, etc.
```

---

## Configuração do Gunicorn

```bash
# /opt/rag/gunicorn.conf.py
import multiprocessing

# Workers: (2 * CPUs) + 1 é o padrão para I/O bound
workers = (multiprocessing.cpu_count() * 2) + 1
worker_class = "uvicorn.workers.UvicornWorker"   # para FastAPI (ASGI)

bind = "unix:/tmp/rag.sock"   # unix socket — mais rápido que TCP local
timeout = 120                 # timeout para requests lentos (LLM pode demorar)
keepalive = 5
max_requests = 1000           # restart worker após N requests (evita memory leaks)
max_requests_jitter = 100

accesslog = "/opt/rag/logs/gunicorn_access.log"
errorlog = "/opt/rag/logs/gunicorn_error.log"
loglevel = "info"
```

---

## Systemd service

```ini
# /etc/systemd/system/rag.service
[Unit]
Description=RAG API Service
After=network.target

[Service]
Type=exec
User=raguser
Group=raguser
WorkingDirectory=/opt/rag
EnvironmentFile=/opt/rag/.env
ExecStart=/opt/rag/venv/bin/gunicorn \
    --config /opt/rag/gunicorn.conf.py \
    api.main:app
ExecReload=/bin/kill -s HUP $MAINPID
Restart=on-failure
RestartSec=5s
StandardOutput=journal
StandardError=journal
SyslogIdentifier=rag

# Hardening
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ReadWritePaths=/opt/rag/logs

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable rag
sudo systemctl start rag
sudo systemctl status rag
```

---

## Configuração do Nginx

```nginx
# /etc/nginx/sites-available/rag
upstream rag_backend {
    server unix:/tmp/rag.sock fail_timeout=0;
}

# Rate limiting
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=30r/m;

server {
    listen 80;
    server_name api.seudominio.com;

    # Redirecionar para HTTPS (configurar depois do Certbot)
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name api.seudominio.com;

    # SSL — preenchido pelo Certbot
    ssl_certificate /etc/letsencrypt/live/api.seudominio.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.seudominio.com/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;

    # Segurança
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000" always;

    location / {
        limit_req zone=api_limit burst=20 nodelay;

        proxy_pass http://rag_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeout generoso para LLMs
        proxy_read_timeout 120s;
        proxy_send_timeout 120s;

        # Buffer
        proxy_buffering off;    # desabilitar para streaming SSE
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/rag /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## Leitura seguinte

- [Systemd como serviço](./02-systemd-servico.md)
- [HTTPS com Certbot](./03-https-certbot.md)
