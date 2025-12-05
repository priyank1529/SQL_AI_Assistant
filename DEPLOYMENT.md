# Deployment Guide

## Quick Start - Deploy to Streamlit Cloud

### Prerequisites
- GitHub account
- OpenAI API key
- 5 minutes

### Steps

1. **Push to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/YOUR_USERNAME/sql-agent.git
   git push -u origin main
   ```

2. **Deploy on Streamlit Cloud**
   - Go to [share.streamlit.io](https://share.streamlit.io)
   - Click "New app"
   - Select repository: `YOUR_USERNAME/sql-agent`
   - Main file: `app.py`
   - Click "Deploy"

3. **Add Secrets**
   - In app settings, go to "Secrets"
   - Add:
     ```toml
     OPENAI_API_KEY = "sk-your-key-here"
     ```

4. **Done!** Your app is live at `https://YOUR_APP_NAME.streamlit.app`

## Alternative Deployments

### Docker Deployment

1. **Create Dockerfile**
   ```dockerfile
   FROM python:3.10-slim

   WORKDIR /app

   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt

   COPY . .

   EXPOSE 8501

   CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
   ```

2. **Build and run**
   ```bash
   docker build -t sql-agent .
   docker run -p 8501:8501 -e OPENAI_API_KEY=your_key sql-agent
   ```

### AWS EC2 Deployment

1. **Launch EC2 instance** (Ubuntu 22.04, t2.medium)

2. **SSH and setup**
   ```bash
   sudo apt update
   sudo apt install python3.10 python3-pip nginx -y
   ```

3. **Clone and install**
   ```bash
   git clone https://github.com/YOUR_USERNAME/sql-agent.git
   cd sql-agent
   pip3 install -r requirements.txt
   ```

4. **Create systemd service** (`/etc/systemd/system/sql-agent.service`)
   ```ini
   [Unit]
   Description=SQL Agent
   After=network.target

   [Service]
   User=ubuntu
   WorkingDirectory=/home/ubuntu/sql-agent
   Environment="OPENAI_API_KEY=your_key"
   ExecStart=/usr/local/bin/streamlit run app.py --server.port=8501
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

5. **Start service**
   ```bash
   sudo systemctl enable sql-agent
   sudo systemctl start sql-agent
   ```

6. **Configure Nginx** (`/etc/nginx/sites-available/sql-agent`)
   ```nginx
   server {
       listen 80;
       server_name your-domain.com;

       location / {
           proxy_pass http://localhost:8501;
           proxy_http_version 1.1;
           proxy_set_header Upgrade $http_upgrade;
           proxy_set_header Connection "upgrade";
           proxy_set_header Host $host;
       }
   }
   ```

### Heroku Deployment

1. **Create Procfile**
   ```
   web: streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
   ```

2. **Deploy**
   ```bash
   heroku create your-app-name
   heroku config:set OPENAI_API_KEY=your_key
   git push heroku main
   ```

## Production Checklist

### Security
- [ ] OpenAI API key in environment variables
- [ ] Database credentials encrypted
- [ ] Read-only database user
- [ ] Query validation enabled
- [ ] HTTPS enabled
- [ ] Rate limiting configured

### Performance
- [ ] Connection pool size optimized
- [ ] Query timeout configured
- [ ] Result size limits set
- [ ] Caching enabled

### Monitoring
- [ ] Logging configured
- [ ] Error tracking setup
- [ ] Performance monitoring
- [ ] Query audit log

### Maintenance
- [ ] Regular backups
- [ ] Update schedule
- [ ] Incident response plan
- [ ] Documentation current

## Environment Variables

Required:
```bash
OPENAI_API_KEY=sk-...
```

Optional:
```bash
LOG_LEVEL=INFO
```

## Database Configuration

### MySQL
```python
# Read-only user
CREATE USER 'sql_agent_ro'@'%' IDENTIFIED BY 'password';
GRANT SELECT ON database_name.* TO 'sql_agent_ro'@'%';
FLUSH PRIVILEGES;
```

### PostgreSQL
```sql
-- Read-only user
CREATE USER sql_agent_ro WITH PASSWORD 'password';
GRANT CONNECT ON DATABASE database_name TO sql_agent_ro;
GRANT USAGE ON SCHEMA public TO sql_agent_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO sql_agent_ro;
```

## Scaling

### Horizontal Scaling
- Use load balancer (AWS ELB, Nginx)
- Deploy multiple instances
- Shared session state (Redis)

### Database Connection Pool
```python
# src/config/settings.py
CONNECTION_POOL_SIZE = 10  # Increase for more concurrent users
```

### Caching
- Enable query result caching
- Cache schema information
- Use Redis for distributed cache

## Troubleshooting

### High Memory Usage
- Reduce `MAX_RESULT_ROWS`
- Enable result pagination
- Clear query history regularly

### Slow Queries
- Optimize database indexes
- Reduce `MAX_QUERY_TIMEOUT`
- Review generated SQL

### Connection Pool Exhaustion
- Increase `CONNECTION_POOL_SIZE`
- Reduce session timeout
- Monitor active connections

## Support

For deployment issues:
1. Check logs: `app.log`
2. Review configuration
3. Contact support team

## Version History

- v1.0.0 - Initial production release
