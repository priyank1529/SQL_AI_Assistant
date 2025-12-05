"""
Database credentials management
"""
import logging
from typing import Dict, Optional
import streamlit as st
from src.security import EncryptionManager

logger = logging.getLogger(__name__)


class DatabaseCredentialsManager:
    """Manages database credentials with encryption"""

    def __init__(self):
        """Initialize credentials manager with encryption"""
        if 'encryption_key' not in st.session_state:
            st.session_state.encryption_key = EncryptionManager.generate_key()

        self.encryption_manager = EncryptionManager(st.session_state.encryption_key)

    def store_credentials(self, credentials: Dict[str, str]) -> None:
        """
        Store credentials in session state with encrypted password

        Args:
            credentials: Dictionary containing database credentials
        """
        try:
            encrypted_creds = credentials.copy()
            encrypted_creds['password'] = self.encryption_manager.encrypt(
                credentials['password']
            )
            st.session_state.db_credentials = encrypted_creds
            logger.info("Credentials stored successfully")
        except Exception as e:
            logger.error(f"Failed to store credentials: {e}")
            raise

    def get_credentials(self) -> Optional[Dict[str, str]]:
        """
        Get credentials with decrypted password

        Returns:
            Dictionary with decrypted credentials or None if not found
        """
        if 'db_credentials' not in st.session_state:
            return None

        try:
            creds = st.session_state.db_credentials.copy()
            creds['password'] = self.encryption_manager.decrypt(creds['password'])
            return creds
        except Exception as e:
            logger.error(f"Failed to retrieve credentials: {e}")
            return None

    def clear_credentials(self) -> None:
        """Clear stored credentials from session state"""
        if 'db_credentials' in st.session_state:
            del st.session_state.db_credentials
        logger.info("Credentials cleared")
