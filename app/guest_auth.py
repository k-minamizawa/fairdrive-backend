"""
ゲスト認証システム
シンプルなセッション管理（後でJWT認証に置換予定）
"""

import uuid
import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from .config import get_settings

settings = get_settings()

def create_guest_session() -> Dict[str, Any]:
    """ゲストセッション作成（UUID利用）"""
    guest_id = f"guest_{int(datetime.utcnow().timestamp() * 1000)}"
    
    # JWT ペイロード
    payload = {
        "id": guest_id,
        "email": "guest@fairdrive.app",
        "is_guest": True,
        "exp": datetime.utcnow() + timedelta(hours=24),
        "iat": datetime.utcnow(),
        "iss": "fairdrive-api"
    }
    
    # JWT トークン生成
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    
    return {
        "guest_id": guest_id,
        "session_token": token,
        "created_at": datetime.utcnow(),
        "is_guest": True,
        "email": "guest@fairdrive.app"
    }

def validate_guest_session(token: str) -> Optional[Dict[str, Any]]:
    """ゲストセッション検証"""
    try:
        # JWT デコード
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        
        # ゲストセッションかチェック
        if not payload.get("is_guest", False):
            return None
            
        return {
            "id": payload["id"],
            "email": payload["email"],
            "is_guest": payload["is_guest"]
        }
        
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def generate_simple_token(guest_id: str) -> str:
    """シンプルなトークン生成（開発用）"""
    payload = {
        "guest_id": guest_id,
        "created_at": datetime.utcnow().isoformat()
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")