"""
全データモデル定義
Tech0学習パッケージ準拠のSQLAlchemy 2.0スタイル
現行データベース構造との完全互換性を維持
"""
import uuid
from datetime import datetime
from sqlalchemy import String, Integer, DECIMAL, Boolean, DateTime, Text, ForeignKey, Table, Column, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


# NOTE: 支出参加者は独立したテーブルとして定義（Prismaとの互換性確保）
# expense_participants Table は使用せず、ExpenseParticipantクラスを使用


class User(Base):
    """ユーザーテーブル（現行users完全対応）"""
    __tablename__ = "users"
    
    # 主キー（UUID）
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # ユーザー情報
    line_user_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=True)
    picture_url: Mapped[str] = mapped_column(Text, nullable=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=True)
    password: Mapped[str] = mapped_column(String(255), nullable=True)
    last_login_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    
    # タイムスタンプ
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # リレーション
    groups: Mapped[list["Group"]] = relationship("Group", back_populates="owner")
    members: Mapped[list["Member"]] = relationship("Member", back_populates="user")
    sessions: Mapped[list["UserSession"]] = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")


class UserSession(Base):
    """ユーザーセッションテーブル（現行user_sessions完全対応）"""
    __tablename__ = "user_sessions"
    
    # 主キー（UUID）
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # セッション情報
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    access_token: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token: Mapped[str] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    
    # リレーション
    user: Mapped["User"] = relationship("User", back_populates="sessions")


class Group(Base):
    """グループテーブル（現行groups完全対応）"""
    __tablename__ = "groups"
    
    # 主キー（UUID）
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # グループ情報
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    share_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    fuel_efficiency: Mapped[float] = mapped_column(DECIMAL(8, 2), nullable=True)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # タイムスタンプ
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # リレーション
    owner: Mapped["User"] = relationship("User", back_populates="groups")
    members: Mapped[list["Member"]] = relationship("Member", back_populates="group", cascade="all, delete-orphan")
    expenses: Mapped[list["Expense"]] = relationship("Expense", back_populates="group", cascade="all, delete-orphan", lazy='noload')


class Member(Base):
    """メンバーテーブル（現行members完全対応）"""
    __tablename__ = "members"
    
    # 主キー（UUID）
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # メンバー情報
    group_id: Mapped[str] = mapped_column(String(36), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)  # ゲストメンバー対応
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    
    # リレーション
    group: Mapped["Group"] = relationship("Group", back_populates="members")
    user: Mapped["User"] = relationship("User", back_populates="members")
    paid_expenses: Mapped[list["Expense"]] = relationship("Expense", back_populates="payer")
    expense_participations: Mapped[list["ExpenseParticipant"]] = relationship("ExpenseParticipant", back_populates="member")


class Expense(Base):
    """支出テーブル（現行expenses完全対応）"""
    __tablename__ = "expenses"
    
    # 主キー（UUID）
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 支出情報
    group_id: Mapped[str] = mapped_column(String(36), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False)
    payer_id: Mapped[str] = mapped_column(String(36), ForeignKey("members.id"), nullable=False)
    amount: Mapped[float] = mapped_column(DECIMAL(10, 2), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(255), nullable=True)
    paid_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    
    # タイムスタンプ
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # リレーション
    group: Mapped["Group"] = relationship("Group", back_populates="expenses")
    payer: Mapped["Member"] = relationship("Member", back_populates="paid_expenses")
    expense_participations: Mapped[list["ExpenseParticipant"]] = relationship("ExpenseParticipant", back_populates="expense")


class ExpenseParticipant(Base):
    """支出参加者テーブル（Prisma _expenseparticipants互換）"""
    __tablename__ = "expense_participants"
    
    # 主キー（UUID）
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 参加者情報
    expense_id: Mapped[str] = mapped_column(String(36), ForeignKey("expenses.id", ondelete="CASCADE"), nullable=False)
    member_id: Mapped[str] = mapped_column(String(36), ForeignKey("members.id", ondelete="CASCADE"), nullable=False)
    amount: Mapped[float] = mapped_column(DECIMAL(10, 2), nullable=False)  # 分担額
    
    # タイムスタンプ
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    
    # リレーション
    expense: Mapped["Expense"] = relationship("Expense", back_populates="expense_participations")
    member: Mapped["Member"] = relationship("Member", back_populates="expense_participations")


class Category(Base):
    """カテゴリテーブル（支出カテゴリ管理）"""
    __tablename__ = "categories"
    
    # 主キー（UUID）
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # カテゴリ情報
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(255), nullable=True)
    color: Mapped[str] = mapped_column(String(7), nullable=True)  # HEXカラーコード
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # タイムスタンプ
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)