# Database connection module (deprecated - connection handled in routes.py)
# Kept for compatibility
import asyncpg
import os

async def get_pool():
    """Get database connection pool"""
    return None
