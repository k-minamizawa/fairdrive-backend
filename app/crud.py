"""
CRUD操作関数群
Tech0学習パッケージ準拠のシンプルな関数ベース設計
"""
import uuid
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import select, insert, update, delete, func, and_, or_
from sqlalchemy.orm import Session, selectinload, noload
from sqlalchemy.exc import IntegrityError

from .models import User, UserSession, Group, Member, Expense, ExpenseParticipant, Category
from .schemas import (
    RegisterRequest, CreateGroupRequest, AddMemberRequest,
    CreateExpenseRequest, UpdateExpenseRequest, CreateCategoryRequest, UpdateCategoryRequest
)


# === ユーザー関連CRUD ===

def create_user(db: Session, user_data: RegisterRequest, hashed_password: str) -> User:
    """ユーザー作成（Tech0準拠）"""
    try:
        user = User(
            email=user_data.email,
            password=hashed_password,
            display_name=user_data.displayName or user_data.email.split('@')[0],
            last_login_at=datetime.utcnow()
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError:
        db.rollback()
        raise ValueError("このメールアドレスは既に登録されています")


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """メールアドレスでユーザー取得"""
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
    """IDでユーザー取得"""
    return db.query(User).filter(User.id == user_id).first()


def update_user_last_login(db: Session, user_id: str) -> None:
    """最終ログイン時刻更新"""
    db.query(User).filter(User.id == user_id).update({
        "last_login_at": datetime.utcnow()
    })
    db.commit()


def get_user_with_counts(db: Session, user_id: str) -> Optional[User]:
    """カウント情報付きユーザー取得"""
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        # グループ・メンバー数を取得
        groups_count = db.query(func.count(Group.id)).filter(Group.owner_id == user_id).scalar() or 0
        members_count = db.query(func.count(Member.id)).filter(Member.user_id == user_id).scalar() or 0
        
        # 動的に_count属性を追加
        user._count = {
            "groups": groups_count,
            "members": members_count
        }
    return user


# === セッション関連CRUD ===

def create_user_session(db: Session, user_id: str, access_token: str, refresh_token: str, expires_at: datetime) -> UserSession:
    """ユーザーセッション作成"""
    session = UserSession(
        user_id=user_id,
        access_token=access_token,
        refresh_token=refresh_token,
        expires_at=expires_at
    )
    
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session_by_refresh_token(db: Session, refresh_token: str) -> Optional[UserSession]:
    """リフレッシュトークンでセッション取得"""
    return db.query(UserSession).filter(UserSession.refresh_token == refresh_token).first()


def update_session_tokens(db: Session, session_id: str, access_token: str, refresh_token: str, expires_at: datetime) -> None:
    """セッショントークン更新"""
    db.query(UserSession).filter(UserSession.id == session_id).update({
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_at": expires_at
    })
    db.commit()


def delete_user_sessions(db: Session, user_id: str) -> None:
    """ユーザーのセッション削除"""
    db.query(UserSession).filter(UserSession.user_id == user_id).delete()
    db.commit()


# === グループ関連CRUD ===

def create_group(db: Session, group_data: CreateGroupRequest, owner_id: Optional[str], share_id: str) -> Group:
    """グループ作成"""
    try:
        group = Group(
            name=group_data.name,
            share_id=share_id,
            fuel_efficiency=group_data.fuel_efficiency,
            owner_id=owner_id,
            is_private=False
        )
        
        db.add(group)
        db.commit()
        db.refresh(group)
        
        # 初期メンバー追加（オーナー + 指定メンバー）
        if owner_id:
            # オーナーをメンバーに追加
            owner_user = get_user_by_id(db, owner_id)
            if owner_user:
                create_member(db, group.id, owner_user.display_name or "オーナー", owner_id)
        
        # 指定メンバー追加
        if group_data.members:
            for member_data in group_data.members:
                create_member(db, group.id, member_data.get("name"), None)
        
        return group
    except IntegrityError:
        db.rollback()
        raise ValueError("グループの作成に失敗しました")


def get_groups_paginated(db: Session, user_id: Optional[str] = None, page: int = 1, page_size: int = 10) -> tuple:
    """ページネーション付きグループ一覧取得（lazy='noload'依存版）"""
    query = db.query(Group).options(
        selectinload(Group.members),
        selectinload(Group.owner)
        # expensesはモデルレベルでlazy='noload'設定済み
    )
    
    if user_id:
        # ユーザーが関係するグループのみ
        query = query.filter(
            or_(
                Group.owner_id == user_id,
                Group.members.any(Member.user_id == user_id)
            )
        )
    
    total = query.count()
    groups = query.offset((page - 1) * page_size).limit(page_size).all()
    
    # カウント情報追加
    for group in groups:
        group._count = {
            "members": len(group.members),
            "expenses": db.query(func.count(Expense.id)).filter(Expense.group_id == group.id).scalar() or 0
        }
    
    return groups, {
        "page": page,
        "pageSize": page_size,
        "total": total,
        "totalPages": (total + page_size - 1) // page_size
    }


def get_group_by_id(db: Session, group_id: str) -> Optional[Group]:
    """IDでグループ取得"""
    return db.query(Group).options(
        selectinload(Group.members),
        selectinload(Group.owner)
        # expensesはlazy='noload'のため明示的なロードは不要
    ).filter(Group.id == group_id).first()


def get_group_by_share_id(db: Session, share_id: str) -> Optional[Group]:
    """共有IDでグループ取得"""
    return db.query(Group).options(
        selectinload(Group.members),
        selectinload(Group.owner)
        # expensesはlazy='noload'のため明示的なロードは不要
    ).filter(Group.share_id == share_id).first()


def get_group_with_expenses(db: Session, group_id: str) -> Optional[Group]:
    """IDでグループ取得（支出詳細込み）"""
    return db.query(Group).options(
        selectinload(Group.members),
        selectinload(Group.owner),
        selectinload(Group.expenses).selectinload(Expense.payer),
        selectinload(Group.expenses).selectinload(Expense.expense_participations).selectinload(ExpenseParticipant.member)
    ).filter(Group.id == group_id).first()


def update_group(db: Session, group_id: str, name: Optional[str] = None, fuel_efficiency: Optional[float] = None) -> Optional[Group]:
    """グループ更新"""
    update_data = {}
    if name is not None:
        update_data["name"] = name
    if fuel_efficiency is not None:
        update_data["fuel_efficiency"] = fuel_efficiency
    
    if update_data:
        update_data["updated_at"] = datetime.utcnow()
        db.query(Group).filter(Group.id == group_id).update(update_data)
        db.commit()
    
    return get_group_by_id(db, group_id)


def delete_group(db: Session, group_id: str) -> bool:
    """グループ削除"""
    result = db.query(Group).filter(Group.id == group_id).delete()
    db.commit()
    return result > 0


# === メンバー関連CRUD ===

def create_member(db: Session, group_id: str, name: str, user_id: Optional[str] = None) -> Member:
    """メンバー作成"""
    member = Member(
        group_id=group_id,
        name=name,
        user_id=user_id
    )
    
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


def get_members_by_group(db: Session, group_id: str) -> List[Member]:
    """グループのメンバー一覧取得"""
    return db.query(Member).options(
        selectinload(Member.user)
    ).filter(Member.group_id == group_id).all()


def get_member_by_id(db: Session, member_id: str) -> Optional[Member]:
    """IDでメンバー取得"""
    return db.query(Member).filter(Member.id == member_id).first()


def delete_member(db: Session, member_id: str) -> bool:
    """メンバー削除"""
    result = db.query(Member).filter(Member.id == member_id).delete()
    db.commit()
    return result > 0


# === 支出関連CRUD ===

def create_expense(db: Session, group_id: str, expense_data: CreateExpenseRequest) -> Expense:
    """支出作成"""
    expense = Expense(
        group_id=group_id,
        payer_id=expense_data.payer_id,
        amount=expense_data.amount,
        description=expense_data.description,
        category=expense_data.category,
        paid_at=expense_data.paid_at or datetime.utcnow()
    )
    
    db.add(expense)
    db.commit()
    db.refresh(expense)
    
    # 参加者設定（ExpenseParticipantテーブルを使用）
    if expense_data.participant_ids:
        participants = db.query(Member).filter(Member.id.in_(expense_data.participant_ids)).all()
        if participants:
            # 等分で分担額計算
            amount_per_person = float(expense_data.amount) / len(participants)
            
            for participant in participants:
                expense_participant = ExpenseParticipant(
                    expense_id=expense.id,
                    member_id=participant.id,
                    amount=amount_per_person
                )
                db.add(expense_participant)
            
            db.commit()
    
    return expense


def get_expenses_by_group_paginated(db: Session, group_id: str, page: int = 1, page_size: int = 10) -> tuple:
    """グループの支出一覧取得（ページネーション付き）"""
    query = db.query(Expense).options(
        selectinload(Expense.payer),
        selectinload(Expense.expense_participations)
    ).filter(Expense.group_id == group_id).order_by(Expense.created_at.desc())
    
    total = query.count()
    expenses = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return expenses, {
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": (total + page_size - 1) // page_size
    }


def get_expense_by_id(db: Session, expense_id: str) -> Optional[Expense]:
    """IDで支出取得"""
    return db.query(Expense).options(
        selectinload(Expense.payer),
        selectinload(Expense.expense_participations)
    ).filter(Expense.id == expense_id).first()


def update_expense(db: Session, expense_id: str, expense_data: UpdateExpenseRequest) -> Optional[Expense]:
    """支出更新"""
    update_data = {}
    if expense_data.amount is not None:
        update_data["amount"] = expense_data.amount
    if expense_data.description is not None:
        update_data["description"] = expense_data.description
    if expense_data.category is not None:
        update_data["category"] = expense_data.category
    if expense_data.paid_at is not None:
        update_data["paid_at"] = expense_data.paid_at
    
    if update_data:
        update_data["updated_at"] = datetime.utcnow()
        db.query(Expense).filter(Expense.id == expense_id).update(update_data)
        
        # 参加者更新（ExpenseParticipantテーブル使用）
        if expense_data.participant_ids is not None:
            # 既存の参加者を削除
            db.query(ExpenseParticipant).filter(ExpenseParticipant.expense_id == expense_id).delete()
            
            # 新しい参加者を追加
            expense = db.query(Expense).filter(Expense.id == expense_id).first()
            if expense and expense_data.participant_ids:
                participants = db.query(Member).filter(Member.id.in_(expense_data.participant_ids)).all()
                if participants:
                    amount_per_person = float(expense_data.amount or expense.amount) / len(participants)
                    
                    for participant in participants:
                        expense_participant = ExpenseParticipant(
                            expense_id=expense_id,
                            member_id=participant.id,
                            amount=amount_per_person
                        )
                        db.add(expense_participant)
        
        db.commit()
    
    return get_expense_by_id(db, expense_id)


def delete_expense(db: Session, expense_id: str) -> bool:
    """支出削除"""
    # 関連する参加者レコードも削除される（ON DELETE CASCADE）
    result = db.query(Expense).filter(Expense.id == expense_id).delete()
    db.commit()
    return result > 0


# === カテゴリ関連CRUD ===

def get_categories(db: Session, is_active: Optional[bool] = None) -> List[Category]:
    """カテゴリ一覧取得"""
    query = db.query(Category)
    if is_active is not None:
        query = query.filter(Category.is_active == is_active)
    return query.order_by(Category.name).all()


def get_category_by_id(db: Session, category_id: str) -> Optional[Category]:
    """IDでカテゴリ取得"""
    return db.query(Category).filter(Category.id == category_id).first()


def create_category(db: Session, category_data: CreateCategoryRequest) -> Category:
    """カテゴリ作成"""
    category = Category(
        name=category_data.name,
        description=category_data.description,
        color=category_data.color
    )
    
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def update_category(db: Session, category_id: str, category_data: UpdateCategoryRequest) -> Optional[Category]:
    """カテゴリ更新"""
    update_data = {}
    if category_data.name is not None:
        update_data["name"] = category_data.name
    if category_data.description is not None:
        update_data["description"] = category_data.description
    if category_data.color is not None:
        update_data["color"] = category_data.color
    if category_data.is_active is not None:
        update_data["is_active"] = category_data.is_active
    
    if update_data:
        update_data["updated_at"] = datetime.utcnow()
        db.query(Category).filter(Category.id == category_id).update(update_data)
        db.commit()
    
    return get_category_by_id(db, category_id)


def delete_category(db: Session, category_id: str) -> bool:
    """カテゴリ削除"""
    result = db.query(Category).filter(Category.id == category_id).delete()
    db.commit()
    return result > 0


# === 清算計算関連 ===

def calculate_settlement(db: Session, group_id: str) -> Dict[str, Any]:
    """清算計算（Decimal使用版）"""
    # グループの全支出と参加者を取得
    expenses = db.query(Expense).options(
        selectinload(Expense.expense_participations)
    ).filter(Expense.group_id == group_id).all()
    
    members = get_members_by_group(db, group_id)
    
    # 各メンバーの残高計算（Decimal使用）
    balances = {}
    for member in members:
        balances[member.id] = {
            "member": member,
            "paid": Decimal('0.00'),      # 支払った金額
            "owe": Decimal('0.00'),       # 負担すべき金額
            "balance": Decimal('0.00')    # 残高（プラス=受け取り、マイナス=支払い）
        }
    
    # 支出から残高計算
    for expense in expenses:
        payer_id = expense.payer_id
        participants = expense.expense_participations or []
        
        if participants:
            # 支払者の支払額を増やす
            if payer_id in balances:
                balances[payer_id]["paid"] += Decimal(str(expense.amount))
            
            # 各参加者の負担額を増やす（ExpenseParticipantのamountを使用）
            for participation in participants:
                if participation.member_id in balances:
                    balances[participation.member_id]["owe"] += Decimal(str(participation.amount))
    
    # 残高計算
    for member_id, balance_data in balances.items():
        balance_data["balance"] = balance_data["paid"] - balance_data["owe"]
    
    # 端数調整：全メンバーの残高合計を0に近づける
    total_balance = sum(data["balance"] for data in balances.values())
    if abs(total_balance) > Decimal('0.01'):
        # 最大絶対値残高のメンバーに端数を割り振る
        max_balance_member_id = max(balances.keys(), key=lambda x: abs(balances[x]["balance"]))
        balances[max_balance_member_id]["balance"] -= total_balance
    
    # 清算リスト生成（Decimal使用版）
    settlements = []
    positive_balances = [(mid, data) for mid, data in balances.items() if data["balance"] > Decimal('0.01')]
    negative_balances = [(mid, data) for mid, data in balances.items() if data["balance"] < Decimal('-0.01')]
    
    for debtor_id, debtor_data in negative_balances:
        debt = abs(debtor_data["balance"])
        
        for creditor_id, creditor_data in positive_balances:
            if debt <= Decimal('0.01'):
                break
            
            credit = creditor_data["balance"]
            if credit <= Decimal('0.01'):
                continue
            
            # 清算額決定（Decimal使用）
            settlement_amount = min(debt, credit)
            
            settlements.append({
                "from_member": debtor_data["member"],
                "to_member": creditor_data["member"],
                "amount": float(settlement_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
            })
            
            # 残高更新
            debt -= settlement_amount
            balances[debtor_id]["balance"] += settlement_amount
            balances[creditor_id]["balance"] -= settlement_amount
    
    # レスポンス形式に変換（Decimal使用）
    balance_responses = [
        {
            "member": data["member"],
            "balance": float(data["balance"].quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
        }
        for data in balances.values()
    ]
    
    return {
        "groupId": group_id,
        "balances": balance_responses,
        "settlements": settlements
    }


# === ユーティリティ関数 ===

def generate_share_id(db: Session) -> str:
    """ユニークな共有ID生成"""
    import random
    import string
    
    while True:
        share_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        existing = db.query(Group).filter(Group.share_id == share_id).first()
        if not existing:
            return share_id