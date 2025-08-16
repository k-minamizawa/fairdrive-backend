"""
全Pydanticスキーマ定義
API互換性を完全維持した1ファイル構成
"""
from pydantic import BaseModel, EmailStr, field_validator, Field, ConfigDict
from pydantic.alias_generators import to_camel
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


# === 基底クラス ===

class CamelCaseModel(BaseModel):
    """キャメルケース変換対応の基底モデル"""
    model_config = ConfigDict(
        alias_generator=to_camel,       # snake_case → camelCase
        from_attributes=True,           # SQLAlchemy対応
        populate_by_name=True,          # alias名・フィールド名両方受付
        validate_assignment=True,       # 代入時検証
        arbitrary_types_allowed=False,  # 型安全性確保
        str_strip_whitespace=True,      # 文字列前後空白除去
        use_aliases=True               # JSONシリアライゼーション時にエイリアス使用
    )

class SnakeCaseModel(BaseModel):
    """スネークケース保持の基底モデル（内部処理用）"""
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )


# === 認証関連スキーマ ===

class RegisterRequest(BaseModel):
    """ユーザー登録リクエスト（現行仕様準拠）"""
    email: EmailStr
    password: str
    displayName: Optional[str] = None
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError('パスワードは6文字以上である必要があります')
        return v


class LoginRequest(BaseModel):
    """ログインリクエスト（現行仕様準拠）"""
    email: EmailStr
    password: str


class RefreshTokenRequest(BaseModel):
    """トークンリフレッシュリクエスト（現行仕様準拠）"""
    refreshToken: str


class UserResponse(BaseModel):
    """ユーザー情報レスポンス（現行仕様準拠）"""
    id: str
    email: Optional[str] = None
    displayName: Optional[str] = None
    
    class Config:
        from_attributes = True


class AuthResponse(BaseModel):
    """認証レスポンス（現行仕様準拠）"""
    accessToken: str
    refreshToken: Optional[str] = None
    user: Optional[UserResponse] = None


class GuestAuthResponse(BaseModel):
    """ゲスト認証レスポンス（現行仕様準拠）"""
    accessToken: str
    tokenType: str = "bearer"
    isGuest: bool = True
    user: dict  # {"id": str, "email": str, "username": str, "isGuest": bool, "createdAt": str}


class UserDetailResponse(BaseModel):
    """ユーザー詳細レスポンス（現行仕様準拠）"""
    id: str
    email: Optional[str] = None
    displayName: Optional[str] = None
    pictureUrl: Optional[str] = None
    createdAt: datetime
    lastLoginAt: Optional[datetime] = None
    _count: Optional[dict] = None
    
    class Config:
        from_attributes = True


# === グループ関連スキーマ ===

class CreateGroupRequest(CamelCaseModel):
    """グループ作成リクエスト"""
    name: str
    fuel_efficiency: Optional[float] = None
    members: Optional[List[dict]] = None  # [{"name": "メンバー名"}]


class UpdateGroupRequest(CamelCaseModel):
    """グループ更新リクエスト"""
    name: Optional[str] = None
    fuel_efficiency: Optional[float] = None


class MemberResponse(CamelCaseModel):
    """メンバーレスポンス"""
    id: str
    group_id: str
    name: str
    user_id: Optional[str] = None
    joined_at: datetime
    user: Optional[dict] = None  # ユーザー情報（簡略版）


class GroupListResponse(CamelCaseModel):
    """グループ一覧用レスポンス（支出情報なし）"""
    model_config = ConfigDict(
        alias_generator=to_camel,
        from_attributes=True,
        populate_by_name=True,
        validate_assignment=True,
        extra='ignore'  # 追加フィールドを無視（forbidからignoreに変更）
    )
    
    id: str
    name: str
    share_id: str
    fuel_efficiency: Optional[float] = None
    owner_id: Optional[str] = None
    is_private: bool
    created_at: datetime
    updated_at: datetime
    members: Optional[List[MemberResponse]] = None
    owner: Optional[dict] = None  # オーナー情報（簡略版）
    _count: Optional[dict] = None  # カウント情報
    # expensesフィールドは意図的に除外
    
    def __init__(self, **data):
        # expensesフィールドが存在する場合は削除
        if 'expenses' in data:
            del data['expenses']
        super().__init__(**data)

class GroupResponse(CamelCaseModel):
    """グループレスポンス（現行仕様準拠）"""
    id: str
    name: str
    share_id: str
    fuel_efficiency: Optional[float] = None
    owner_id: Optional[str] = None
    is_private: bool
    created_at: datetime
    updated_at: datetime
    members: Optional[List[MemberResponse]] = None
    expenses: Optional[List["ExpenseResponse"]] = None  # 詳細では支出情報を含む
    owner: Optional[dict] = None  # オーナー情報（簡略版）
    _count: Optional[dict] = None  # カウント情報


