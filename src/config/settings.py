"""
Application configuration settings
"""
import os
from typing import Optional
from dataclasses import dataclass
import logging


@dataclass
class DatabaseConfig:
    """Database configuration"""
    MAX_QUERY_TIMEOUT: int = 30  # seconds
    MAX_RESULT_ROWS: int = 10000
    CONNECTION_POOL_SIZE: int = 5
    CONNECTION_POOL_RECYCLE: int = 3600
    ALLOWED_DIALECTS: list = None

    def __post_init__(self):
        if self.ALLOWED_DIALECTS is None:
            self.ALLOWED_DIALECTS = ['mysql', 'postgresql']


@dataclass
class SecurityConfig:
    """Security configuration"""
    MAX_QUERY_LENGTH: int = 5000
    DISALLOWED_KEYWORDS: list = None
    ENABLE_QUERY_VALIDATION: bool = True
    ENCRYPTION_KEY_ENV: str = "SQL_AGENT_ENCRYPTION_KEY"

    def __post_init__(self):
        if self.DISALLOWED_KEYWORDS is None:
            # Disallow dangerous SQL operations
            self.DISALLOWED_KEYWORDS = [
                'DROP DATABASE',
                'DROP SCHEMA',
                'TRUNCATE DATABASE',
                'DELETE FROM mysql',
                'DROP USER',
                'CREATE USER',
                'GRANT ALL',
                'REVOKE ALL',
                '--',  # SQL comments
                '/*',  # Multi-line comments
                'xp_',  # Extended stored procedures
                'sp_',  # System stored procedures
            ]


@dataclass
class AgentConfig:
    """CrewAI agent configuration"""
    VERBOSE: bool = False
    ALLOW_DELEGATION: bool = False
    MODEL_NAME: str = "gpt-4"
    TEMPERATURE: float = 0.1
    MAX_ITERATIONS: int = 3


@dataclass
class AppConfig:
    """Main application configuration"""
    APP_NAME: str = "SQL Agent Assistant"
    APP_ICON: str = "🤖"
    PAGE_LAYOUT: str = "wide"
    LOG_LEVEL: str = "INFO"
    OPENAI_API_KEY: Optional[str] = None

    def __post_init__(self):
        self.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

        # Setup logging
        logging.basicConfig(
            level=getattr(logging, self.LOG_LEVEL),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler('app.log')
            ]
        )


# Create singleton instances
db_config = DatabaseConfig()
security_config = SecurityConfig()
agent_config = AgentConfig()
app_config = AppConfig()
