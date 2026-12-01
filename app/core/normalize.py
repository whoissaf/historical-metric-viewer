import unicodedata
import re

def compute_dedup_hash(text: str) -> str:
    if not text:
        text = ""
    # Strip HTML tags
    clean = re.sub(r'<[^<]+?>', '', text)
    # Unicode NFC normalization
    normalized = unicodedata.normalize('NFC', clean)
    # Collapse whitespace
    collapsed = re.sub(r'\s+', ' ', normalized).strip()
    import hashlib
    return hashlib.sha256(collapsed.encode('utf-8')).hexdigest()
