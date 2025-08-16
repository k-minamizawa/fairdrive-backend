"""
共通依存関数
循環インポートを回避するため、認証とエラーハンドリングを分離
"""
from fastapi import Header, HTTPException
from typing import Optional
from .guest_auth import validate_guest_session


async def get_current_user_dependency(authorization: Optional[str] = Header(None)):
    """認証ユーザー取得の依存性注入"""
    if not authorization:
        raise HTTPException(status_code=401, detail="認証トークンが必要です")
    
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="無効な認証形式です")
    
    token = authorization.replace("Bearer ", "")
    user = validate_guest_session(token)
    
    if not user:
        raise HTTPException(status_code=401, detail="無効または期限切れのトークンです")
    
    return user