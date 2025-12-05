"""
CrewAI tools for SQL operations
"""
import json
import logging
from crewai.tools import tool
import streamlit as st
from typing import Optional

logger = logging.getLogger(__name__)


@tool
def execute_sql_query(query: str) -> str:
    """
    Execute SQL query against the connected database.

    Args:
        query: SQL query string to execute

    Returns:
        Query results as formatted string or error message
    """
    try:
        if 'db_manager' not in st.session_state:
            logger.error("No database connection in session state")
            return "Error: No database connection established"

        if not query or not isinstance(query, str):
            return "Error: Invalid query provided"

        db_manager = st.session_state.db_manager

        # Execute query with validation
        df = db_manager.execute_query(query, validate=True)

        # Return formatted results
        if df.empty:
            return "Query executed successfully. No results returned."

        # Limit output size for large results
        max_rows = 100
        if len(df) > max_rows:
            result_str = df.head(max_rows).to_string()
            result_str += f"\n\n... ({len(df) - max_rows} more rows)"
        else:
            result_str = df.to_string()

        logger.info(f"Query executed successfully: {len(df)} rows returned")
        return result_str

    except ValueError as e:
        # Validation errors
        logger.warning(f"Query validation failed: {e}")
        return f"Error: {str(e)}"
    except TimeoutError as e:
        logger.error(f"Query timeout: {e}")
        return f"Error: Query execution timeout - {str(e)}"
    except Exception as e:
        logger.error(f"Query execution failed: {e}")
        return f"Error executing query: {str(e)}"


@tool
def get_database_schema() -> str:
    """
    Get the current database schema information.

    Returns:
        JSON string containing database schema or error message
    """
    try:
        if 'db_schema' not in st.session_state:
            logger.error("No schema in session state")
            return "Error: No schema available"

        schema = st.session_state.db_schema
        schema_json = json.dumps(schema, indent=2)

        logger.info("Schema retrieved successfully")
        return schema_json

    except Exception as e:
        logger.error(f"Failed to get schema: {e}")
        return f"Error: {str(e)}"


@tool
def get_table_info(table_name: str) -> str:
    """
    Get detailed information about a specific table.

    Args:
        table_name: Name of the table to get information about

    Returns:
        Table information as formatted string
    """
    try:
        if 'db_schema' not in st.session_state:
            return "Error: No schema available"

        schema = st.session_state.db_schema

        if table_name not in schema['tables']:
            available_tables = ', '.join(schema['tables'].keys())
            return f"Error: Table '{table_name}' not found. Available tables: {available_tables}"

        table_info = schema['tables'][table_name]

        # Format table information
        result = f"Table: {table_name}\n\n"
        result += "Columns:\n"

        for col in table_info['columns']:
            result += f"  - {col['name']} ({col['type']})"
            if not col['nullable']:
                result += " NOT NULL"
            if col.get('autoincrement'):
                result += " AUTO_INCREMENT"
            result += "\n"

        if table_info['primary_keys']:
            result += f"\nPrimary Keys: {', '.join(table_info['primary_keys'])}"

        # Add foreign key info if available
        if table_name in schema['foreign_keys'] and schema['foreign_keys'][table_name]:
            result += "\n\nForeign Keys:\n"
            for fk in schema['foreign_keys'][table_name]:
                result += f"  - {', '.join(fk['constrained_columns'])} -> "
                result += f"{fk['referred_table']}.{', '.join(fk['referred_columns'])}\n"

        logger.info(f"Table info retrieved for {table_name}")
        return result

    except Exception as e:
        logger.error(f"Failed to get table info: {e}")
        return f"Error: {str(e)}"


@tool
def get_table_sample(table_name: str, limit: int = 5) -> str:
    """
    Get sample rows from a specific table.

    Args:
        table_name: Name of the table
        limit: Number of sample rows to retrieve (default: 5)

    Returns:
        Sample rows as formatted string
    """
    try:
        if 'db_manager' not in st.session_state:
            return "Error: No database connection established"

        db_manager = st.session_state.db_manager

        # Validate limit
        if limit < 1 or limit > 100:
            return "Error: Limit must be between 1 and 100"

        # Get sample
        df = db_manager.get_table_sample(table_name, limit)

        if df.empty:
            return f"Table '{table_name}' is empty"

        logger.info(f"Sample retrieved from {table_name}: {len(df)} rows")
        return f"Sample from {table_name}:\n\n{df.to_string()}"

    except Exception as e:
        logger.error(f"Failed to get table sample: {e}")
        return f"Error: {str(e)}"


@tool
def list_tables() -> str:
    """
    List all available tables in the database.

    Returns:
        Comma-separated list of table names
    """
    try:
        if 'db_schema' not in st.session_state:
            return "Error: No schema available"

        schema = st.session_state.db_schema
        tables = list(schema['tables'].keys())

        if not tables:
            return "No tables found in database"

        logger.info(f"Listed {len(tables)} tables")
        return f"Available tables ({len(tables)}): {', '.join(sorted(tables))}"

    except Exception as e:
        logger.error(f"Failed to list tables: {e}")
        return f"Error: {str(e)}"
