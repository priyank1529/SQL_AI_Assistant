import streamlit as st
import pandas as pd
import json
import base64
from cryptography.fernet import Fernet
import sqlalchemy
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.exc import SQLAlchemyError
import mysql.connector
from mysql.connector import Error
import io
import csv
from datetime import datetime
import logging
from typing import Dict, Any, List, Optional
import os
from crewai import Agent, Task, Crew, Process
from crewai.tools import tool
import openai

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseCredentialsManager:
    """Manages database credentials with encryption"""
    
    def __init__(self):
        if 'encryption_key' not in st.session_state:
            st.session_state.encryption_key = Fernet.generate_key()
        self.fernet = Fernet(st.session_state.encryption_key)
    
    def encrypt_password(self, password: str) -> str:
        """Encrypt password for secure storage"""
        return self.fernet.encrypt(password.encode()).decode()
    
    def decrypt_password(self, encrypted_password: str) -> str:
        """Decrypt password for database connection"""
        return self.fernet.decrypt(encrypted_password.encode()).decode()
    
    def store_credentials(self, credentials: Dict[str, str]):
        """Store credentials in session state with encrypted password"""
        encrypted_creds = credentials.copy()
        encrypted_creds['password'] = self.encrypt_password(credentials['password'])
        st.session_state.db_credentials = encrypted_creds
    
    def get_credentials(self) -> Optional[Dict[str, str]]:
        """Get credentials with decrypted password"""
        if 'db_credentials' not in st.session_state:
            return None
        
        creds = st.session_state.db_credentials.copy()
        creds['password'] = self.decrypt_password(creds['password'])
        return creds

class DatabaseManager:
    """Manages database connections and schema extraction"""
    
    def __init__(self):
        self.engine = None
        self.connection = None
    
    def create_connection_string(self, credentials: Dict[str, str]) -> str:
        """Create SQLAlchemy connection string"""
        dialect = credentials.get('dialect', 'mysql')
        host = credentials['host']
        port = credentials.get('port', 3306)
        database = credentials['database']
        username = credentials['username']
        password = credentials['password']
        
        if dialect.lower() == 'mysql':
            return f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}"
        elif dialect.lower() == 'postgresql':
            return f"postgresql://{username}:{password}@{host}:{port}/{database}"
        else:
            raise ValueError(f"Unsupported dialect: {dialect}")
    
    def test_connection(self, credentials: Dict[str, str]) -> tuple[bool, str]:
        """Test database connection"""
        try:
            connection_string = self.create_connection_string(credentials)
            engine = create_engine(connection_string)
            
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            
            return True, "Connection successful!"
            
        except Exception as e:
            return False, f"Connection failed: {str(e)}"
    
    def connect(self, credentials: Dict[str, str]) -> bool:
        """Establish database connection"""
        try:
            connection_string = self.create_connection_string(credentials)
            self.engine = create_engine(connection_string)
            return True
        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False
    
    def extract_schema(self) -> Dict[str, Any]:
        """Extract database schema using SQLAlchemy Inspector"""
        if not self.engine:
            raise ValueError("No database connection established")
        
        try:
            inspector = inspect(self.engine)
            schema = {
                'tables': {},
                'views': {},
                'indexes': {},
                'foreign_keys': {}
            }
            
            # Get all table names
            table_names = inspector.get_table_names()
            
            for table_name in table_names:
                # Get columns
                columns = inspector.get_columns(table_name)
                schema['tables'][table_name] = {
                    'columns': [
                        {
                            'name': col['name'],
                            'type': str(col['type']),
                            'nullable': col['nullable'],
                            'default': col.get('default'),
                            'autoincrement': col.get('autoincrement', False)
                        }
                        for col in columns
                    ]
                }
                
                # Get primary keys
                pk_constraint = inspector.get_pk_constraint(table_name)
                schema['tables'][table_name]['primary_keys'] = pk_constraint.get('constrained_columns', [])
                
                # Get foreign keys
                foreign_keys = inspector.get_foreign_keys(table_name)
                schema['foreign_keys'][table_name] = foreign_keys
                
                # Get indexes
                indexes = inspector.get_indexes(table_name)
                schema['indexes'][table_name] = indexes
            
            # Get views
            try:
                view_names = inspector.get_view_names()
                for view_name in view_names:
                    columns = inspector.get_columns(view_name)
                    schema['views'][view_name] = {
                        'columns': [
                            {
                                'name': col['name'],
                                'type': str(col['type']),
                                'nullable': col['nullable']
                            }
                            for col in columns
                        ]
                    }
            except Exception as e:
                logger.warning(f"Could not extract views: {e}")
            
            return schema
            
        except Exception as e:
            logger.error(f"Schema extraction error: {e}")
            raise
    
    def execute_query(self, query: str) -> pd.DataFrame:
        """Execute SQL query and return results as DataFrame"""
        if not self.engine:
            raise ValueError("No database connection established")
        
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(query))
                df = pd.DataFrame(result.fetchall(), columns=result.keys())
                return df
        except Exception as e:
            logger.error(f"Query execution error: {e}")
            raise

