"""
SQL Query validation and security checks
"""
import re
import logging
from typing import Tuple, List
from src.config import security_config

logger = logging.getLogger(__name__)


class QueryValidator:
    """Validates SQL queries for security threats"""

    def __init__(self):
        self.config = security_config
        self.dangerous_patterns = self._compile_patterns()

    def _compile_patterns(self) -> List[re.Pattern]:
        """Compile regex patterns for dangerous SQL"""
        patterns = []

        # Pattern for detecting SQL injection attempts
        injection_patterns = [
            r"(\bunion\b.*\bselect\b)",  # UNION-based injection
            r"(\bor\b\s+['\"]?\d+['\"]?\s*=\s*['\"]?\d+)",  # OR 1=1
            r"(\band\b\s+['\"]?\d+['\"]?\s*=\s*['\"]?\d+)",  # AND 1=1
            r"(;\s*drop\b)",  # Stacked queries with DROP
            r"(;\s*delete\b)",  # Stacked queries with DELETE
            r"(;\s*update\b)",  # Stacked queries with UPDATE
            r"(;\s*insert\b)",  # Stacked queries with INSERT
            r"(exec\s*\()",  # Dynamic SQL execution
            r"(execute\s*\()",  # Dynamic SQL execution
            r"(0x[0-9a-f]+)",  # Hexadecimal encoding
            r"(char\s*\(\s*\d+\s*\))",  # CHAR-based obfuscation
        ]

        for pattern in injection_patterns:
            try:
                patterns.append(re.compile(pattern, re.IGNORECASE))
            except re.error as e:
                logger.error(f"Failed to compile pattern {pattern}: {e}")

        return patterns

    def validate_query(self, query: str) -> Tuple[bool, str]:
        """
        Validate SQL query for security issues

        Args:
            query: SQL query string to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not query or not isinstance(query, str):
            return False, "Query must be a non-empty string"

        # Strip whitespace
        query = query.strip()

        # Check query length
        if len(query) > self.config.MAX_QUERY_LENGTH:
            return False, f"Query exceeds maximum length of {self.config.MAX_QUERY_LENGTH} characters"

        # Check for disallowed keywords
        query_upper = query.upper()
        for keyword in self.config.DISALLOWED_KEYWORDS:
            if keyword.upper() in query_upper:
                logger.warning(f"Blocked query containing disallowed keyword: {keyword}")
                return False, f"Query contains disallowed operation: {keyword}"

        # Check for SQL injection patterns
        for pattern in self.dangerous_patterns:
            if pattern.search(query):
                logger.warning(f"Potential SQL injection detected: {pattern.pattern}")
                return False, "Query contains potentially dangerous patterns"

        # Ensure query is SELECT only (read-only)
        if not self._is_read_only_query(query):
            return False, "Only SELECT queries are allowed"

        return True, ""

    def _is_read_only_query(self, query: str) -> bool:
        """Check if query is a read-only SELECT statement"""
        query_upper = query.upper().strip()

        # Allow SELECT, WITH (for CTEs), and EXPLAIN
        allowed_starts = ['SELECT', 'WITH', 'EXPLAIN', 'DESCRIBE', 'SHOW']

        return any(query_upper.startswith(start) for start in allowed_starts)

    def sanitize_query(self, query: str) -> str:
        """
        Clean and sanitize SQL query

        Args:
            query: Raw SQL query

        Returns:
            Sanitized query string
        """
        if not query:
            return ""

        # Remove leading/trailing whitespace
        query = query.strip()

        # Remove markdown code blocks
        query = re.sub(r'```sql\s*', '', query, flags=re.IGNORECASE)
        query = re.sub(r'```\s*', '', query)

        # Remove "sql" prefix if present
        query = re.sub(r'^\s*sql\s+', '', query, flags=re.IGNORECASE)

        # Remove excessive whitespace
        query = re.sub(r'\s+', ' ', query)

        # Ensure proper semicolon at end
        if not query.endswith(';'):
            query += ';'

        return query.strip()


# Singleton instance
query_validator = QueryValidator()
