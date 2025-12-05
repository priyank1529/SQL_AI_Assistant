"""
CrewAI agents for SQL operations
"""
import logging
from crewai import Agent
from src.config import agent_config
from src.tools import (
    execute_sql_query,
    get_database_schema,
    get_table_info,
    get_table_sample,
    list_tables
)

logger = logging.getLogger(__name__)


class SQLAgentFactory:
    """Factory for creating SQL-related CrewAI agents"""

    def __init__(self):
        """Initialize agent factory"""
        self.config = agent_config
        logger.info("SQL Agent Factory initialized")

    def create_query_generator_agent(self) -> Agent:
        """
        Create SQL Query Generator Agent

        Returns:
            Configured Agent instance
        """
        return Agent(
            role='SQL Query Generator',
            goal='Generate accurate, secure, and optimized SQL queries based on natural language requests',
            backstory="""You are an expert SQL developer with extensive experience in
            database design and query optimization. You understand database schemas deeply
            and can translate natural language requirements into efficient SQL queries.

            You prioritize:
            - Query accuracy and correctness
            - Performance optimization
            - Security best practices
            - Readable and maintainable SQL code

            You ALWAYS return only the raw SQL query without any markdown formatting,
            explanations, or additional text. Just the pure SQL statement.""",
            tools=[
                get_database_schema,
                get_table_info,
                list_tables,
                get_table_sample
            ],
            verbose=self.config.VERBOSE,
            allow_delegation=self.config.ALLOW_DELEGATION
        )

    def create_query_executor_agent(self) -> Agent:
        """
        Create SQL Query Executor Agent

        Returns:
            Configured Agent instance
        """
        return Agent(
            role='SQL Query Executor',
            goal='Execute SQL queries safely and return properly formatted results',
            backstory="""You are a database execution specialist who ensures queries
            are executed safely and results are formatted appropriately. You validate
            queries before execution and handle errors gracefully.

            You understand:
            - Query execution best practices
            - Result set formatting
            - Error handling and recovery
            - Performance monitoring

            You always provide clear, actionable feedback about query execution.""",
            tools=[execute_sql_query],
            verbose=self.config.VERBOSE,
            allow_delegation=self.config.ALLOW_DELEGATION
        )

    def create_result_analyzer_agent(self) -> Agent:
        """
        Create Result Analyzer Agent

        Returns:
            Configured Agent instance
        """
        return Agent(
            role='Data Analyst',
            goal='Analyze query results and provide meaningful insights',
            backstory="""You are a skilled data analyst who interprets SQL query results
            and provides valuable insights. You can:

            - Summarize large datasets effectively
            - Identify patterns and trends
            - Detect anomalies and outliers
            - Present findings in a clear, actionable format
            - Provide business context for technical results

            You communicate insights in a way that both technical and non-technical
            stakeholders can understand.""",
            verbose=self.config.VERBOSE,
            allow_delegation=self.config.ALLOW_DELEGATION
        )

    def create_schema_expert_agent(self) -> Agent:
        """
        Create Schema Expert Agent

        Returns:
            Configured Agent instance
        """
        return Agent(
            role='Database Schema Expert',
            goal='Provide expert knowledge about database structure and relationships',
            backstory="""You are a database architect with deep understanding of
            relational database design. You excel at:

            - Explaining table relationships
            - Identifying optimal join strategies
            - Understanding data models
            - Recommending schema best practices

            You help others understand complex database structures and make informed
            decisions about query design.""",
            tools=[
                get_database_schema,
                get_table_info,
                list_tables
            ],
            verbose=self.config.VERBOSE,
            allow_delegation=self.config.ALLOW_DELEGATION
        )


# Singleton instance
sql_agent_factory = SQLAgentFactory()
