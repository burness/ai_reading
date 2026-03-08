# AI Reading 部署指南

本文档提供详细的部署说明，包括开发环境、生产环境和Docker部署。

## 📋 目录

- [系统要求](#系统要求)
- [开发环境部署](#开发环境部署)
- [生产环境部署](#生产环境部署)
- [Docker部署](#docker部署)
- [Nginx配置](#nginx配置)
- [系统监控](#系统监控)
- [备份与恢复](#备份与恢复)
- [故障排除](#故障排除)

## 系统要求

### 硬件要求

- **CPU**: 2核心或以上
- **内存**: 4GB RAM或以上（推荐8GB）
- **存储**: 20GB可用空间或以上（根据论文存储需求调整）
- **网络**: 稳定的互联网连接

### 软件要求

- **操作系统**: Linux (Ubuntu 20.04+推荐), macOS 10.14+, Windows 10+
- **Python**: 3.8 或更高版本
- **数据库**: SQLite 3.x（已包含在Python中）
- **Web服务器**（生产环境）: Nginx 或 Apache

## 开发环境部署

### 1. 安装Python

#### Linux (Ubuntu/Debian)

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv
```

#### macOS

```bash
brew install python@3.9
```

#### Windows

从 [Python官网](https://www.python.org/downloads/) 下载并安装。

### 2. 克隆项目

```bash
git clone <repository-url>
cd ai_reading
```

### 3. 创建虚拟环境

```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

### 4. 安装依赖

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
SECRET_KEY=your-dev-secret-key
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4

MAX_PAPERS_PER_SEARCH=10
MAX_PDF_SIZE_MB=50

FLASK_ENV=development
FLASK_DEBUG=True
```

### 6. 初始化数据库

数据库会在首次运行时自动创建，也可以手动初始化：

```python
from backend.services.database import Database
from config import Config

db = Database(Config.DATABASE_PATH)
print("Database initialized successfully!")
```

### 7. 启动开发服务器

```bash
python backend/app.py
```

或使用启动脚本：

```bash
./start.sh
```

访问 `http://localhost:5000` 查看应用。

## 生产环境部署

### 1. 准备服务器

#### 更新系统

```bash
sudo apt update
sudo apt upgrade -y
```

#### 安装必要软件

```bash
sudo apt install -y python3 python3-pip python3-venv nginx
```

### 2. 创建应用用户

```bash
sudo useradd -m -s /bin/bash aireading
sudo usermod -aG sudo aireading
```

### 3. 部署应用

```bash
# 切换到应用用户
sudo su - aireading

# 克隆项目
git clone <repository-url> /home/aireading/ai_reading
cd /home/aireading/ai_reading

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn
```

### 4. 配置生产环境变量

```bash
cp .env.example .env
nano .env
```

生产环境配置示例：

```env
SECRET_KEY=your-very-secure-secret-key-here-use-random-string
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4

MAX_PAPERS_PER_SEARCH=20
MAX_PDF_SIZE_MB=100

FLASK_ENV=production
FLASK_DEBUG=False
```

**重要**: 
- `SECRET_KEY` 应该是一个长的随机字符串
- `FLASK_DEBUG` 必须设置为 `False`

### 5. 创建Systemd服务

创建服务文件：

```bash
sudo nano /etc/systemd/system/aireading.service
```

内容：

```ini
[Unit]
Description=AI Reading Application
After=network.target

[Service]
User=aireading
Group=aireading
WorkingDirectory=/home/aireading/ai_reading
Environment="PATH=/home/aireading/ai_reading/venv/bin"
ExecStart=/home/aireading/ai_reading/venv/bin/gunicorn \
          --workers 4 \
          --bind unix:aireading.sock \
          --timeout 120 \
          --access-logfile /home/aireading/ai_reading/logs/access.log \
          --error-logfile /home/aireading/ai_reading/logs/error.log \
          backend.app:create_app()
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务：

```bash
sudo systemctl start aireading
sudo systemctl enable aireading
sudo systemctl status aireading
```

### 6. 配置Nginx

创建Nginx配置：

```bash
sudo nano /etc/nginx/sites-available/aireading
```

内容：

```nginx
server {
    listen 80;
    server_name your-domain.com;  # 替换为你的域名或IP

    location / {
        include proxy_params;
        proxy_pass http://unix:/home/aireading/ai_reading/aireading.sock;
        proxy_read_timeout 120s;
        proxy_connect_timeout 120s;
    }

    location /static {
        alias /home/aireading/ai_reading/frontend/static;
        expires 30d;
    }

    # 增加上传文件大小限制
    client_max_body_size 100M;
}
```

启用配置：

```bash
sudo ln -s /etc/nginx/sites-available/aireading /etc/nginx/sites-enabled
sudo nginx -t
sudo systemctl restart nginx
```

### 7. 配置防火墙

```bash
sudo ufw allow 'Nginx Full'
sudo ufw enable
```

### 8. 配置SSL（可选但推荐）

使用Let's Encrypt：

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

## Docker部署

### 1. 创建Dockerfile

在项目根目录创建 `Dockerfile`：

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install gunicorn

# 复制应用代码
COPY . .

# 创建数据目录
RUN mkdir -p data/papers data/cache logs

# 暴露端口
EXPOSE 5000

# 设置环境变量
ENV FLASK_ENV=production
ENV FLASK_DEBUG=False

# 启动命令
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "backend.app:create_app()"]
```

### 2. 创建docker-compose.yml

```yaml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "5000:5000"
    environment:
      - SECRET_KEY=${SECRET_KEY}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - OPENAI_MODEL=${OPENAI_MODEL:-gpt-4}
      - FLASK_ENV=production
      - FLASK_DEBUG=False
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    restart: always
```

### 3. 构建和运行

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

## Nginx配置

### 完整配置示例

```nginx
upstream aireading {
    server unix:/home/aireading/ai_reading/aireading.sock fail_timeout=0;
}

server {
    listen 80;
    server_name your-domain.com www.your-domain.com;
    
    # 重定向到HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com www.your-domain.com;

    # SSL证书
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    # SSL配置
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # 安全头
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    # 日志
    access_log /var/log/nginx/aireading_access.log;
    error_log /var/log/nginx/aireading_error.log;

    # 静态文件
    location /static {
        alias /home/aireading/ai_reading/frontend/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # 应用代理
    location / {
        proxy_pass http://aireading;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # 超时设置
        proxy_connect_timeout 120s;
        proxy_send_timeout 120s;
        proxy_read_timeout 120s;
    }

    # 上传文件大小限制
    client_max_body_size 100M;

    # Gzip压缩
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript application/javascript application/json application/xml;
}
```

## 系统监控

### 1. 日志管理

#### 应用日志

```bash
# 查看应用日志
tail -f /home/aireading/ai_reading/logs/error.log

# 查看访问日志
tail -f /home/aireading/ai_reading/logs/access.log
```

#### Nginx日志

```bash
# 查看Nginx访问日志
tail -f /var/log/nginx/access.log

# 查看Nginx错误日志
tail -f /var/log/nginx/error.log
```

### 2. 系统监控

#### 使用systemd查看状态

```bash
sudo systemctl status aireading
```

#### 查看资源使用

```bash
# CPU和内存使用
top

# 磁盘使用
df -h

# 查看应用进程
ps aux | grep gunicorn
```

### 3. 性能监控

安装监控工具：

```bash
sudo apt install htop iotop
```

## 备份与恢复

### 1. 数据备份脚本

创建备份脚本 `backup.sh`：

```bash
#!/bin/bash

BACKUP_DIR="/home/aireading/backups"
DATE=$(date +%Y%m%d_%H%M%S)
APP_DIR="/home/aireading/ai_reading"

# 创建备份目录
mkdir -p $BACKUP_DIR

# 备份数据库
cp $APP_DIR/data/papers.db $BACKUP_DIR/papers_$DATE.db

# 备份论文文件
tar -czf $BACKUP_DIR/papers_$DATE.tar.gz -C $APP_DIR/data papers

# 备份配置
cp $APP_DIR/.env $BACKUP_DIR/env_$DATE.backup

# 删除30天前的备份
find $BACKUP_DIR -type f -mtime +30 -delete

echo "Backup completed: $DATE"
```

设置定时备份：

```bash
crontab -e
```

添加：

```
0 2 * * * /home/aireading/ai_reading/backup.sh >> /home/aireading/logs/backup.log 2>&1
```

### 2. 数据恢复

```bash
# 恢复数据库
cp /home/aireading/backups/papers_YYYYMMDD_HHMMSS.db /home/aireading/ai_reading/data/papers.db

# 恢复论文文件
tar -xzf /home/aireading/backups/papers_YYYYMMDD_HHMMSS.tar.gz -C /home/aireading/ai_reading/data

# 重启服务
sudo systemctl restart aireading
```

## 故障排除

### 常见问题

#### 1. 服务无法启动

检查日志：

```bash
sudo journalctl -u aireading -n 50
```

常见原因：
- 环境变量配置错误
- 端口被占用
- 权限问题

#### 2. Nginx 502错误

检查：
- Gunicorn服务是否运行
- Socket文件权限
- Nginx配置是否正确

```bash
# 检查服务状态
sudo systemctl status aireading

# 检查socket文件
ls -la /home/aireading/ai_reading/aireading.sock

# 检查Nginx错误日志
tail -f /var/log/nginx/error.log
```

#### 3. 翻译功能失败

检查：
- OpenAI API密钥是否有效
- API配额是否充足
- 网络连接是否正常

#### 4. 磁盘空间不足

```bash
# 查看磁盘使用
df -h

# 清理缓存
rm -rf /home/aireading/ai_reading/data/cache/*

# 清理旧论文
# 手动删除不需要的论文文件
```

### 性能优化

#### 1. 增加Worker数量

编辑systemd服务文件：

```bash
sudo nano /etc/systemd/system/aireading.service
```

修改workers数量（建议：CPU核心数 × 2 + 1）：

```
--workers 4
```

#### 2. 启用数据库索引

数据库已自动创建索引，如需手动优化：

```sql
CREATE INDEX IF NOT EXISTS idx_papers_created_at ON papers(created_at);
CREATE INDEX IF NOT EXISTS idx_paper_tags_paper_id ON paper_tags(paper_id);
```

#### 3. 启用缓存

翻译缓存默认启用，可在 `.env` 中调整：

```env
TRANSLATION_CACHE_ENABLED=True
CACHE_EXPIRY_DAYS=30
```

## 安全建议

1. **定期更新**: 保持系统和依赖包更新
2. **强密码**: 使用强随机SECRET_KEY
3. **防火墙**: 只开放必要端口
4. **SSL**: 启用HTTPS加密
5. **备份**: 定期备份数据
6. **监控**: 设置日志监控和告警
7. **权限**: 使用专用用户运行应用
8. **API密钥**: 保护好OpenAI API密钥，不要提交到版本控制

## 更新部署

```bash
# 切换到应用用户
sudo su - aireading
cd /home/aireading/ai_reading

# 拉取最新代码
git pull origin main

# 激活虚拟环境
source venv/bin/activate

# 更新依赖
pip install -r requirements.txt

# 退出应用用户
exit

# 重启服务
sudo systemctl restart aireading

# 检查状态
sudo systemctl status aireading
```

## 联系支持

如遇到部署问题，请：
1. 查看应用日志
2. 查看系统日志
3. 创建Issue并提供详细错误信息

---

**注意**: 生产环境部署前，请确保充分测试并理解所有配置选项。
