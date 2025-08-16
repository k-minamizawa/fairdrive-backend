"""
設定管理
Tech0学習パッケージに準拠したシンプルな設定管理
"""
import os
from dotenv import load_dotenv
from pathlib import Path

# 環境変数の読み込み
env_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

class Settings:
    """アプリケーション設定"""
    
    # データベース設定
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', 'password')
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = os.getenv('DB_PORT', '3306')
    DB_NAME = os.getenv('DB_NAME', 'fairdrive')
    @property
    def SSL_CA_PATH(self) -> str:
        """SSL証明書パスを絶対パスで取得"""
        ssl_path = os.getenv('SSL_CA_PATH')
        if ssl_path and ssl_path.startswith('./'):
            # 相対パスの場合は絶対パスに変換
            current_dir = Path(__file__).resolve().parent.parent
            return str(current_dir / ssl_path[2:])
        return ssl_path
    
    # MySQLのURL構築
    @property
    def DATABASE_URL(self) -> str:
        return f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    # JWT設定
    SECRET_KEY = os.getenv("JWT_SECRET", "your-secret-key-here") 
    JWT_SECRET = os.getenv("JWT_SECRET", "your-secret-key-here")
    JWT_REFRESH_SECRET = os.getenv("JWT_REFRESH_SECRET", "your-refresh-secret-key-here")
    JWT_ALGORITHM = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    JWT_REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    JWT_GUEST_TOKEN_EXPIRE_HOURS = int(os.getenv("JWT_GUEST_TOKEN_EXPIRE_HOURS", "24"))
    
    # アプリケーション設定
    APP_NAME = os.getenv("APP_NAME", "FAIR DRIVE API SIMPLE")
    APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    ENV = os.getenv("ENV", "development")
    
    # CORS設定
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")
    CORS_CREDENTIALS = os.getenv("CORS_CREDENTIALS", "true").lower() == "true"
    
    # LINE認証設定（オプション）
    LINE_CHANNEL_ID = os.getenv("LINE_CHANNEL_ID")
    LINE_CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET")
    
    # ガソリン価格API設定
    GAS_PRICE_API_URL = os.getenv("GAS_PRICE_API_URL", "")
    GAS_PRICE_CACHE_MINUTES = int(os.getenv("GAS_PRICE_CACHE_MINUTES", "60"))
    
    # サーバー設定
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8000"))

# グローバル設定インスタンス
settings = Settings()

def get_settings() -> Settings:
    """設定インスタンスを返す"""
    return settings