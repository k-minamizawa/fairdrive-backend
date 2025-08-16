"""
FastAPI メインアプリケーション
シンプルな構成でルーティングも含めて1ファイルで管理
"""
import os
from datetime import datetime
from fastapi import FastAPI, Request, Depends, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Optional
from sqlalchemy.orm import Session

from .config import settings
from .database import create_tables, get_db
from .guest_auth import validate_guest_session
# Forward referenceを解決するためにスキーマをすべてインポート
from . import schemas

# 必要なスキーマをインポート
from .schemas import (
    CreateGroupRequest, UpdateGroupRequest, GroupResponse, GroupListResponse, GroupDetailResponse, PaginatedGroupResponse, 
    AddMemberRequest, PaginationInfo, CreateExpenseRequest, UpdateExpenseRequest,
    ExpenseResponse, PaginatedExpenseResponse, CategoryResponse, CreateCategoryRequest,
    UpdateCategoryRequest, SettlementCalculationResponse
)

# モデルリビルドでForward referenceを解決
schemas.GroupResponse.model_rebuild()
schemas.GroupDetailResponse.model_rebuild()
from . import crud
from .dependencies import get_current_user_dependency
from .exceptions import ProblemDetailException, problem_detail_exception_handler


# FastAPIアプリケーション作成
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    description="FairDrive Simple API - 割り勘管理アプリケーション"
)

# === 例外ハンドラー登録 ===
app.add_exception_handler(ProblemDetailException, problem_detail_exception_handler)

# === ルーター統合 ===
from .routers import expenses, categories, settlements

# === APIRouter統合 ===
app.include_router(expenses.router, prefix="/api")
app.include_router(categories.router, prefix="/api")
app.include_router(settlements.router, prefix="/api")

# CORS設定（現行と同じ）
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_CREDENTIALS,
    allow_methods=["*"],
    allow_headers=["*"],
)


# === 基本エンドポイント ===

@app.get("/")
async def root():
    """API基本情報（現行仕様準拠）"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "FairDrive Simple API",
        "endpoints": {
            "auth": "/api/auth",
            "groups": "/api/groups",
            "gas": "/api/gas-prices"
        },
        "status": "running"
    }


@app.get("/api")
async def api_info():
    """API情報（現行仕様準拠）"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "endpoints": {
            "auth": "/api/auth",
            "groups": "/api/groups", 
            "gas": "/api/gas-prices"
        }
    }


