"""
CrewAI tasks for SQL operations
"""
import logging
from crewai import Task, Agent
from typing import Optional

logger = logging.getLogger(__name__)


class SQLTaskFactory:
    """Factory for creating SQL-related CrewAI tasks"""

    def __init__(self):
        """Initialize task factory"""
        logger.info("SQL Task Factory initialized")

    def create_sql_generation_task(
        self,
        user_query: str,
        agent: Agent,
        context: Optional[str] = None
    ) -> Task:
        """
        Create task for SQL query generation

        Args:
            user_query: Natural language query from user
            agent: Agent to execute the task
            context: Additional context (optional)

        Returns:
            Configured Task instance
        """
        context_info = f"\nAdditional context: {context}" if context else ""

        return Task(
            description=f"""
            Generate a SQL query for the following request: {user_query}{context_info}

            Follow these guidelines:
            1. Use the database schema tools to understand table structures and relationships
            2. Ensure the query is syntactically correct and optimized for performance
            3. Use appropriate JOINs when multiple tables are needed
            4. Add proper WHERE clauses for filtering
            5. Use aggregation functions when asking for counts, sums, averages, etc.
            6. Order results appropriately when relevant

            CRITICAL: Return ONLY the raw SQL query without any formatting.
            - No markdown code blocks (no ```sql or ```)
            - No explanations or comments
            - No prefixes like "sql" or "Here is the query:"
            - Just the plain SQL statement

            Example of correct output:
            SELECT * FROM users WHERE age > 18 ORDER BY name;

            Example of INCORRECT output:
            ```sql
            SELECT * FROM users WHERE age > 18;
            ```
            """,
            agent=agent,
            expected_output="A valid, executable SQL query as plain text without any formatting"
        )

    def create_sql_execution_task(
        self,
        sql_query: str,
        agent: Agent
    ) -> Task:
        """
        Create task for SQL query execution

        Args:
            sql_query: SQL query to execute
            agent: Agent to execute the task

        Returns:
            Configured Task instance
        """
        return Task(
            description=f"""
            Execute the following SQL query safely: {sql_query}

            Steps:
            1. Validate the query syntax
            2. Execute the query using the execute_sql_query tool
            3. Handle any errors gracefully
            4. Return the results in a clear, formatted manner

            If the query fails, provide a clear error message explaining what went wrong.
            If the query succeeds, return the results in a tabular format.
            """,
            agent=agent,
            expected_output="Query execution results or detailed error message"
        )

    def create_result_analysis_task(
        self,
        query_results: str,
        agent: Agent,
        user_query: Optional[str] = None
    ) -> Task:
        """
        Create task for analyzing query results

        Args:
            query_results: Results from query execution
            agent: Agent to execute the task
            user_query: Original user query for context (optional)

        Returns:
            Configured Task instance
        """
        context = f"\nOriginal user question: {user_query}" if user_query else ""

        return Task(
            description=f"""
            Analyze the following query results:{context}

            Results:
            {query_results}

            Provide:
            1. Summary of key findings
            2. Notable patterns or trends
            3. Statistical insights (if applicable)
            4. Any anomalies or interesting observations
            5. Actionable recommendations based on the data

            If the dataset is large:
            - Focus on the most significant insights
            - Use aggregations and summaries
            - Highlight top/bottom performers

            Present your analysis in a clear, structured format that is easy to understand.
            """,
            agent=agent,
            expected_output="Comprehensive analysis with insights and recommendations"
        )

    def create_schema_explanation_task(
        self,
        table_name: Optional[str],
        agent: Agent
    ) -> Task:
        """
        Create task for explaining database schema

        Args:
            table_name: Specific table to explain (None for all tables)
            agent: Agent to execute the task

        Returns:
            Configured Task instance
        """
        if table_name:
            description = f"""
            Explain the structure and purpose of the '{table_name}' table.

            Include:
            1. All columns with their data types
            2. Primary and foreign key relationships
            3. Indexes
            4. Sample data (use get_table_sample tool)
            5. Common use cases for this table

            Present the information in a clear, organized manner.
            """
        else:
            description = """
            Provide an overview of the entire database schema.

            Include:
            1. List of all tables
            2. Main relationships between tables
            3. Key entities and their purposes
            4. Overall database structure

            Focus on helping users understand how to query this database effectively.
            """

        return Task(
            description=description,
            agent=agent,
            expected_output="Clear explanation of database schema with practical examples"
        )

    def create_query_optimization_task(
        self,
        sql_query: str,
        agent: Agent
    ) -> Task:
        """
        Create task for optimizing SQL queries

        Args:
            sql_query: SQL query to optimize
            agent: Agent to execute the task

        Returns:
            Configured Task instance
        """
        return Task(
            description=f"""
            Analyze and optimize the following SQL query:
            {sql_query}

            Consider:
            1. Index usage
            2. JOIN optimization
            3. WHERE clause efficiency
            4. Subquery alternatives
            5. Unnecessary columns in SELECT

            Provide:
            1. The optimized query
            2. Explanation of changes made
            3. Expected performance improvements

            Return ONLY the optimized SQL query as plain text, followed by
            a brief explanation of the optimizations.
            """,
            agent=agent,
            expected_output="Optimized SQL query with explanation"
        )


# Singleton instance
sql_task_factory = SQLTaskFactory()
