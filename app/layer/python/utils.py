"""
Simple utilities for Lambda Layer
"""
import json
from datetime import datetime

def hello_from_layer():
    """
    Simple layer function to demonstrate usage
    """
    return "Hello from Lambda Layer!"

def get_timestamp():
    """
    Gets current timestamp in ISO format
    """
    return datetime.utcnow().isoformat() + 'Z'

def format_response(message, status="success"):
    """
    Formats a simple response
    """
    return {
        "status": status,
        "message": message,
        "timestamp": get_timestamp()
    }
