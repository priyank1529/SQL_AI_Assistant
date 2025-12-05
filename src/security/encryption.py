"""
Encryption utilities for sensitive data
"""
import os
import logging
from cryptography.fernet import Fernet
from typing import Optional

logger = logging.getLogger(__name__)


class EncryptionManager:
    """Manages encryption and decryption of sensitive data"""

    def __init__(self, key: Optional[bytes] = None):
        """
        Initialize encryption manager

        Args:
            key: Encryption key (bytes). If None, generates a new key.
        """
        if key is None:
            key = Fernet.generate_key()

        self.fernet = Fernet(key)
        self.key = key

    def encrypt(self, data: str) -> str:
        """
        Encrypt string data

        Args:
            data: Plain text string to encrypt

        Returns:
            Encrypted string (base64 encoded)
        """
        try:
            encrypted_bytes = self.fernet.encrypt(data.encode())
            return encrypted_bytes.decode()
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise

    def decrypt(self, encrypted_data: str) -> str:
        """
        Decrypt encrypted string

        Args:
            encrypted_data: Encrypted string (base64 encoded)

        Returns:
            Decrypted plain text string
        """
        try:
            decrypted_bytes = self.fernet.decrypt(encrypted_data.encode())
            return decrypted_bytes.decode()
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            raise

    @staticmethod
    def generate_key() -> bytes:
        """Generate a new encryption key"""
        return Fernet.generate_key()

    def get_key(self) -> bytes:
        """Get the current encryption key"""
        return self.key
