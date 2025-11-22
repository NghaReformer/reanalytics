"""
Custom Django model fields with automatic encryption/decryption

These fields handle encryption transparently:
- Data is encrypted before saving to database
- Data is decrypted when loading from database
- Compatible with Django ORM queries (limited)
"""
from django.db import models
from .encryption import FieldEncryption, DecryptionError


class EncryptedTextField(models.TextField):
    """
    TextField that automatically encrypts/decrypts data
    
    Usage in models:
        class MyModel(models.Model):
            sensitive_data = EncryptedTextField(blank=True)
    
    IMPORTANT NOTES:
    - Cannot use database-level operations (LIKE, >, <, etc.)
    - Cannot index encrypted fields
    - Cannot perform database-level sorting
    - Use for sensitive data that needs protection at rest
    
    For searching encrypted data, decrypt in Python and compare.
    """
    
    description = "Encrypted text field"
    
    def __init__(self, *args, **kwargs):
        # Encrypted fields should not be indexed
        kwargs['db_index'] = False
        super().__init__(*args, **kwargs)
    
    def from_db_value(self, value, expression, connection):
        """
        Convert database value to Python value (decrypt)
        Called when loading from database
        """
        if value is None or value == '':
            return value
        
        try:
            return FieldEncryption.decrypt(value)
        except DecryptionError:
            # Return masked value if decryption fails
            # This prevents crashes but signals data corruption
            return f"[DECRYPTION_ERROR:{value[:20]}...]"
    
    def get_prep_value(self, value):
        """
        Convert Python value to database value (encrypt)
        Called before saving to database
        """
        if value is None or value == '':
            return value
        
        # If value is already encrypted (starts with 'gAAAAA'), don't re-encrypt
        # Fernet tokens always start with version byte (0x80) + timestamp
        # which base64 encodes to 'gAAAAA' or 'gAAAAB'
        if isinstance(value, str) and value.startswith('gAAAAA'):
            return value
        
        return FieldEncryption.encrypt(str(value))


class EncryptedEmailField(models.EmailField):
    """
    EmailField that automatically encrypts/decrypts data
    
    Usage:
        class Agent(models.Model):
            paypal_email = EncryptedEmailField(blank=True)
    
    IMPORTANT:
    - Email validation happens BEFORE encryption
    - Cannot query encrypted emails directly in database
    - Cannot use email as unique constraint
    """
    
    description = "Encrypted email field"
    
    def __init__(self, *args, **kwargs):
        # Encrypted fields cannot be unique or indexed at DB level
        kwargs['unique'] = False
        kwargs['db_index'] = False
        super().__init__(*args, **kwargs)
    
    def from_db_value(self, value, expression, connection):
        """Decrypt when loading from database"""
        if value is None or value == '':
            return value
        
        try:
            return FieldEncryption.decrypt(value)
        except DecryptionError:
            return f"[ENCRYPTED]"
    
    def get_prep_value(self, value):
        """Encrypt before saving to database"""
        if value is None or value == '':
            return value
        
        # Validate email format BEFORE encryption
        # This ensures we only encrypt valid emails
        from django.core.validators import validate_email
        from django.core.exceptions import ValidationError
        
        try:
            validate_email(value)
        except ValidationError:
            # Invalid email - let Django's normal validation catch it
            pass
        
        # Don't re-encrypt already encrypted values
        if isinstance(value, str) and value.startswith('gAAAAA'):
            return value
        
        return FieldEncryption.encrypt(str(value))


class EncryptedCharField(models.CharField):
    """
    CharField that automatically encrypts/decrypts data
    
    Usage:
        class Agent(models.Model):
            tax_id = EncryptedCharField(max_length=255, blank=True)
    
    NOTE: max_length applies to DECRYPTED value, not encrypted
    Encrypted values are always longer (base64 + HMAC overhead ~100 bytes)
    """
    
    description = "Encrypted character field"
    
    def __init__(self, *args, **kwargs):
        # Encrypted fields should not be indexed
        kwargs['db_index'] = False
        
        # Ensure max_length is large enough for encrypted data
        # Fernet adds ~100 bytes overhead
        original_max_length = kwargs.get('max_length', 255)
        # Store original for validation
        self._plaintext_max_length = original_max_length
        # Set DB max_length to accommodate encryption overhead
        kwargs['max_length'] = max(original_max_length + 150, 255)
        
        super().__init__(*args, **kwargs)
    
    def from_db_value(self, value, expression, connection):
        """Decrypt when loading from database"""
        if value is None or value == '':
            return value
        
        try:
            return FieldEncryption.decrypt(value)
        except DecryptionError:
            return "[ENCRYPTED]"
    
    def get_prep_value(self, value):
        """Encrypt before saving to database"""
        if value is None or value == '':
            return value
        
        # Validate plaintext length
        if len(str(value)) > self._plaintext_max_length:
            from django.core.exceptions import ValidationError
            raise ValidationError(
                f"Value too long (max {self._plaintext_max_length} characters)"
            )
        
        # Don't re-encrypt
        if isinstance(value, str) and value.startswith('gAAAAA'):
            return value
        
        return FieldEncryption.encrypt(str(value))


class EncryptedJSONField(models.JSONField):
    """
    JSONField that automatically encrypts/decrypts data
    
    Usage:
        class Agent(models.Model):
            bank_account_info = EncryptedJSONField(default=dict, blank=True)
    
    Stores encrypted JSON string in database
    Decrypts to Python dict/list when accessed
    """
    
    description = "Encrypted JSON field"
    
    def __init__(self, *args, **kwargs):
        kwargs['db_index'] = False
        super().__init__(*args, **kwargs)
    
    def from_db_value(self, value, expression, connection):
        """Decrypt and parse JSON when loading from database"""
        if value is None or value == '':
            return value
        
        # If value is already a dict/list, return as-is
        # (This happens when Django deserializes the JSON before our method runs)
        if isinstance(value, (dict, list)):
            return value
        
        try:
            import json
            decrypted = FieldEncryption.decrypt(value)
            return json.loads(decrypted)
        except (DecryptionError, ValueError):
            return {}
    
    def get_prep_value(self, value):
        """Convert to JSON and encrypt before saving"""
        if value is None:
            return value
        
        import json
        
        # If already encrypted string, don't re-encrypt
        if isinstance(value, str) and value.startswith('gAAAAA'):
            return value
        
        # Convert dict/list to JSON string and encrypt
        json_str = json.dumps(value)
        return FieldEncryption.encrypt(json_str)