# CrewAI Tools
@tool
def execute_sql_query(query: str) -> str:
    """Execute SQL query against the connected database"""
    if 'db_manager' not in st.session_state:
        return "Error: No database connection established"
    
    try:
        db_manager = st.session_state.db_manager
        df = db_manager.execute_query(query)
        return df.to_string()
    except Exception as e:
        return f"Error executing query: {str(e)}"

@tool
def get_database_schema() -> str:
    """Get the current database schema"""
    if 'db_schema' not in st.session_state:
        return "Error: No schema available"
    
    return json.dumps(st.session_state.db_schema, indent=2)

def clean_sql_query(query_text: str) -> str:
    """Clean SQL query from markdown code blocks and extra formatting"""
    import re

    # Convert to string if not already
    query_text = str(query_text)

    # Remove markdown code blocks (```sql ... ``` or ``` ... ```)
    query_text = re.sub(r'```sql\s*', '', query_text, flags=re.IGNORECASE)
    query_text = re.sub(r'```\s*', '', query_text)

    # Remove "sql" prefix if it appears at the beginning
    query_text = re.sub(r'^\s*sql\s+', '', query_text, flags=re.IGNORECASE)

    # Strip leading/trailing whitespace
    query_text = query_text.strip()

    # Remove any trailing semicolon followed by explanation text
    # Keep the query up to the first semicolon
    if ';' in query_text:
        parts = query_text.split(';')
        query_text = parts[0].strip() + ';'

    return query_text

class SQLAgentCreator:
    """Creates and manages CrewAI agents for SQL operations"""

    def __init__(self):
        self.agents = {}
        self.setup_agents()
    
    def setup_agents(self):
        """Setup CrewAI agents"""
        
        # SQL Query Generator Agent
        self.agents['sql_generator'] = Agent(
            role='SQL Query Generator',
            goal='Generate accurate SQL queries based on natural language requests',
            backstory="""You are an expert SQL developer with extensive experience in MySQL. 
            You understand database schemas deeply and can translate natural language 
            requirements into efficient SQL queries. You always consider performance, 
            accuracy, and best practices.""",
            tools=[get_database_schema],
            verbose=True,
            allow_delegation=False
        )
        
        # SQL Executor Agent
        self.agents['sql_executor'] = Agent(
            role='SQL Executor',
            goal='Execute SQL queries safely and return formatted results',
            backstory="""You are a database execution specialist who ensures queries 
            are safe to run and formats results appropriately. You validate queries 
            before execution and handle errors gracefully.""",
            tools=[execute_sql_query],
            verbose=True,
            allow_delegation=False
        )
        
        # Result Analyzer Agent
        self.agents['result_analyzer'] = Agent(
            role='Result Analyzer',
            goal='Analyze query results and provide insights',
            backstory="""You are a data analyst who interprets SQL query results 
            and provides meaningful insights. You can summarize large datasets 
            and identify patterns, trends, and anomalies.""",
            verbose=True,
            allow_delegation=False
        )
    
    def create_sql_generation_task(self, user_query: str) -> Task:
        """Create task for SQL generation"""
        return Task(
            description=f"""
            Generate a SQL query for the following request: {user_query}

            Use the database schema to understand table structures, relationships,
            and constraints. Ensure the query is syntactically correct and optimized.

            IMPORTANT: Return ONLY the raw SQL query without any markdown formatting,
            code blocks, or explanations. Do not include ```sql or ``` markers.
            Just return the plain SQL statement.
            """,
            agent=self.agents['sql_generator'],
            expected_output="A valid SQL query string without any formatting"
        )
    
    def create_sql_execution_task(self, sql_query: str) -> Task:
        """Create task for SQL execution"""
        return Task(
            description=f"""
            Execute the following SQL query safely: {sql_query}
            
            Validate the query before execution and handle any errors appropriately.
            Return the results in a readable format.
            """,
            agent=self.agents['sql_executor'],
            expected_output="Query execution results or error message"
        )
    
    def create_result_analysis_task(self, query_results: str) -> Task:
        """Create task for result analysis"""
        return Task(
            description=f"""
            Analyze the following query results: {query_results}
            
            Provide insights, summaries, and identify any notable patterns or findings.
            If the dataset is large, provide a concise summary highlighting key points.
            """,
            agent=self.agents['result_analyzer'],
            expected_output="Analysis and insights from the query results"
        )