class GroupDetailResponse(CamelCaseModel):
    """グループ詳細レスポンス（支出情報含む）"""
    id: str
    name: str
    share_id: str
    fuel_efficiency: Optional[float] = None
    owner_id: Optional[str] = None
    is_private: bool
    created_at: datetime
    updated_at: datetime
    members: Optional[List[MemberResponse]] = None
    expenses: Optional[List["ExpenseResponse"]] = None  # 詳細では支出情報を含む
    owner: Optional[dict] = None  # オーナー情報（簡略版）
    _count: Optional[dict] = None  # カウント情報


class PaginationInfo(CamelCaseModel):
    """ページネーション情報"""
    page: int
    page_size: int
    total: int
    total_pages: int

class PaginatedGroupResponse(CamelCaseModel):
    """ページネーション付きグループレスポンス（現行仕様準拠）"""
    groups: List[GroupListResponse]  # 一覧用スキーマを使用
    pagination: PaginationInfo


# === メンバー関連スキーマ ===

class AddMemberRequest(CamelCaseModel):
    """メンバー追加リクエスト"""
    name: str
    user_id: Optional[str] = None  # ゲストメンバーの場合はNone


# === 支出関連スキーマ ===

class CreateExpenseRequest(CamelCaseModel):
    """支出作成リクエスト（現行仕様準拠）"""
    payer_id: str
    amount: float
    description: str
    category: Optional[str] = None
    participant_ids: Optional[List[str]] = None
    paid_at: Optional[datetime] = None


class UpdateExpenseRequest(CamelCaseModel):
    """支出更新リクエスト"""
    amount: Optional[float] = None
    description: Optional[str] = None
    category: Optional[str] = None
    participant_ids: Optional[List[str]] = None
    paid_at: Optional[datetime] = None


class ExpenseParticipantResponse(CamelCaseModel):
    """支出参加者レスポンス"""
    id: str
    expense_id: str
    member_id: str
    amount: float
    created_at: datetime
    member: Optional[MemberResponse] = None


class ExpenseResponse(CamelCaseModel):
    """支出レスポンス（現行仕様準拠）"""
    id: str
    group_id: str
    payer_id: str
    amount: float
    description: str
    category: Optional[str] = None
    paid_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    payer: Optional[MemberResponse] = None
    expense_participations: Optional[List[ExpenseParticipantResponse]] = None


class PaginatedExpenseResponse(CamelCaseModel):
    """ページネーション付き支出レスポンス"""
    expenses: List[ExpenseResponse]
    pagination: PaginationInfo


# === カテゴリ関連スキーマ ===

class CategoryResponse(CamelCaseModel):
    """カテゴリレスポンス"""
    id: str
    name: str
    description: Optional[str] = None
    color: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CreateCategoryRequest(CamelCaseModel):
    """カテゴリ作成リクエスト"""
    name: str
    description: Optional[str] = None
    color: Optional[str] = None


class UpdateCategoryRequest(CamelCaseModel):
    """カテゴリ更新リクエスト"""
    name: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = None
    is_active: Optional[bool] = None


# === 清算関連スキーマ ===

class BalanceResponse(CamelCaseModel):
    """残高レスポンス"""
    member: MemberResponse
    balance: float  # プラスは受け取り、マイナスは支払い


class SettlementResponse(CamelCaseModel):
    """清算レスポンス"""
    from_member: MemberResponse
    to_member: MemberResponse
    amount: float


class SettlementCalculationResponse(CamelCaseModel):
    """清算計算レスポンス（現行仕様準拠）"""
    group_id: str
    balances: List[BalanceResponse]
    settlements: List[SettlementResponse]


# === エラーレスポンス（RFC 7807 Problem Details） ===

class ProblemDetails(BaseModel):
    """RFC 7807 Problem Details形式エラーレスポンス"""
    type: str
    title: str
    status: int
    detail: str
    instance: str
    errors: Optional[dict] = None


# === ヘルス・情報系スキーマ ===

class HealthResponse(BaseModel):
    """ヘルスチェックレスポンス"""
    status: str
    timestamp: str
    environment: str
    version: str


class ApiInfoResponse(BaseModel):
    """API情報レスポンス"""
    name: str
    version: str
    description: Optional[str] = None
    endpoints: dict
    status: Optional[str] = None


# === ガソリン価格関連（オプション） ===

class GasPriceResponse(BaseModel):
    """ガソリン価格レスポンス"""
    regular: Optional[float] = None
    premium: Optional[float] = None
    diesel: Optional[float] = None
    timestamp: datetime
    source: str