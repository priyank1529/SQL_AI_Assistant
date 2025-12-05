# Quick Start Guide

## 🚀 Get Started in 3 Minutes

### Step 1: Setup Environment

```bash
# Clone or navigate to project directory
cd "SQL agent"

# Run the application (automatically sets up everything)
./run.sh
```

Or manually:

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Run application
streamlit run app.py
```

### Step 2: Connect to Database

1. Open the app in your browser (usually http://localhost:8501)
2. In the sidebar, enter your database credentials:
   - **Host**: localhost (or your database host)
   - **Port**: 3306 (MySQL) or 5432 (PostgreSQL)
   - **Database Name**: your_database
   - **Username**: your_username
   - **Password**: your_password
3. Click "Test" to verify connection
4. Click "Connect" to establish connection and extract schema

### Step 3: Start Querying

Enter natural language queries like:
- "Show me all users"
- "What are the top 5 products by sales?"
- "Find customers who registered last month"

Click "Execute Query" and get:
- ✅ Generated SQL
- 📊 Results in table format
- 🔍 AI-powered insights

## 📁 Project Structure

```
SQL agent/
├── app.py                  # Main Streamlit application
├── src/
│   ├── config/            # Configuration settings
│   ├── database/          # Database management
│   ├── agents/            # CrewAI agents
│   ├── tasks/             # CrewAI tasks
│   ├── tools/             # CrewAI tools
│   ├── security/          # Security & validation
│   └── utils/             # Helper functions
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (create this!)
└── README.md             # Full documentation
```

## 🔧 Configuration

### Environment Variables (.env)
```bash
OPENAI_API_KEY=sk-your-key-here
LOG_LEVEL=INFO
```

### Security Settings (src/config/settings.py)
```python
MAX_QUERY_TIMEOUT = 30        # Query timeout (seconds)
MAX_RESULT_ROWS = 10000       # Max rows returned
CONNECTION_POOL_SIZE = 5      # Database connections
```

## 🔒 Security Features

✅ **SQL Injection Prevention**
- Query validation before execution
- Only SELECT queries allowed
- Pattern detection for attacks

✅ **Encrypted Credentials**
- Passwords encrypted at rest
- Secure session management

✅ **Access Control**
- Read-only database operations
- Connection timeouts
- Result size limits

## 📊 Example Queries

### Basic Queries
```
"Show all customers"
→ SELECT * FROM customers;

"Count total orders"
→ SELECT COUNT(*) FROM orders;
```

### Aggregations
```
"Average order value by customer"
→ SELECT customer_id, AVG(total) as avg_value
  FROM orders GROUP BY customer_id;
```

### Joins
```
"List customers with their orders"
→ SELECT c.name, o.order_date, o.total
  FROM customers c
  JOIN orders o ON c.id = o.customer_id;
```

### Time-based
```
"Orders from last 7 days"
→ SELECT * FROM orders
  WHERE order_date >= DATE_SUB(NOW(), INTERVAL 7 DAY);
```

## 🚨 Troubleshooting

### Can't connect to database
- ✓ Check credentials are correct
- ✓ Verify database is running
- ✓ Check firewall/network settings
- ✓ Ensure user has SELECT permissions

### Query validation failed
- ✓ Only SELECT queries allowed
- ✓ Check for disallowed keywords (DROP, DELETE, etc.)
- ✓ Avoid SQL comments (-- or /*)

### OpenAI API errors
- ✓ Check OPENAI_API_KEY in .env
- ✓ Verify API key is valid
- ✓ Check API usage limits

## 📚 Documentation

- **README.md** - Full documentation
- **DEPLOYMENT.md** - Production deployment guide
- **SECURITY.md** - Security details and best practices

## 🎯 Key Features Explained

### 1. Natural Language Processing
The system uses CrewAI agents to understand your questions and generate appropriate SQL queries.

### 2. Query Validation
Every query is validated for security before execution:
- SQL injection prevention
- Read-only enforcement
- Pattern detection

### 3. Automatic Analysis
After query execution, AI analyzes the results to provide:
- Key insights
- Trends and patterns
- Statistical summaries

### 4. Connection Pooling
Efficient database connection management:
- Reuses connections
- Automatic timeouts
- Connection health checks

### 5. Threading Support
Fast execution with:
- Timeout management
- Concurrent operations
- Non-blocking UI

## 💡 Tips & Best Practices

1. **Start Simple**: Begin with basic queries before complex ones
2. **Review SQL**: Always check the generated SQL before executing
3. **Use Read-Only Users**: Configure database users with SELECT-only permissions
4. **Monitor Performance**: Check query execution times
5. **Regular Backups**: Always maintain database backups

## 🔄 Common Workflows

### Exploring a New Database
1. Connect to database
2. View schema in "Database Schema" section
3. Ask "List all tables"
4. Ask "Show sample data from [table_name]"
5. Start querying specific data

### Data Analysis
1. Execute query to get data
2. Review AI-generated insights
3. Download results as CSV for further analysis
4. Refine query based on findings

### Query Development
1. Use "Generate SQL Only" to see the query
2. Review and validate the SQL
3. Execute when satisfied
4. Save successful queries for reuse

## 🆘 Support

### Check Logs
```bash
tail -f app.log
```

### Test Connection
Use the "Test" button before connecting to verify credentials.

### Validate Queries
Use "Generate SQL Only" to preview queries without executing.

## 🎓 Learning Resources

### Understanding the Code
- `app.py` - Main application flow
- `src/agents/` - How AI agents work
- `src/security/` - Security implementation
- `src/database/` - Database operations

### Key Concepts
- **CrewAI**: Multi-agent AI framework
- **SQLAlchemy**: Database toolkit
- **Streamlit**: Web framework
- **Fernet Encryption**: Credential security

## 📈 Next Steps

1. ✅ Get the app running
2. ✅ Connect to your database
3. ✅ Try example queries
4. 📖 Read SECURITY.md for production use
5. 🚀 Deploy using DEPLOYMENT.md
6. 🔧 Customize configuration for your needs

## 🤝 Contributing

To improve the application:
1. Test new features thoroughly
2. Update documentation
3. Follow existing code patterns
4. Add comprehensive logging

## 📞 Getting Help

1. Check the logs: `app.log`
2. Review error messages carefully
3. Consult SECURITY.md for security issues
4. Check DEPLOYMENT.md for hosting questions

---

**Version**: 1.0.0
**Last Updated**: 2025-12-05

Ready to get started? Run `./run.sh` and start querying! 🚀
