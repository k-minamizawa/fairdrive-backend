#!/usr/bin/env python3
"""
既存の支出データを削除するスクリプト
問題を引き起こしている古いexpensesとexpense_participantsデータを削除
"""
import os
import sys
from pathlib import Path

# プロジェクトルートをPATHに追加
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

# 設定とデータベースをインポート
from app.config import settings
from app.database import engine, SessionLocal
from sqlalchemy import text

def cleanup_expense_data():
    """既存の支出データを削除"""
    
    # データベースセッション作成
    session = SessionLocal()
    
    try:
        print("=== 支出データクリーンアップ開始 ===")
        
        # 1. 現在のデータ状況を確認
        print("\n1. 現在のデータ状況を確認...")
        
        # グループ数確認
        groups_count = session.execute(text("SELECT COUNT(*) FROM `groups`")).scalar()
        print(f"   グループ数: {groups_count}")
        
        # 支出数確認
        expenses_count = session.execute(text("SELECT COUNT(*) FROM expenses")).scalar()
        print(f"   支出数: {expenses_count}")
        
        # 支出参加者数確認
        participants_count = session.execute(text("SELECT COUNT(*) FROM expense_participants")).scalar()
        print(f"   支出参加者数: {participants_count}")
        
        # 2. 支出データの詳細を確認
        print("\n2. 支出データの詳細を確認...")
        expenses_detail = session.execute(text("""
            SELECT e.id, e.group_id, e.description, e.amount, g.name as group_name
            FROM expenses e 
            JOIN `groups` g ON e.group_id = g.id 
            ORDER BY e.created_at
        """)).fetchall()
        
        if expenses_detail:
            print("   既存の支出データ:")
            for exp in expenses_detail:
                print(f"     - ID: {exp[0][:8]}..., グループ: {exp[4]}, 説明: {exp[2]}, 金額: {exp[3]}")
        
        # 3. expense_participantsテーブルをクリア
        print("\n3. expense_participantsテーブルを削除...")
        deleted_participants = session.execute(text("DELETE FROM expense_participants")).rowcount
        print(f"   削除された参加者レコード数: {deleted_participants}")
        
        # 4. expensesテーブルをクリア
        print("\n4. expensesテーブルを削除...")
        deleted_expenses = session.execute(text("DELETE FROM expenses")).rowcount
        print(f"   削除された支出レコード数: {deleted_expenses}")
        
        # コミット
        session.commit()
        print("\n✅ 削除が正常に完了しました")
        
        # 5. 削除後の状況確認
        print("\n5. 削除後の状況確認...")
        final_expenses = session.execute(text("SELECT COUNT(*) FROM expenses")).scalar()
        final_participants = session.execute(text("SELECT COUNT(*) FROM expense_participants")).scalar()
        print(f"   残りの支出数: {final_expenses}")
        print(f"   残りの支出参加者数: {final_participants}")
        
        print("\n=== クリーンアップ完了 ===")
        
    except Exception as e:
        print(f"ERROR: エラーが発生しました: {e}")
        session.rollback()
        raise
    finally:
        session.close()

if __name__ == "__main__":
    cleanup_expense_data()