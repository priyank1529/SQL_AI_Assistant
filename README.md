# SQL Agent Assistant 🤖

A production-ready, secure SQL query assistant powered by CrewAI agents that translates natural language into SQL queries.

## Features ✨

- 🤖 **AI-Powered Query Generation**: Convert natural language to SQL using CrewAI agents
- 🔒 **Enterprise Security**: Built-in SQL injection prevention and query validation
- ⚡ **High Performance**: Connection pooling, threading, and optimized execution
- 📊 **Intelligent Analysis**: Automatic insights and trend detection
- 🎯 **Production-Ready**: Comprehensive error handling, logging, and monitoring
- 🔐 **Encrypted Credentials**: Secure storage of database credentials
- 📈 **Query History**: Track and analyze query performance

## Architecture

```
SQL agent/
├── src/
│   ├── config/          # Configuration management
│   ├── database/        # Database connection and management
│   ├── agents/          # CrewAI agent definitions
│   ├── tasks/           # CrewAI task definitions
│   ├── tools/           # CrewAI tools for SQL operations
│   ├── security/        # Security and validation
│   └── utils/           # Utility functions
├── app.py               # Main Streamlit application
├── requirements.txt     # Python dependencies
└── .env                 # Environment variables (create this)
```

## Installation

### Prerequisites

- Python 3.10 or higher
- MySQL or PostgreSQL database
- OpenAI API key

### Setup

1. **Clone or download the repository**

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create .env file**
   ```bash
   cp .env.example .env
   ```

   Edit `.env` and add your OpenAI API key:
   ```
   OPENAI_API_KEY=your_openai_api_key_here
   ```

## Running Locally

```bash
streamlit run app.py
```

The application will open in your browser at `http://localhost:8501`

## Deployment to Streamlit Cloud

### Step 1: Prepare Your Repository

1. **Push code to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/yourusername/sql-agent.git
   git push -u origin main
   ```

2. **Create `.streamlit/config.toml` (optional)**
   ```toml
   [theme]
   primaryColor = "#FF4B4B"
   backgroundColor = "#FFFFFF"
   secondaryBackgroundColor = "#F0F2F6"
   textColor = "#262730"
   font = "sans serif"
   ```

### Step 2: Deploy on Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Sign in with GitHub
3. Click "New app"
4. Select your repository, branch, and `app.py`
5. Click "Advanced settings" and add:
   - **Secrets**: Add your `OPENAI_API_KEY`
   ```toml
   OPENAI_API_KEY = "your_key_here"
   ```
6. Click "Deploy"

### Step 3: Configure Secrets

In Streamlit Cloud settings, add these secrets:
```toml
OPENAI_API_KEY = "sk-..."
```

## Security Features 🔒

### SQL Injection Prevention

- **Query Validation**: All queries are validated before execution
- **Whitelist Approach**: Only SELECT queries allowed
- **Pattern Detection**: Identifies and blocks injection attempts
- **Parameterized Queries**: Uses SQLAlchemy with proper escaping

### Dangerous Operations Blocked

- DROP DATABASE/TABLE
- TRUNCATE
- DELETE without WHERE
- User management commands
- System stored procedures
- SQL comments in queries

### Additional Security

- **Encrypted Credentials**: Database passwords encrypted at rest
- **Query Timeout**: Prevents long-running queries
- **Result Size Limits**: Protects against memory exhaustion
- **Connection Pooling**: Managed database connections
- **Input Validation**: All user inputs validated

## Configuration

### Database Settings (`src/config/settings.py`)

```python
MAX_QUERY_TIMEOUT = 30        # seconds
MAX_RESULT_ROWS = 10000       # maximum rows returned
CONNECTION_POOL_SIZE = 5      # connection pool size
```

### Security Settings

```python
MAX_QUERY_LENGTH = 5000       # maximum query length
ENABLE_QUERY_VALIDATION = True
```

## Usage Examples

### Basic Query
```
Natural Language: "Show me all users who registered last week"
Generated SQL: SELECT * FROM users WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY);
```

### Aggregation
```
Natural Language: "What's the average order value by month?"
Generated SQL: SELECT DATE_FORMAT(order_date, '%Y-%m') as month,
               AVG(total_amount) as avg_order_value
               FROM orders GROUP BY month;
```

### Joins
```
Natural Language: "List customers with their order counts"
Generated SQL: SELECT c.name, COUNT(o.id) as order_count
               FROM customers c
               LEFT JOIN orders o ON c.id = o.customer_id
               GROUP BY c.id, c.name;
```

## Monitoring and Logging

Logs are written to:
- **Console**: Real-time output
- **app.log**: Persistent file logging

Log levels:
- INFO: Normal operations
- WARNING: Validation failures, blocked queries
- ERROR: Execution failures, connection issues

## Performance Optimization

### Threading
- Query execution uses thread pool for timeout management
- Schema extraction runs asynchronously
- Multiple agents can be run concurrently

### Connection Pooling
- Reuses database connections
- Configurable pool size
- Automatic connection recycling

### Caching
- Schema cached in session state
- Query results available for analysis
- Avoids redundant database calls

## Troubleshooting

### Connection Issues
```
Error: Connection failed
```
**Solution**: Check database credentials, firewall rules, and network connectivity

### Query Timeout
```
Error: Query execution timeout
```
**Solution**: Optimize query or increase `MAX_QUERY_TIMEOUT` in config

### Validation Errors
```
Error: Query contains disallowed operation
```
**Solution**: Ensure query is read-only (SELECT only)

### API Rate Limits
```
Error: Rate limit exceeded
```
**Solution**: Upgrade OpenAI plan or reduce query frequency

## Environment Variables

Required:
- `OPENAI_API_KEY`: Your OpenAI API key

Optional:
- `LOG_LEVEL`: Logging level (default: INFO)
- `SQL_AGENT_ENCRYPTION_KEY`: Custom encryption key

## Best Practices

1. **Always use environment variables** for sensitive data
2. **Monitor query performance** using built-in metrics
3. **Review generated SQL** before execution in production
4. **Set appropriate timeouts** for your use case
5. **Regular security audits** of query logs
6. **Database user permissions**: Use read-only database users
7. **Regular backups**: Always maintain database backups

## Support and Contributions

For issues, questions, or contributions, please contact the development team.

## License

This project is proprietary software. All rights reserved.

## Version

**v1.0.0** - Production Release
