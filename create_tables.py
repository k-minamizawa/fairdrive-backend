"""
テーブル作成・初期化スクリプト
Tech0学習パッケージ準拠
"""
import os
import sys
from pathlib import Path

# パッケージのパスを追加
sys.path.append(str(Path(__file__).resolve().parent))

from app.database import create_tables, SessionLocal
from app.models import User, Group, Member, Expense


def init_db():
    """データベース初期化"""
    print("=== FairDrive Database Initialization ===")
    create_tables()


def insert_sample_data():
    """サンプルデータ投入（開発・テスト用）"""
    print("\n=== Inserting Sample Data ===")
    
    session = SessionLocal()
    
    try:
        # 既存データチェック
        existing_users = session.query(User).count()
        if existing_users > 0:
            print("Sample data already exists. Skipping...")
            return
        
        # サンプルユーザー作成
        sample_users = [
            User(
                email="admin@fairdrive.com",
                display_name="管理者",
                password="$2b$12$LQv3c1yqBwWNfhS7CPjFz.7H8LKjS5T6YOJVgKbq3KVOeAQe5i0Wu"  # "password"
            ),
            User(
                email="user1@example.com",
                display_name="テストユーザー1",
                password="$2b$12$LQv3c1yqBwWNfhS7CPjFz.7H8LKjS5T6YOJVgKbq3KVOeAQe5i0Wu"  # "password"
            ),
            User(
                email="user2@example.com", 
                display_name="テストユーザー2",
                password="$2b$12$LQv3c1yqBwWNfhS7CPjFz.7H8LKjS5T6YOJVgKbq3KVOeAQe5i0Wu"  # "password"
            )
        ]
        
        session.add_all(sample_users)
        session.commit()
        
        # ユーザーIDを取得
        admin_user = session.query(User).filter(User.email == "admin@fairdrive.com").first()
        user1 = session.query(User).filter(User.email == "user1@example.com").first()
        
        # サンプルグループ作成
        sample_group = Group(
            name="テストグループ",
            share_id="TEST001",
            fuel_efficiency=15.5,
            owner_id=admin_user.id,
            is_private=False
        )
        
        session.add(sample_group)
        session.commit()
        
        # サンプルメンバー追加
        sample_members = [
            Member(
                group_id=sample_group.id,
                name="管理者",
                user_id=admin_user.id
            ),
            Member(
                group_id=sample_group.id,
                name="メンバー1",
                user_id=user1.id
            ),
            Member(
                group_id=sample_group.id,
                name="ゲストメンバー",
                user_id=None  # ゲストユーザー
            )
        ]
        
        session.add_all(sample_members)
        session.commit()
        
        # メンバーIDを取得
        admin_member = session.query(Member).filter(
            Member.group_id == sample_group.id,
            Member.user_id == admin_user.id
        ).first()
        
        member1 = session.query(Member).filter(
            Member.group_id == sample_group.id,
            Member.user_id == user1.id
        ).first()
        
        # サンプル支出作成
        sample_expenses = [
            Expense(
                group_id=sample_group.id,
                payer_id=admin_member.id,
                amount=1500.00,
                description="ランチ代",
                category="食事"
            ),
            Expense(
                group_id=sample_group.id,
                payer_id=member1.id,
                amount=3000.00,
                description="ガソリン代",
                category="交通費"
            )
        ]
        
        session.add_all(sample_expenses)
        session.commit()
        
        # 支出参加者を追加（全員が参加）
        for expense in sample_expenses:
            expense.participants = [admin_member, member1]
        
        session.commit()
        
        print("Sample data inserted successfully!")
        print(f"- Users: {len(sample_users)}")
        print(f"- Groups: 1")
        print(f"- Members: {len(sample_members)}")
        print(f"- Expenses: {len(sample_expenses)}")
        
    except Exception as e:
        print(f"Error inserting sample data: {e}")
        session.rollback()
        raise
    finally:
        session.close()


def main():
    """メイン処理"""
    try:
        # データベース初期化
        init_db()
        
        # 環境変数で制御
        insert_samples = os.getenv("INSERT_SAMPLE_DATA", "true").lower() == "true"
        
        if insert_samples:
            insert_sample_data()
        else:
            print("Sample data insertion skipped (set INSERT_SAMPLE_DATA=true to enable)")
        
        print("\n=== Database initialization completed! ===")
        
    except Exception as e:
        print(f"Database initialization failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()