@app.get("/health")
async def health_check():
    """ヘルスチェック（現行仕様準拠）"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "environment": settings.ENV,
        "version": settings.APP_VERSION
    }




# === 起動時処理 ===

@app.on_event("startup")
async def startup_event():
    """起動時処理"""
    print(f"=== {settings.APP_NAME} Starting ===")
    print(f"Environment: {settings.ENV}")
    print(f"Debug Mode: {settings.DEBUG}")
    
    # データベース接続テストはスキップ（フェーズ1では接続なしでテスト）
    print("Database initialization skipped (Phase 1 testing)")


# === APIエンドポイント（フェーズ2以降で実装） ===

# 認証API
@app.post("/api/auth/register")
async def register():
    """ユーザー登録（フェーズ6で実装予定）"""
    raise ProblemDetailException(
        status_code=501,
        detail="完全認証機能はフェーズ6で実装予定です",
        title="Not Implemented"
    )

@app.post("/api/auth/login")
async def login():
    """ログイン（フェーズ6で実装予定）"""
    raise ProblemDetailException(
        status_code=501,
        detail="完全認証機能はフェーズ6で実装予定です", 
        title="Not Implemented"
    )

@app.post("/api/auth/guest")
async def guest_login():
    """ゲストログイン"""
    from .guest_auth import create_guest_session
    
    # ゲストセッション作成
    session = create_guest_session()
    
    return {
        "accessToken": session["session_token"],
        "tokenType": "bearer",
        "isGuest": True,
        "user": {
            "id": session["guest_id"],
            "email": session["email"],
            "username": "ゲストユーザー",
            "isGuest": True,
            "createdAt": session["created_at"].isoformat() + "Z"
        }
    }

@app.get("/api/auth/me")
async def get_current_user(authorization: Optional[str] = Header(None)):
    """現在のユーザー情報取得（ゲストセッション対応）"""
    if not authorization:
        raise ProblemDetailException(
            status_code=401,
            detail="認証トークンが必要です",
            title="Unauthorized"
        )
    
    # Bearer トークン抽出
    if not authorization.startswith("Bearer "):
        raise ProblemDetailException(
            status_code=401,
            detail="無効な認証形式です",
            title="Unauthorized"
        )
    
    token = authorization.replace("Bearer ", "")
    user = validate_guest_session(token)
    
    if not user:
        raise ProblemDetailException(
            status_code=401,
            detail="無効または期限切れのトークンです",
            title="Unauthorized"
        )
    
    return {
        "id": user["id"],
        "email": user["email"],
        "username": "ゲストユーザー",
        "isGuest": user["is_guest"]
    }






# === グループAPI ===

@app.get("/api/groups", response_model=PaginatedGroupResponse)
async def get_groups(
    page: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=100),
    sort: str = Query("createdAt"),
    order: str = Query("desc"),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """グループ一覧取得（ページネーション付き）"""
    try:
        # ゲストユーザーの場合は全ての公開グループ、認証ユーザーの場合は関連グループのみ
        user_id = None if current_user.get("is_guest", False) else current_user.get("id")
        
        groups, pagination = crud.get_groups_paginated(
            db=db,
            user_id=user_id,
            page=page,
            page_size=pageSize
        )
        
        return PaginatedGroupResponse(
            groups=groups,
            pagination=pagination
        )
        
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"グループ一覧の取得に失敗しました: {str(e)}",
            title="Internal Server Error"
        )

@app.post("/api/groups", response_model=GroupResponse)
async def create_group(
    group_data: CreateGroupRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """グループ作成"""
    try:
        # ゲストユーザーの場合はownerIdをNoneに
        owner_id = None if current_user.get("is_guest", False) else current_user.get("id")
        
        # 共有ID生成
        share_id = crud.generate_share_id(db)
        
        group = crud.create_group(
            db=db,
            group_data=group_data,
            owner_id=owner_id,
            share_id=share_id
        )
        
        return group
        
    except ValueError as e:
        raise ProblemDetailException(
            status_code=400,
            detail=str(e),
            title="Bad Request"
        )
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"グループの作成に失敗しました: {str(e)}",
            title="Internal Server Error"
        )

@app.get("/api/groups/{group_id}", response_model=GroupDetailResponse)
async def get_group(
    group_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """グループ詳細取得"""
    try:
        group = crud.get_group_with_expenses(db, group_id)
        
        if not group:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたグループが見つかりません",
                title="Not Found"
            )
        
        return group
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"グループの取得に失敗しました: {str(e)}",
            title="Internal Server Error"
        )

@app.get("/api/groups/share/{share_id}", response_model=GroupResponse)
async def get_group_by_share_id(
    share_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """共有IDでグループ取得"""
    try:
        group = crud.get_group_by_share_id(db, share_id)
        
        if not group:
            raise ProblemDetailException(
                status_code=404,
                detail="指定された共有IDのグループが見つかりません",
                title="Not Found"
            )
        
        return group
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"グループの取得に失敗しました: {str(e)}",
            title="Internal Server Error"
        )

@app.put("/api/groups/{group_id}", response_model=GroupResponse)
async def update_group(
    group_id: str,
    group_data: UpdateGroupRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """グループ更新"""
    try:
        # グループの存在確認
        existing_group = crud.get_group_by_id(db, group_id)
        if not existing_group:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたグループが見つかりません",
                title="Not Found"
            )
        
        # 権限確認（オーナーまたはゲスト）
        if not current_user.get("is_guest", False) and existing_group.owner_id != current_user.get("id"):
            raise ProblemDetailException(
                status_code=403,
                detail="グループを更新する権限がありません",
                title="Forbidden"
            )
        
        group = crud.update_group(
            db=db,
            group_id=group_id,
            name=group_data.name,
            fuel_efficiency=group_data.fuelEfficiency
        )
        
        return group
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"グループの更新に失敗しました: {str(e)}",
            title="Internal Server Error"
        )

@app.delete("/api/groups/{group_id}")
async def delete_group(
    group_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """グループ削除"""
    try:
        # グループの存在確認
        existing_group = crud.get_group_by_id(db, group_id)
        if not existing_group:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたグループが見つかりません",
                title="Not Found"
            )
        
        # 権限確認（オーナーまたはゲスト）
        if not current_user.get("is_guest", False) and existing_group.owner_id != current_user.get("id"):
            raise ProblemDetailException(
                status_code=403,
                detail="グループを削除する権限がありません",
                title="Forbidden"
            )
        
        success = crud.delete_group(db, group_id)
        
        if not success:
            raise ProblemDetailException(
                status_code=500,
                detail="グループの削除に失敗しました",
                title="Internal Server Error"
            )
        
        return {"message": "グループが正常に削除されました"}
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"グループの削除に失敗しました: {str(e)}",
            title="Internal Server Error"
        )


# === メンバー管理API ===

@app.get("/api/groups/{group_id}/members")
async def get_group_members(
    group_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """グループのメンバー一覧取得"""
    try:
        # グループの存在確認
        group = crud.get_group_by_id(db, group_id)
        if not group:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたグループが見つかりません",
                title="Not Found"
            )
        
        members = crud.get_members_by_group(db, group_id)
        return {"members": members}
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"メンバー一覧の取得に失敗しました: {str(e)}",
            title="Internal Server Error"
        )

@app.post("/api/groups/{group_id}/members")
async def add_group_member(
    group_id: str,
    member_data: AddMemberRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """グループにメンバー追加"""
    try:
        # グループの存在確認
        group = crud.get_group_by_id(db, group_id)
        if not group:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたグループが見つかりません",
                title="Not Found"
            )
        
        # ゲストの場合はuserIdをNoneに
        user_id = None if current_user.get("is_guest", False) else member_data.userId
        
        member = crud.create_member(
            db=db,
            group_id=group_id,
            name=member_data.name,
            user_id=user_id
        )
        
        return member
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"メンバーの追加に失敗しました: {str(e)}",
            title="Internal Server Error"
        )

@app.delete("/api/groups/{group_id}/members/{member_id}")
async def remove_group_member(
    group_id: str,
    member_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """グループからメンバー削除"""
    try:
        # グループの存在確認
        group = crud.get_group_by_id(db, group_id)
        if not group:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたグループが見つかりません",
                title="Not Found"
            )
        
        # メンバーの存在確認
        member = crud.get_member_by_id(db, member_id)
        if not member or member.group_id != group_id:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたメンバーが見つかりません",
                title="Not Found"
            )
        
        success = crud.delete_member(db, member_id)
        
        if not success:
            raise ProblemDetailException(
                status_code=500,
                detail="メンバーの削除に失敗しました",
                title="Internal Server Error"
            )
        
        return {"message": "メンバーが正常に削除されました"}
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"メンバーの削除に失敗しました: {str(e)}",
            title="Internal Server Error"
        )



# === 開発サーバー起動 ===

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )