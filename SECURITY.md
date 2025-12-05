# Security Documentation

## Overview

This application implements multiple layers of security to prevent SQL injection, unauthorized access, and data breaches.

## Security Features

### 1. SQL Injection Prevention

#### Query Validation
All queries undergo strict validation before execution:

```python
# Automatic validation in src/security/query_validator.py
- Whitelist approach: Only SELECT queries allowed
- Pattern detection for injection attempts
- Keyword blocking (DROP, DELETE, etc.)
- Length limits on queries
```

#### Blocked Patterns
- `UNION SELECT` attacks
- `OR 1=1` logic manipulation
- Stacked queries (`;DROP TABLE`)
- Hexadecimal encoding
- Comment-based attacks (`--`, `/*`)
- Dynamic SQL execution

#### Example Blocked Queries
```sql
-- BLOCKED: Union injection
SELECT * FROM users UNION SELECT * FROM passwords;

-- BLOCKED: Logic manipulation
SELECT * FROM users WHERE id = 1 OR 1=1;

-- BLOCKED: Stacked query
SELECT * FROM users; DROP TABLE users;

-- BLOCKED: Non-SELECT operation
DELETE FROM users WHERE id = 1;
```

### 2. Credential Encryption

#### At Rest
- Database passwords encrypted using Fernet (symmetric encryption)
- Encryption keys stored in session state
- Keys rotated per session

```python
# src/security/encryption.py
class EncryptionManager:
    - Uses cryptography.fernet
    - 128-bit AES encryption
    - Base64 encoded output
```

#### In Transit
- HTTPS recommended for production
- Credentials never logged or displayed
- Secure session management

### 3. Access Control

#### Database User Permissions
**Recommended Setup:**
```sql
-- MySQL
CREATE USER 'sql_agent_ro'@'%' IDENTIFIED BY 'strong_password';
GRANT SELECT ON database_name.* TO 'sql_agent_ro'@'%';
FLUSH PRIVILEGES;

-- PostgreSQL
CREATE USER sql_agent_ro WITH PASSWORD 'strong_password';
GRANT CONNECT ON DATABASE database_name TO sql_agent_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO sql_agent_ro;
```

#### Query Restrictions
- Read-only operations (SELECT, SHOW, DESCRIBE)
- No DDL (CREATE, ALTER, DROP)
- No DML (INSERT, UPDATE, DELETE)
- No DCL (GRANT, REVOKE)

### 4. Rate Limiting & Timeouts

#### Query Timeout
```python
MAX_QUERY_TIMEOUT = 30  # seconds
```
Prevents:
- Resource exhaustion
- Denial of service
- Runaway queries

#### Result Size Limits
```python
MAX_RESULT_ROWS = 10000
```
Prevents:
- Memory exhaustion
- Bandwidth abuse
- Performance degradation

### 5. Input Validation

#### User Input
- Query length validation
- Character encoding checks
- Sanitization of markdown formatting

#### Database Input
- Connection parameters validated
- Host/port format verification
- Dialect whitelist enforcement

### 6. Logging & Monitoring

#### Security Events Logged
- Failed validation attempts
- Blocked queries
- Connection failures
- Unusual query patterns

#### Log Levels
```python
WARNING: Blocked/suspicious queries
ERROR: Execution failures
INFO: Normal operations
```

#### Log Files
- `app.log` - Application logs
- No sensitive data logged (passwords redacted)

### 7. Connection Security

#### Connection Pooling
- Limited pool size prevents exhaustion
- Automatic connection recycling
- Pre-ping for connection validation

```python
CONNECTION_POOL_SIZE = 5
CONNECTION_POOL_RECYCLE = 3600  # seconds
```

#### SSL/TLS Support
Configure in connection string:
```python
# MySQL
f"mysql+pymysql://{user}:{pwd}@{host}:{port}/{db}?ssl_ca=/path/to/ca.pem"

# PostgreSQL
f"postgresql://{user}:{pwd}@{host}:{port}/{db}?sslmode=require"
```

## Configuration

### Security Settings
File: `src/config/settings.py`

```python
@dataclass
class SecurityConfig:
    MAX_QUERY_LENGTH: int = 5000
    ENABLE_QUERY_VALIDATION: bool = True
    DISALLOWED_KEYWORDS: list = [
        'DROP DATABASE',
        'DROP SCHEMA',
        'TRUNCATE DATABASE',
        'DELETE FROM',
        'DROP USER',
        'CREATE USER',
        'GRANT ALL',
        'REVOKE ALL',
        '--',
        '/*',
        'xp_',
        'sp_',
    ]
```

### Environment Variables

**Required:**
```bash
OPENAI_API_KEY=sk-...  # Never commit this!
```

**Optional:**
```bash
LOG_LEVEL=INFO
SQL_AGENT_ENCRYPTION_KEY=...  # Custom encryption key
```

## Best Practices

### For Administrators

1. **Use Read-Only Database Users**
   - Create dedicated users with SELECT-only permissions
   - Never use admin/root credentials

2. **Enable HTTPS**
   - Use SSL/TLS for production deployments
   - Configure reverse proxy (Nginx, Apache)

3. **Monitor Logs**
   - Regularly review `app.log`
   - Alert on WARNING/ERROR patterns
   - Track query patterns

4. **Regular Updates**
   - Keep dependencies updated
   - Monitor security advisories
   - Apply patches promptly

5. **Network Security**
   - Use firewall rules
   - Restrict database access by IP
   - Use VPN for remote access

### For Users

1. **API Keys**
   - Never share API keys
   - Use environment variables
   - Rotate keys regularly

2. **Queries**
   - Review generated SQL before execution
   - Start with limited data queries
   - Monitor query performance

3. **Data Sensitivity**
   - Don't query sensitive data unnecessarily
   - Be aware of result set visibility
   - Follow data privacy regulations

## Incident Response

### If SQL Injection Suspected

1. **Immediate Actions**
   - Check `app.log` for blocked queries
   - Review recent query history
   - Verify database permissions

2. **Investigation**
   - Analyze query patterns
   - Check for unauthorized access
   - Review database audit logs

3. **Remediation**
   - Update validation rules if needed
   - Rotate credentials
   - Patch vulnerabilities

### Reporting Security Issues

If you discover a security vulnerability:

1. **Do NOT** open a public issue
2. Contact security team directly
3. Provide detailed information:
   - Description of vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

## Compliance

### Data Protection
- GDPR compliant (data minimization)
- No persistent storage of query results
- Session-based credential storage

### Audit Trail
- Query history tracked per session
- Execution logs maintained
- User actions recorded

## Security Checklist

### Pre-Deployment
- [ ] Read-only database user created
- [ ] SSL/TLS configured
- [ ] Environment variables set
- [ ] Firewall rules configured
- [ ] Logging enabled
- [ ] Query validation enabled
- [ ] Rate limiting configured
- [ ] HTTPS enabled

### Post-Deployment
- [ ] Monitor logs daily
- [ ] Review query patterns weekly
- [ ] Update dependencies monthly
- [ ] Audit permissions quarterly
- [ ] Test backups regularly
- [ ] Review security policies annually

## Technical Details

### Validation Algorithm
```python
1. Check query length < MAX_QUERY_LENGTH
2. Scan for disallowed keywords
3. Check for injection patterns using regex
4. Verify query is read-only (SELECT/SHOW/DESCRIBE)
5. Sanitize formatting (remove markdown, extra whitespace)
6. Return validated query or error
```

### Encryption Details
- **Algorithm**: Fernet (AES 128-bit CBC + HMAC)
- **Key Derivation**: PBKDF2
- **Format**: Base64 encoded
- **Library**: cryptography (PyCA)

### Thread Safety
- Connection pooling with SQLAlchemy
- Thread-safe session management
- Concurrent query execution support

## References

- [OWASP SQL Injection](https://owasp.org/www-community/attacks/SQL_Injection)
- [SQLAlchemy Security](https://docs.sqlalchemy.org/en/20/core/security.html)
- [Python Cryptography](https://cryptography.io/en/latest/)
- [Streamlit Security](https://docs.streamlit.io/library/advanced-features/security)

## Version

**Last Updated**: 2025-12-05
**Version**: 1.0.0
**Review Date**: 2026-03-05