def create_credentials_form():
    """Create database credentials form"""
    st.subheader("🔗 Database Connection")
    
    with st.form("db_credentials_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            host = st.text_input("Host", value="localhost", placeholder="localhost")
            port = st.number_input("Port", value=3306, min_value=1, max_value=65535)
            database = st.text_input("Database Name", placeholder="your_database")
        
        with col2:
            username = st.text_input("Username", placeholder="username")
            password = st.text_input("Password", type="password", placeholder="password")
            dialect = st.selectbox("Database Dialect", ["mysql", "postgresql"], index=0)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            test_connection = st.form_submit_button("🔍 Test Connection")
        with col2:
            connect_button = st.form_submit_button("✅ Connect & Extract Schema")
        with col3:
            clear_button = st.form_submit_button("🗑️ Clear Session")
        
        if test_connection:
            if all([host, database, username, password]):
                credentials = {
                    'host': host,
                    'port': port,
                    'database': database,
                    'username': username,
                    'password': password,
                    'dialect': dialect
                }
                
                db_manager = DatabaseManager()
                success, message = db_manager.test_connection(credentials)
                
                if success:
                    st.success(message)
                else:
                    st.error(message)
            else:
                st.error("Please fill in all required fields")
        
        if connect_button:
            if all([host, database, username, password]):
                credentials = {
                    'host': host,
                    'port': port,
                    'database': database,
                    'username': username,
                    'password': password,
                    'dialect': dialect
                }
                
                # Store encrypted credentials
                cred_manager = DatabaseCredentialsManager()
                cred_manager.store_credentials(credentials)
                
                # Connect to database
                db_manager = DatabaseManager()
                if db_manager.connect(credentials):
                    st.session_state.db_manager = db_manager
                    
                    # Extract schema
                    with st.spinner("Extracting database schema..."):
                        try:
                            schema = db_manager.extract_schema()
                            st.session_state.db_schema = schema
                            st.success("✅ Connected successfully! Schema extracted.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Schema extraction failed: {str(e)}")
                else:
                    st.error("Database connection failed")
            else:
                st.error("Please fill in all required fields")
        
        if clear_button:
            # Clear session state
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.success("Session cleared!")
            st.rerun()

def display_schema_info():
    """Display database schema information"""
    if 'db_schema' not in st.session_state:
        return
    
    schema = st.session_state.db_schema
    
    st.subheader("📊 Database Schema")
    
    # Schema summary
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Tables", len(schema['tables']))
    with col2:
        st.metric("Views", len(schema['views']))
    with col3:
        total_columns = sum(len(table['columns']) for table in schema['tables'].values())
        st.metric("Total Columns", total_columns)
    
    # Tables details
    if schema['tables']:
        st.write("### Tables")
        for table_name, table_info in schema['tables'].items():
            with st.expander(f"📋 {table_name}"):
                df = pd.DataFrame(table_info['columns'])
                st.dataframe(df, use_container_width=True)
                
                if table_info['primary_keys']:
                    st.write(f"**Primary Keys:** {', '.join(table_info['primary_keys'])}")

def create_csv_download(df: pd.DataFrame, filename: str = "query_results.csv"):
    """Create CSV download link"""
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_string = csv_buffer.getvalue()
    
    b64 = base64.b64encode(csv_string.encode()).decode()
    href = f'<a href="data:file/csv;base64,{b64}" download="{filename}">📥 Download CSV</a>'
    return href

def main():
    st.set_page_config(
        page_title="SQL Agent Assistant",
        page_icon="🤖",
        layout="wide"
    )
    
    st.title("🤖 SQL Agent Assistant")
    st.markdown("*Intelligent database querying with natural language*")
    
    # Initialize session state
    if 'db_manager' not in st.session_state:
        st.session_state.db_manager = None
    if 'db_schema' not in st.session_state:
        st.session_state.db_schema = None
    if 'sql_agents' not in st.session_state:
        st.session_state.sql_agents = SQLAgentCreator()
    
    # Sidebar for database connection
    with st.sidebar:
        create_credentials_form()
        
        if st.session_state.db_schema:
            st.success("✅ Database Connected")
            cred_manager = DatabaseCredentialsManager()
            creds = cred_manager.get_credentials()
            if creds:
                st.write(f"**Database:** {creds['database']}")
                st.write(f"**Host:** {creds['host']}")
    
    # Main content area
    if st.session_state.db_schema:
        # Display schema information
        display_schema_info()
        
        # Query interface
        st.subheader("💬 Natural Language Query")
        
        # Query input
        user_query = st.text_area(
            "Enter your query in natural language:",
            placeholder="e.g., Show me all customers from New York who made orders in the last month",
            height=100
        )
        
        col1, col2 = st.columns(2)
        with col1:
            generate_sql_only = st.button("🔧 Generate SQL Only")
        with col2:
            execute_query = st.button("🚀 Execute Query")
        
        if generate_sql_only and user_query:
            with st.spinner("Generating SQL query..."):
                try:
                    # Create SQL generation task
                    sql_task = st.session_state.sql_agents.create_sql_generation_task(user_query)
                    
                    # Create crew and execute
                    crew = Crew(
                        agents=[st.session_state.sql_agents.agents['sql_generator']],
                        tasks=[sql_task],
                        process=Process.sequential,
                        verbose=True
                    )

                    result = crew.kickoff()

                    # Convert CrewOutput to string and clean it
                    sql_query = clean_sql_query(str(result))

                    st.subheader("🔧 Generated SQL Query")
                    st.code(sql_query, language="sql")
                    
                except Exception as e:
                    st.error(f"Error generating SQL: {str(e)}")
        
        if execute_query and user_query:
            with st.spinner("Processing query..."):
                try:
                    # Create tasks
                    sql_task = st.session_state.sql_agents.create_sql_generation_task(user_query)
                    
                    # Create crew for SQL generation
                    sql_crew = Crew(
                        agents=[st.session_state.sql_agents.agents['sql_generator']],
                        tasks=[sql_task],
                        process=Process.sequential,
                        verbose=True
                    )
                    
                    # Generate SQL
                    sql_query_result = sql_crew.kickoff()

                    # Convert CrewOutput to string and clean it
                    sql_query = clean_sql_query(str(sql_query_result))

                    st.subheader("🔧 Generated SQL Query")
                    st.code(sql_query, language="sql")

                    # Execute query
                    db_manager = st.session_state.db_manager
                    df = db_manager.execute_query(sql_query)
                    
                    st.subheader("📊 Query Results")
                    
                    if len(df) > 1000:
                        st.warning(f"Large result set ({len(df)} rows). Showing first 1000 rows.")
                        st.dataframe(df.head(1000), use_container_width=True)
                        
                        # Provide CSV download for large datasets
                        csv_download = create_csv_download(df, f"query_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
                        st.markdown(csv_download, unsafe_allow_html=True)
                    else:
                        st.dataframe(df, use_container_width=True)
                    
                    # Create analysis task
                    analysis_task = st.session_state.sql_agents.create_result_analysis_task(df.to_string())
                    
                    # Create crew for analysis
                    analysis_crew = Crew(
                        agents=[st.session_state.sql_agents.agents['result_analyzer']],
                        tasks=[analysis_task],
                        process=Process.sequential,
                        verbose=True
                    )
                    
                    # Analyze results
                    analysis_result = analysis_crew.kickoff()

                    # Convert CrewOutput to string
                    analysis = str(analysis_result)

                    st.subheader("🔍 Analysis & Insights")
                    st.write(analysis)
                    
                except Exception as e:
                    st.error(f"Error executing query: {str(e)}")
    
    else:
        st.info("👈 Please connect to a database using the sidebar to get started.")
        
        # Show sample queries
        st.subheader("📝 Sample Queries")
        st.markdown("""
        Once connected, you can ask questions like:
        - "Show me all customers from California"
        - "What are the top 10 products by sales?"
        - "Find orders placed in the last 30 days"
        - "Show monthly revenue trends"
        - "Which customers have never made a purchase?"
        """)

if __name__ == "__main__":
    main()
