"""
Helper utility functions.
"""
import secrets
import string
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import re


def generate_random_string(length: int = 32) -> str:
    """Generate a random string of specified length."""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def validate_email(email: str) -> bool:
    """Validate email format."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    return re.match(pattern, email) is not None


def validate_password_strength(password: str) -> Dict[str, Any]:
    """
    Validate password strength.
    Returns dict with validation results.
    """
    result = {
        "is_valid": True,
        "errors": []
    }
    
    if len(password) < 8:
        result["is_valid"] = False
        result["errors"].append("Password must be at least 8 characters long")
    
    if not re.search(r"[A-Z]", password):
        result["is_valid"] = False
        result["errors"].append("Password must contain at least one uppercase letter")
    
    if not re.search(r"[a-z]", password):
        result["is_valid"] = False
        result["errors"].append("Password must contain at least one lowercase letter")
    
    if not re.search(r"\d", password):
        result["is_valid"] = False
        result["errors"].append("Password must contain at least one digit")
    
    return result


def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format datetime to string."""
    return dt.strftime(format_str)


def parse_datetime(dt_str: str, format_str: str = "%Y-%m-%d %H:%M:%S") -> datetime:
    """Parse string to datetime."""
    return datetime.strptime(dt_str, format_str)


def get_days_ago(days: int) -> datetime:
    """Get datetime N days ago."""
    return datetime.utcnow() - timedelta(days=days)


def slugify(text: str) -> str:
    """Convert text to URL-friendly slug."""
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    text = text.strip('-')
    return text


def paginate_query(query, page: int = 1, per_page: int = 10):
    """
    Paginate SQLAlchemy query.
    Returns paginated results and metadata.
    """
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page,
        "has_prev": page > 1,
        "has_next": page * per_page < total
    }


def clean_dict(data: dict, remove_none: bool = True, remove_empty_strings: bool = True) -> dict:
    """Clean dictionary by removing None values and empty strings."""
    cleaned = {}
    for key, value in data.items():
        if remove_none and value is None:
            continue
        if remove_empty_strings and value == "":
            continue
        if isinstance(value, dict):
            value = clean_dict(value, remove_none, remove_empty_strings)
        cleaned[key] = value
    return cleaned


def merge_dicts(*dicts: dict) -> dict:
    """Merge multiple dictionaries."""
    result = {}
    for d in dicts:
        result.update(d)
    return result


class ResponseHelper:
    """Helper class for API responses."""
    
    @staticmethod
    def success(data: Any = None, message: str = "Success") -> Dict[str, Any]:
        """Create success response."""
        return {
            "success": True,
            "message": message,
            "data": data
        }
    
    @staticmethod
    def error(message: str = "Error", errors: Optional[List[str]] = None) -> Dict[str, Any]:
        """Create error response."""
        return {
            "success": False,
            "message": message,
            "errors": errors or []
        }
    
    @staticmethod
    def paginated(items: List[Any], total: int, page: int, per_page: int) -> Dict[str, Any]:
        """Create paginated response."""
        return {
            "success": True,
            "data": {
                "items": items,
                "pagination": {
                    "total": total,
                    "page": page,
                    "per_page": per_page,
                    "total_pages": (total + per_page - 1) // per_page,
                    "has_prev": page > 1,
                    "has_next": page * per_page < total
                }
            }
        }