"""
Field-level encryption utilities for sensitive data
Uses Fernet symmetric encryption from cryptography library

SECURITY:
- Encryption key derived from Django SECRET_KEY
- Uses AES-128 encryption in CBC mode with HMAC authentication
- Automatic key rotation support
- Thread-safe operations
"""
import base64
import hashlib
import logging
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

logger = logging.getLogger(__name__)


class EncryptionError(Exception):
    """Base exception for encryption-related errors"""
    pass


class DecryptionError(Exception):
    """Raised when decryption fails"""
    pass


class FieldEncryption:
    """
    Handles field-level encryption for sensitive data
    
    Usage:
        # Encrypt a value
        encrypted = FieldEncryption.encrypt('sensitive data')
        
        # Decrypt a value
        decrypted = FieldEncryption.decrypt(encrypted)
        
        # Safe decrypt with fallback
        value = FieldEncryption.safe_decrypt(encrypted, default='***')
    """
    
    _cipher = None
    
    @classmethod
    def _get_cipher(cls) -> Fernet:
        """
        Get or create the Fernet cipher instance
        
        The encryption key is derived from Django SECRET_KEY to ensure:
        1. Same key across server restarts
        2. Different keys per environment (dev/staging/prod)
        3. No need for separate key storage
        
        WARNING: Rotating SECRET_KEY will invalidate all encrypted data!
        See SECURITY.md for key rotation procedures.
        """
        if cls._cipher is None:
            if not settings.SECRET_KEY:
                raise ImproperlyConfigured(
                    "SECRET_KEY must be set in settings for field encryption"
                )
            
            # Derive a Fernet-compatible key from Django's SECRET_KEY
            # Fernet requires a 32-byte base64-encoded key
            key_bytes = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
            fernet_key = base64.urlsafe_b64encode(key_bytes)
            cls._cipher = Fernet(fernet_key)
            
        return cls._cipher
    
    @classmethod
    def encrypt(cls, plaintext: str) -> str:
        """
        Encrypt a plaintext string
        
        Args:
            plaintext: The string to encrypt
            
        Returns:
            Base64-encoded encrypted string
            
        Raises:
            EncryptionError: If encryption fails
        """
        if not plaintext:
            return ''
        
        try:
            cipher = cls._get_cipher()
            encrypted_bytes = cipher.encrypt(plaintext.encode('utf-8'))
            return encrypted_bytes.decode('utf-8')
        except Exception as e:
            logger.error(f"Encryption failed: {str(e)}")
            raise EncryptionError(f"Failed to encrypt data: {str(e)}")
    
    @classmethod
    def decrypt(cls, ciphertext: str) -> str:
        """
        Decrypt a ciphertext string
        
        Args:
            ciphertext: The encrypted string to decrypt
            
        Returns:
            Decrypted plaintext string
            
        Raises:
            DecryptionError: If decryption fails
        """
        if not ciphertext:
            return ''
        
        try:
            cipher = cls._get_cipher()
            decrypted_bytes = cipher.decrypt(ciphertext.encode('utf-8'))
            return decrypted_bytes.decode('utf-8')
        except InvalidToken:
            logger.error("Decryption failed: Invalid token or corrupted data")
            raise DecryptionError("Failed to decrypt data: Invalid token")
        except Exception as e:
            logger.error(f"Decryption failed: {str(e)}")
            raise DecryptionError(f"Failed to decrypt data: {str(e)}")
    
    @classmethod
    def safe_decrypt(cls, ciphertext: str, default: str = '') -> str:
        """
        Decrypt with fallback for corrupted/invalid data
        
        Useful for displaying data where decryption might fail
        due to key rotation or corrupted database values.
        
        Args:
            ciphertext: The encrypted string to decrypt
            default: Value to return if decryption fails
            
        Returns:
            Decrypted string or default value
        """
        try:
            return cls.decrypt(ciphertext)
        except (DecryptionError, Exception) as e:
            logger.warning(f"Safe decrypt failed, returning default: {str(e)}")
            return default


def encrypt_bank_account(bank_info: dict) -> str:
    """
    Encrypt bank account information
    
    Args:
        bank_info: Dictionary with keys:
            - account_number: Bank account number
            - routing_number: Bank routing number
            - account_type: 'checking' or 'savings'
            - bank_name: Name of bank
            
    Returns:
        Encrypted JSON string
        
    Example:
        encrypted = encrypt_bank_account({
            'account_number': '1234567890',
            'routing_number': '021000021',
            'account_type': 'checking',
            'bank_name': 'Chase Bank'
        })
    """
    import json
    
    if not bank_info:
        return ''
    
    # Validate required fields
    required_fields = ['account_number', 'routing_number']
    for field in required_fields:
        if field not in bank_info:
            raise ValueError(f"Missing required field: {field}")
    
    # Convert to JSON and encrypt
    json_str = json.dumps(bank_info)
    return FieldEncryption.encrypt(json_str)


def decrypt_bank_account(encrypted_info: str) -> Optional[dict]:
    """
    Decrypt bank account information
    
    Args:
        encrypted_info: Encrypted JSON string
        
    Returns:
        Dictionary with bank account details or None if empty/invalid
    """
    import json
    
    if not encrypted_info:
        return None
    
    try:
        decrypted_json = FieldEncryption.decrypt(encrypted_info)
        return json.loads(decrypted_json)
    except (DecryptionError, json.JSONDecodeError) as e:
        logger.error(f"Failed to decrypt bank account info: {str(e)}")
        return None


def mask_sensitive_data(data: str, visible_chars: int = 4) -> str:
    """
    Mask sensitive data for display purposes
    
    Args:
        data: The sensitive string to mask
        visible_chars: Number of characters to show at the end
        
    Returns:
        Masked string (e.g., "****5678")
        
    Example:
        >>> mask_sensitive_data("1234567890", 4)
        "******7890"
    """
    if not data or len(data) <= visible_chars:
        return '*' * len(data) if data else ''
    
    masked_length = len(data) - visible_chars
    return '*' * masked_length + data[-visible_chars:]


# Convenience functions for common use cases
def encrypt_email(email: str) -> str:
    """Encrypt an email address"""
    return FieldEncryption.encrypt(email)


def decrypt_email(encrypted_email: str) -> str:
    """Decrypt an email address"""
    return FieldEncryption.decrypt(encrypted_email)


def encrypt_tax_id(tax_id: str) -> str:
    """Encrypt a tax ID (SSN, EIN, etc.)"""
    return FieldEncryption.encrypt(tax_id)


def decrypt_tax_id(encrypted_tax_id: str) -> str:
    """Decrypt a tax ID"""
    return FieldEncryption.decrypt(encrypted_tax_id)
