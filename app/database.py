"""
データベース接続設定
Tech0学習パッケージに準拠したシンプルなDB接続管理
"""
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings

# Base クラス作成
Base = declarative_base()

# データベースエンジン作成（Tech0準拠）
connect_args = {}
if settings.SSL_CA_PATH:
    connect_args["ssl_ca"] = settings.SSL_CA_PATH

engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # デバッグモードでSQLログ出力
    pool_pre_ping=True,
    pool_recycle=3600,
    connect_args=connect_args
)

# セッション作成
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """
    データベースセッション取得
    FastAPI の Depends で使用
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    """
    テーブル作成（Tech0準拠）
    """
    # インスペクターを作成
    inspector = inspect(engine)
    
    # 既存のテーブルを取得
    existing_tables = inspector.get_table_names()
    
    print("Checking tables...")
    
    # テーブルが存在しない場合は作成
    if not existing_tables or 'users' not in existing_tables:
        print("Creating tables >>> ")
        try:
            Base.metadata.create_all(bind=engine)
            print("Tables created successfully!")
        except Exception as e:
            print(f"Error creating tables: {e}")
            raise
    else:
        print("Tables already exist.")

def drop_tables():
    """
    テーブル削除（開発・テスト用）
    """
    Base.metadata.drop_all(bind=engine)
    print("All tables dropped.")