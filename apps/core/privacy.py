import hashlib
from django.conf import settings

def mask_sensitive_data(value, visible_prefix=2, visible_suffix=2):
    """Masks PII: e.g. 12345678 -> 12****78"""
    if not value:
        return "|"
    str_val = str(value).strip()
    if len(str_val) <= (visible_prefix + visible_suffix):
        return str_val
    
    prefix = str_val[:visible_prefix]
    suffix = str_val[-visible_suffix:] if visible_suffix > 0 else ''
    masked_len = max(len(str_val) - visible_prefix - visible_suffix, 3)
    return f"{prefix}{'*' * masked_len}{suffix}"

def generate_fubt(county_code: str, national_id: str, salt: str = None) -> str:
    """
    Farmer Unified Beneficiary Token.
    Deterministic, salted, irreversible hash. Used as the primary identifier
    across the platform instead of National ID.
    Format: FSRP-KE-{COUNTY}-{HASH_PREFIX}
    """
    salt = salt or settings.FUBT_SALT
    raw = f"{national_id}:{salt}"
    hashed = hashlib.sha256(raw.encode()).hexdigest()[:10].upper()
    return f"FSRP-KE-{county_code}-{hashed}"

def k_anonymity_suppress(value, threshold=5):
    """
    Suppresses values below threshold to prevent re-identification in dashboards.
    """
    try:
        if int(value) < threshold:
            return "<5 (suppressed)"
    except (ValueError, TypeError):
        pass
    return value