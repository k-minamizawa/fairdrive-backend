"""
Azure MySQL接続テストスクリプト（簡素版）
フェーズ1.5: Azure MySQL疎通確認とテーブル作成テスト
絵文字を使用せず文字化けを回避
"""
import sys
import os
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from app.database import engine, create_tables, get_db
from app.models import User, Group, Member, Expense, UserSession
from sqlalchemy import text, inspect
from sqlalchemy.orm import sessionmaker
import traceback

def test_azure_connection():
    """Azure MySQL接続テスト"""
    print("=" * 60)
    print("Azure MySQL接続テストを開始します...")
    print("=" * 60)
    
    try:
        # 1. データベース接続テスト
        print("\n1. データベース接続テスト...")
        with engine.connect() as connection:
            result = connection.execute(text("SELECT VERSION()"))
            version = result.fetchone()[0]
            print(f"[SUCCESS] 接続成功! MySQL バージョン: {version}")
            
            # 現在の接続情報を確認
            result = connection.execute(text("SELECT USER(), DATABASE()"))
            user_db = result.fetchone()
            print(f"[SUCCESS] 接続ユーザー: {user_db[0]}")
            print(f"[SUCCESS] データベース: {user_db[1]}")
            
        # 2. SSL接続確認
        print("\n2. SSL接続確認...")
        with engine.connect() as connection:
            result = connection.execute(text("SHOW STATUS LIKE 'Ssl_cipher'"))
            ssl_info = result.fetchone()
            if ssl_info and ssl_info[1]:
                print(f"[SUCCESS] SSL接続確認済み: {ssl_info[1]}")
            else:
                print("[WARNING] SSL接続が確認できません")
                
        return True
        
    except Exception as e:
        print(f"[ERROR] 接続エラー: {e}")
        print(f"詳細: {traceback.format_exc()}")
        return False

def test_table_creation():
    """テーブル作成テスト"""
    print("\n" + "=" * 60)
    print("テーブル作成テストを開始します...")
    print("=" * 60)
    
    try:
        # 既存テーブルの確認
        print("\n1. 既存テーブル確認...")
        inspector = inspect(engine)
        existing_tables = inspector.get_table_names()
        print(f"既存テーブル数: {len(existing_tables)}")
        if existing_tables:
            print(f"既存テーブル: {', '.join(existing_tables)}")
        
        # テーブル作成実行
        print("\n2. テーブル作成実行...")
        create_tables()
        print("[SUCCESS] テーブル作成完了")
        
        # 作成後のテーブル確認
        print("\n3. 作成後テーブル確認...")
        inspector = inspect(engine)
        new_tables = inspector.get_table_names()
        print(f"作成後テーブル数: {len(new_tables)}")
        print(f"テーブル一覧: {', '.join(new_tables)}")
        
        # 期待されるテーブルがすべて存在することを確認
        expected_tables = ['users', 'user_sessions', 'groups', 'members', 'expenses', 'expense_participants']
        missing_tables = [table for table in expected_tables if table not in new_tables]
        
        if missing_tables:
            print(f"[WARNING] 不足テーブル: {', '.join(missing_tables)}")
        else:
            print("[SUCCESS] すべての期待テーブルが作成されました")
            
        return True
        
    except Exception as e:
        print(f"[ERROR] テーブル作成エラー: {e}")
        print(f"詳細: {traceback.format_exc()}")
        return False

def test_basic_crud():
    """基本CRUD操作テスト"""
    print("\n" + "=" * 60)
    print("基本CRUD操作テストを開始します...")
    print("=" * 60)
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    try:
        with SessionLocal() as db:
            # 1. ユーザー作成テスト
            print("\n1. ユーザー作成テスト...")
            test_user = User(
                display_name="テストユーザー",
                email="test@example.com"
            )
            db.add(test_user)
            db.commit()
            db.refresh(test_user)
            print(f"[SUCCESS] ユーザー作成成功: ID={test_user.id}, 名前={test_user.display_name}")
            
            # 2. グループ作成テスト
            print("\n2. グループ作成テスト...")
            test_group = Group(
                name="テストグループ",
                share_id="TEST001",
                owner_id=test_user.id
            )
            db.add(test_group)
            db.commit()
            db.refresh(test_group)
            print(f"[SUCCESS] グループ作成成功: ID={test_group.id}, 名前={test_group.name}")
            
            # 3. データ読み取りテスト
            print("\n3. データ読み取りテスト...")
            users = db.query(User).all()
            groups = db.query(Group).all()
            print(f"[SUCCESS] ユーザー数: {len(users)}")
            print(f"[SUCCESS] グループ数: {len(groups)}")
            
            # 4. リレーション確認
            print("\n4. リレーション確認...")
            user_with_groups = db.query(User).filter(User.id == test_user.id).first()
            if user_with_groups and user_with_groups.groups:
                print(f"[SUCCESS] ユーザーのグループ: {[g.name for g in user_with_groups.groups]}")
            else:
                print("[WARNING] リレーションデータが見つかりません")
            
            # 5. データ削除テスト（クリーンアップ）
            print("\n5. テストデータクリーンアップ...")
            db.delete(test_group)
            db.delete(test_user)
            db.commit()
            print("[SUCCESS] テストデータ削除完了")
            
        return True
        
    except Exception as e:
        print(f"[ERROR] CRUD操作エラー: {e}")
        print(f"詳細: {traceback.format_exc()}")
        return False

def main():
    """メイン実行関数"""
    print("Azure MySQL接続・テーブル・CRUD総合テスト")
    print("Tech0学習パッケージ準拠 FastAPI + SQLAlchemy")
    
    # 環境変数確認
    print(f"\n環境変数確認:")
    print(f"DB_HOST: {os.getenv('DB_HOST', 'not set')}")
    print(f"DB_USER: {os.getenv('DB_USER', 'not set')}")
    print(f"DB_NAME: {os.getenv('DB_NAME', 'not set')}")
    print(f"SSL_CA_PATH: {os.getenv('SSL_CA_PATH', 'not set')}")
    
    success_count = 0
    total_tests = 3
    
    # テスト実行
    if test_azure_connection():
        success_count += 1
    
    if test_table_creation():
        success_count += 1
        
    if test_basic_crud():
        success_count += 1
    
    # 結果サマリー
    print("\n" + "=" * 60)
    print("テスト結果サマリー")
    print("=" * 60)
    print(f"成功: {success_count}/{total_tests}")
    
    if success_count == total_tests:
        print("[SUCCESS] すべてのテストが成功しました！")
        print("Azure MySQL接続とデータベース操作が正常に動作しています。")
        return True
    else:
        print(f"[WARNING] {total_tests - success_count}個のテストが失敗しました。")
        print("上記のエラーメッセージを確認して問題を修正してください。")
        return False

if __name__ == "__main__":
    main()