# HTTPS com Certbot (Let's Encrypt)

> Configurar certificado SSL gratuito e automático para o endpoint da API RAG.

---

## Pré-requisitos

- Domínio apontando para o IP do servidor (registro A no DNS)
- Nginx instalado e servindo na porta 80
- Porta 80 e 443 abertas no firewall

```bash
# Verificar que o domínio resolve para seu servidor
dig +short api.seudominio.com
# deve retornar o IP do seu servidor

# Verificar que a porta 80 está acessível
curl -I http://api.seudominio.com
```

---

## Instalação e emissão do certificado

```bash
# Instalar Certbot + plugin Nginx
sudo apt install -y certbot python3-certbot-nginx

# Emitir certificado e configurar Nginx automaticamente
sudo certbot --nginx -d api.seudominio.com

# Para múltiplos subdomínios
sudo certbot --nginx -d api.seudominio.com -d www.seudominio.com
```

O Certbot:
1. Emite o certificado via ACME challenge
2. Modifica o `nginx.conf` automaticamente com os paths do certificado
3. Configura redirecionamento HTTP → HTTPS

---

## Renovação automática

Os certificados Let's Encrypt expiram em 90 dias. O Certbot instala um timer systemd que renova automaticamente:

```bash
# Verificar que o timer está ativo
sudo systemctl status certbot.timer

# Testar renovação sem aplicar (dry run)
sudo certbot renew --dry-run

# Forçar renovação manual
sudo certbot renew --force-renewal
```

---

## Configuração Nginx pós-Certbot

O Certbot adiciona automaticamente as linhas SSL. Revisar e adicionar as configurações de segurança:

```nginx
# /etc/nginx/sites-available/rag
server {
    listen 443 ssl http2;
    server_name api.seudominio.com;

    # Preenchido pelo Certbot
    ssl_certificate /etc/letsencrypt/live/api.seudominio.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.seudominio.com/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

    # Headers de segurança
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options DENY always;
    add_header X-Content-Type-Options nosniff always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'none'" always;

    # CORS (se necessário)
    add_header Access-Control-Allow-Origin "https://app.seudominio.com" always;
    add_header Access-Control-Allow-Methods "GET, POST, OPTIONS" always;
    add_header Access-Control-Allow-Headers "Authorization, Content-Type" always;

    location / {
        proxy_pass http://rag_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        proxy_read_timeout 120s;
    }
}

server {
    listen 80;
    server_name api.seudominio.com;
    return 301 https://$host$request_uri;
}
```

---

## Firewall (UFW)

```bash
# Habilitar UFW
sudo ufw enable

# Regras essenciais
sudo ufw allow ssh           # porta 22 — NUNCA fechar antes de habilitar
sudo ufw allow 'Nginx Full'  # portas 80 e 443

# Qdrant e outros serviços — apenas acesso local (não expor à internet)
# não é necessário allow para 6333 se só acessa localmente

# Verificar regras
sudo ufw status verbose
```

---

## Verificando a segurança do SSL

```bash
# Testar grade SSL (A+ esperado)
curl -s "https://api.ssllabs.com/api/v3/analyze?host=api.seudominio.com&publish=off&all=done" \
  | python3 -m json.tool | grep '"grade"'

# Verificar headers de segurança
curl -sI https://api.seudominio.com | grep -E "Strict|Frame|Content-Type|XSS"
```

---

## Wildcard certificate (para múltiplos subdomínios)

```bash
# Requer configuração de DNS challenge (não HTTP challenge)
sudo certbot certonly \
  --manual \
  --preferred-challenges dns \
  -d "*.seudominio.com" \
  -d seudominio.com
```

> Para wildcard, use o plugin do seu provedor DNS (Cloudflare, Route53, etc.) para automação total.

---

## Leitura seguinte

- [Cloud gerenciado AWS](../04-cloud/01-aws.md)
- [Cloud gerenciado GCP](../04-cloud/02-gcp.md)
- [Segurança — boas práticas](../../08-seguranca/02-boas-praticas.md)
