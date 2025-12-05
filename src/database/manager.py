"""
Database connection and query management
"""
import logging
from typing import Dict, Any, Tuple, Optional
import pandas as pd
from sqlalchemy import create_engine, text, inspect, pool
from sqlalchemy.exc import SQLAlchemyError
from contextlib import contextmanager
import concurrent.futures
from src.config import db_config
from src.security import query_validator

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages database connections and operations with thread safety"""

    def __init__(self):
        """Initialize database manager"""
        self.engine = None
        self._credentials = None

    def create_connection_string(self, credentials: Dict[str, str]) -> str:
        """
        Create SQLAlchemy connection string

        Args:
            credentials: Database credentials dictionary

        Returns:
            Connection string for SQLAlchemy

        Raises:
            ValueError: If dialect is not supported
        """
        dialect = credentials.get('dialect', 'mysql').lower()

        if dialect not in db_config.ALLOWED_DIALECTS:
            raise ValueError(
                f"Unsupported dialect: {dialect}. "
                f"Allowed: {', '.join(db_config.ALLOWED_DIALECTS)}"
            )

        host = credentials['host']
        port = credentials.get('port', 3306)
        database = credentials['database']
        username = credentials['username']
        password = credentials['password']

        if dialect == 'mysql':
            return (
                f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}"
                f"?charset=utf8mb4"
            )
        elif dialect == 'postgresql':
            return f"postgresql://{username}:{password}@{host}:{port}/{database}"

        raise ValueError(f"Unsupported dialect: {dialect}")

    def test_connection(self, credentials: Dict[str, str]) -> Tuple[bool, str]:
        """
        Test database connection

        Args:
            credentials: Database credentials

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            connection_string = self.create_connection_string(credentials)
            test_engine = create_engine(
                connection_string,
                pool_pre_ping=True,
                connect_args={'connect_timeout': 10}
            )

            with test_engine.connect() as conn:
                conn.execute(text("SELECT 1"))

            test_engine.dispose()
            logger.info("Database connection test successful")
            return True, "Connection successful!"

        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False, f"Connection failed: {str(e)}"

    def connect(self, credentials: Dict[str, str]) -> bool:
        """
        Establish database connection with connection pooling

        Args:
            credentials: Database credentials

        Returns:
            True if connection successful, False otherwise
        """
        try:
            connection_string = self.create_connection_string(credentials)

            # Create engine with connection pooling
            self.engine = create_engine(
                connection_string,
                poolclass=pool.QueuePool,
                pool_size=db_config.CONNECTION_POOL_SIZE,
                pool_recycle=db_config.CONNECTION_POOL_RECYCLE,
                pool_pre_ping=True,
                echo=False
            )

            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))

            self._credentials = credentials
            logger.info("Database connected successfully")
            return True

        except Exception as e:
            logger.error(f"Connection error: {e}")
            if self.engine:
                self.engine.dispose()
                self.engine = None
            return False

    def disconnect(self) -> None:
        """Disconnect from database and cleanup resources"""
        if self.engine:
            self.engine.dispose()
            self.engine = None
            self._credentials = None
            logger.info("Database disconnected")

    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections

        Yields:
            Database connection
        """
        if not self.engine:
            raise ValueError("No database connection established")

        connection = self.engine.connect()
        try:
            yield connection
        finally:
            connection.close()

    def extract_schema(self) -> Dict[str, Any]:
        """
        Extract database schema using SQLAlchemy Inspector

        Returns:
            Dictionary containing schema information

        Raises:
            ValueError: If no connection established
        """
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
            logger.info(f"Extracting schema for {len(table_names)} tables")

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
                schema['tables'][table_name]['primary_keys'] = pk_constraint.get(
                    'constrained_columns', []
                )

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

            logger.info("Schema extraction completed successfully")
            return schema

        except Exception as e:
            logger.error(f"Schema extraction error: {e}")
            raise

    def execute_query(
        self,
        query: str,
        validate: bool = True,
        timeout: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Execute SQL query with validation and return results as DataFrame

        Args:
            query: SQL query string
            validate: Whether to validate query for security (default: True)
            timeout: Query timeout in seconds (default: from config)

        Returns:
            DataFrame with query results

        Raises:
            ValueError: If validation fails or no connection
            SQLAlchemyError: If query execution fails
        """
        if not self.engine:
            raise ValueError("No database connection established")

        # Sanitize query
        query = query_validator.sanitize_query(query)

        # Validate query if enabled
        if validate:
            is_valid, error_msg = query_validator.validate_query(query)
            if not is_valid:
                logger.warning(f"Query validation failed: {error_msg}")
                raise ValueError(f"Query validation failed: {error_msg}")

        # Set timeout
        if timeout is None:
            timeout = db_config.MAX_QUERY_TIMEOUT

        try:
            # Execute with timeout
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(self._execute_query_internal, query)
                df = future.result(timeout=timeout)

            # Check result size
            if len(df) > db_config.MAX_RESULT_ROWS:
                logger.warning(
                    f"Query returned {len(df)} rows, "
                    f"exceeding limit of {db_config.MAX_RESULT_ROWS}"
                )

            logger.info(f"Query executed successfully, returned {len(df)} rows")
            return df

        except concurrent.futures.TimeoutError:
            logger.error(f"Query execution timeout after {timeout} seconds")
            raise TimeoutError(f"Query execution timeout after {timeout} seconds")
        except Exception as e:
            logger.error(f"Query execution error: {e}")
            raise

    def _execute_query_internal(self, query: str) -> pd.DataFrame:
        """
        Internal method to execute query

        Args:
            query: SQL query string

        Returns:
            DataFrame with results
        """
        with self.get_connection() as conn:
            result = conn.execute(text(query))
            df = pd.DataFrame(result.fetchall(), columns=result.keys())
            return df

    def get_table_sample(
        self,
        table_name: str,
        limit: int = 5
    ) -> pd.DataFrame:
        """
        Get sample rows from a table

        Args:
            table_name: Name of the table
            limit: Number of rows to fetch

        Returns:
            DataFrame with sample rows
        """
        query = f"SELECT * FROM {table_name} LIMIT {limit};"
        return self.execute_query(query, validate=True)
