"""
Utility helper functions
"""
import io
import base64
import pandas as pd
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def create_csv_download(df: pd.DataFrame, filename: Optional[str] = None) -> str:
    """
    Create CSV download link for DataFrame

    Args:
        df: DataFrame to convert
        filename: Download filename (default: query_results_<timestamp>.csv)

    Returns:
        HTML string with download link
    """
    if filename is None:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"query_results_{timestamp}.csv"

    try:
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False)
        csv_string = csv_buffer.getvalue()

        b64 = base64.b64encode(csv_string.encode()).decode()
        href = f'<a href="data:file/csv;base64,{b64}" download="{filename}">📥 Download CSV</a>'

        return href
    except Exception as e:
        logger.error(f"Failed to create CSV download: {e}")
        return ""


def format_bytes(bytes_value: int) -> str:
    """
    Format bytes to human-readable string

    Args:
        bytes_value: Number of bytes

    Returns:
        Formatted string (e.g., "1.5 MB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.2f} {unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.2f} PB"


def truncate_string(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate string to maximum length

    Args:
        text: String to truncate
        max_length: Maximum length
        suffix: Suffix to append (default: "...")

    Returns:
        Truncated string
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def safe_dict_get(d: dict, key: str, default=None):
    """
    Safely get value from dictionary

    Args:
        d: Dictionary
        key: Key to retrieve
        default: Default value if key not found

    Returns:
        Value or default
    """
    try:
        return d.get(key, default)
    except (AttributeError, KeyError):
        return default


def format_query_time(seconds: float) -> str:
    """
    Format query execution time

    Args:
        seconds: Execution time in seconds

    Returns:
        Formatted string (e.g., "1.23s" or "123ms")
    """
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    return f"{seconds:.2f}s"


def validate_table_name(table_name: str) -> bool:
    """
    Validate table name format

    Args:
        table_name: Name to validate

    Returns:
        True if valid, False otherwise
    """
    import re

    # Table names should be alphanumeric with underscores
    pattern = r'^[a-zA-Z_][a-zA-Z0-9_]*$'
    return bool(re.match(pattern, table_name))


def clean_query_output(text: str) -> str:
    """
    Clean query output from agent responses

    Args:
        text: Raw text from agent

    Returns:
        Cleaned text
    """
    import re

    # Remove markdown code blocks
    text = re.sub(r'```sql\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'```\s*', '', text)

    # Remove "sql" prefix
    text = re.sub(r'^\s*sql\s+', '', text, flags=re.IGNORECASE)

    # Remove extra whitespace
    text = ' '.join(text.split())

    return text.strip()
