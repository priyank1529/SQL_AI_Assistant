"""
SQL Agent Assistant - Production-Ready Application
A secure, modular SQL query assistant using CrewAI agents
"""
import streamlit as st
import pandas as pd
import logging
from datetime import datetime
from crewai import Crew, Process
from concurrent.futures import ThreadPoolExecutor, as_completed

# Import modules
from src.config import app_config, db_config
from src.database import DatabaseManager, DatabaseCredentialsManager
from src.agents import sql_agent_factory
from src.tasks import sql_task_factory
from src.utils import create_csv_download
from src.security import query_validator

# Configure logging
logger = logging.getLogger(__name__)


class SQLAgentApp:
    """Main application class"""

    def __init__(self):
        """Initialize application"""
        self.cred_manager = DatabaseCredentialsManager()
        self.initialize_session_state()

    def initialize_session_state(self):
        """Initialize Streamlit session state"""
        if 'db_manager' not in st.session_state:
            st.session_state.db_manager = None

        if 'db_schema' not in st.session_state:
            st.session_state.db_schema = None

        if 'query_history' not in st.session_state:
            st.session_state.query_history = []

    def render_sidebar(self):
        """Render sidebar with connection form"""
        with st.sidebar:
            st.header("🔗 Database Connection")

            with st.form("db_credentials_form"):
                col1, col2 = st.columns(2)

                with col1:
                    host = st.text_input("Host", value="localhost", placeholder="localhost")
                    port = st.number_input("Port", value=3306, min_value=1, max_value=65535)
                    database = st.text_input("Database Name", placeholder="your_database")

                with col2:
                    username = st.text_input("Username", placeholder="username")
                    password = st.text_input("Password", type="password", placeholder="password")
                    dialect = st.selectbox("Database Type", db_config.ALLOWED_DIALECTS, index=0)

                col1, col2, col3 = st.columns(3)

                with col1:
                    test_btn = st.form_submit_button("🔍 Test", use_container_width=True)
                with col2:
                    connect_btn = st.form_submit_button("✅ Connect", use_container_width=True)
                with col3:
                    clear_btn = st.form_submit_button("🗑️ Clear", use_container_width=True)

                if test_btn:
                    self.test_connection(host, port, database, username, password, dialect)

                if connect_btn:
                    self.connect_database(host, port, database, username, password, dialect)

                if clear_btn:
                    self.clear_session()

            # Display connection status
            if st.session_state.db_schema:
                st.success("✅ Connected")
                creds = self.cred_manager.get_credentials()
                if creds:
                    st.info(f"**Database:** {creds['database']}\n**Host:** {creds['host']}")

                    # Show schema summary
                    schema = st.session_state.db_schema
                    st.metric("Tables", len(schema['tables']))

    def test_connection(self, host, port, database, username, password, dialect):
        """Test database connection"""
        if not all([host, database, username, password]):
            st.error("Please fill in all required fields")
            return

        credentials = {
            'host': host,
            'port': port,
            'database': database,
            'username': username,
            'password': password,
            'dialect': dialect
        }

        db_manager = DatabaseManager()
        with st.spinner("Testing connection..."):
            success, message = db_manager.test_connection(credentials)

        if success:
            st.success(message)
        else:
            st.error(message)

    def connect_database(self, host, port, database, username, password, dialect):
        """Connect to database and extract schema"""
        if not all([host, database, username, password]):
            st.error("Please fill in all required fields")
            return

        credentials = {
            'host': host,
            'port': port,
            'database': database,
            'username': username,
            'password': password,
            'dialect': dialect
        }

        # Store credentials
        self.cred_manager.store_credentials(credentials)

        # Connect to database
        db_manager = DatabaseManager()

        with st.spinner("Connecting to database..."):
            if db_manager.connect(credentials):
                st.session_state.db_manager = db_manager

                # Extract schema
                try:
                    with st.spinner("Extracting database schema..."):
                        schema = db_manager.extract_schema()
                        st.session_state.db_schema = schema

                    st.success("✅ Connected successfully! Schema extracted.")
                    st.rerun()

                except Exception as e:
                    logger.error(f"Schema extraction failed: {e}")
                    st.error(f"Schema extraction failed: {str(e)}")
            else:
                st.error("Database connection failed")

    def clear_session(self):
        """Clear session state"""
        # Disconnect database
        if st.session_state.db_manager:
            st.session_state.db_manager.disconnect()

        # Clear session
        for key in list(st.session_state.keys()):
            del st.session_state[key]

        st.success("Session cleared!")
        st.rerun()

    def render_schema_info(self):
        """Render database schema information"""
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
            with st.expander("📋 View Tables", expanded=False):
                for table_name, table_info in schema['tables'].items():
                    st.write(f"**{table_name}**")
                    df = pd.DataFrame(table_info['columns'])
                    st.dataframe(df, use_container_width=True)

                    if table_info['primary_keys']:
                        st.caption(f"🔑 Primary Keys: {', '.join(table_info['primary_keys'])}")
                    st.divider()

    def execute_query_workflow(self, user_query: str):
        """Execute complete query workflow with agents"""
        try:
            # Create agents
            generator_agent = sql_agent_factory.create_query_generator_agent()
            executor_agent = sql_agent_factory.create_query_executor_agent()
            analyzer_agent = sql_agent_factory.create_result_analyzer_agent()

            # Create tasks
            gen_task = sql_task_factory.create_sql_generation_task(user_query, generator_agent)

            # Step 1: Generate SQL
            with st.spinner("🤖 Generating SQL query..."):
                gen_crew = Crew(
                    agents=[generator_agent],
                    tasks=[gen_task],
                    process=Process.sequential,
                    verbose=False
                )

                sql_result = gen_crew.kickoff()
                sql_query = query_validator.sanitize_query(str(sql_result))

            # Display generated SQL
            st.subheader("🔧 Generated SQL Query")
            st.code(sql_query, language="sql")

            # Validate query
            is_valid, error_msg = query_validator.validate_query(sql_query)
            if not is_valid:
                st.error(f"❌ Query validation failed: {error_msg}")
                return

            # Step 2: Execute query
            with st.spinner("⚡ Executing query..."):
                start_time = datetime.now()
                db_manager = st.session_state.db_manager
                df = db_manager.execute_query(sql_query, validate=True)
                execution_time = (datetime.now() - start_time).total_seconds()

            # Display results
            st.subheader("📊 Query Results")

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Rows", len(df))
            with col2:
                st.metric("Columns", len(df.columns))
            with col3:
                st.metric("Time", f"{execution_time:.2f}s")

            if df.empty:
                st.info("No results found")
                return

            # Display data
            if len(df) > 1000:
                st.warning(f"Large result set ({len(df)} rows). Showing first 1000 rows.")
                st.dataframe(df.head(1000), use_container_width=True)

                # Provide CSV download
                csv_link = create_csv_download(
                    df,
                    f"query_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                )
                st.markdown(csv_link, unsafe_allow_html=True)
            else:
                st.dataframe(df, use_container_width=True)

            # Step 3: Analyze results (async)
            with st.spinner("🔍 Analyzing results..."):
                analysis_task = sql_task_factory.create_result_analysis_task(
                    df.head(100).to_string(),
                    analyzer_agent,
                    user_query
                )

                analysis_crew = Crew(
                    agents=[analyzer_agent],
                    tasks=[analysis_task],
                    process=Process.sequential,
                    verbose=False
                )

                analysis_result = analysis_crew.kickoff()
                analysis = str(analysis_result)

            st.subheader("🔍 Analysis & Insights")
            st.write(analysis)

            # Save to history
            st.session_state.query_history.append({
                'timestamp': datetime.now(),
                'query': user_query,
                'sql': sql_query,
                'rows': len(df),
                'time': execution_time
            })

        except Exception as e:
            logger.error(f"Query workflow failed: {e}")
            st.error(f"❌ Error: {str(e)}")

    def generate_sql_only(self, user_query: str):
        """Generate SQL query without execution"""
        try:
            generator_agent = sql_agent_factory.create_query_generator_agent()
            gen_task = sql_task_factory.create_sql_generation_task(user_query, generator_agent)

            with st.spinner("🤖 Generating SQL query..."):
                crew = Crew(
                    agents=[generator_agent],
                    tasks=[gen_task],
                    process=Process.sequential,
                    verbose=False
                )

                sql_result = crew.kickoff()
                sql_query = query_validator.sanitize_query(str(sql_result))

            st.subheader("🔧 Generated SQL Query")
            st.code(sql_query, language="sql")

            # Validate
            is_valid, error_msg = query_validator.validate_query(sql_query)
            if is_valid:
                st.success("✅ Query validated successfully")
            else:
                st.warning(f"⚠️ Validation warning: {error_msg}")

        except Exception as e:
            logger.error(f"SQL generation failed: {e}")
            st.error(f"❌ Error: {str(e)}")

    def render_query_interface(self):
        """Render query interface"""
        st.subheader("💬 Natural Language Query")

        user_query = st.text_area(
            "Enter your query in natural language:",
            placeholder="e.g., Show me all customers from New York who made orders in the last month",
            height=100,
            key="user_query_input"
        )

        col1, col2 = st.columns(2)

        with col1:
            generate_only = st.button("🔧 Generate SQL Only", use_container_width=True)

        with col2:
            execute = st.button("🚀 Execute Query", use_container_width=True, type="primary")

        if generate_only and user_query:
            self.generate_sql_only(user_query)

        if execute and user_query:
            self.execute_query_workflow(user_query)

    def render_welcome_screen(self):
        """Render welcome screen when not connected"""
        st.info("👈 Please connect to a database using the sidebar to get started.")

        st.subheader("✨ Features")
        st.markdown("""
        - 🤖 **AI-Powered**: Natural language to SQL translation
        - 🔒 **Secure**: SQL injection prevention and query validation
        - ⚡ **Fast**: Optimized execution with connection pooling
        - 📊 **Insightful**: Automatic result analysis
        - 🎯 **Production-Ready**: Comprehensive error handling and logging
        """)

        st.subheader("📝 Example Queries")
        st.markdown("""
        - "Show me all customers from California"
        - "What are the top 10 products by sales?"
        - "Find orders placed in the last 30 days"
        - "Show monthly revenue trends"
        - "Which customers have never made a purchase?"
        """)

    def run(self):
        """Run the application"""
        # Page config
        st.set_page_config(
            page_title=app_config.APP_NAME,
            page_icon=app_config.APP_ICON,
            layout=app_config.PAGE_LAYOUT
        )

        # Title
        st.title(f"{app_config.APP_ICON} {app_config.APP_NAME}")
        st.markdown("*Intelligent database querying with natural language*")

        # Render sidebar
        self.render_sidebar()

        # Main content
        if st.session_state.db_schema:
            # Display schema info
            self.render_schema_info()

            # Query interface
            self.render_query_interface()
        else:
            # Welcome screen
            self.render_welcome_screen()


def main():
    """Main entry point"""
    try:
        app = SQLAgentApp()
        app.run()
    except Exception as e:
        logger.error(f"Application error: {e}")
        st.error(f"Application error: {str(e)}")


if __name__ == "__main__":
    main()
