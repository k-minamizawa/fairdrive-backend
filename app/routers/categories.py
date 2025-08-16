"""
カテゴリ管理API Router
APIRouterを使用したカテゴリ関連エンドポイントの分離
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from ..database import get_db
from ..schemas import CategoryResponse, CreateCategoryRequest, UpdateCategoryRequest
from .. import crud
from ..dependencies import get_current_user_dependency
from ..exceptions import ProblemDetailException

router = APIRouter(
    tags=["categories"],
    responses={404: {"description": "Not found"}},
)

# === カテゴリ管理API ===

@router.get("/categories")
async def get_categories(
    is_active: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """カテゴリ一覧取得"""
    try:
        categories = crud.get_categories(db, is_active)
        return {"categories": categories}
        
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"カテゴリ一覧の取得に失敗しました: {str(e)}",
            title="Internal Server Error"
        )


@router.post("/categories", response_model=CategoryResponse)
async def create_category(
    category_data: CreateCategoryRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """カテゴリ作成"""
    try:
        category = crud.create_category(db, category_data)
        return category
        
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"カテゴリの作成に失敗しました: {str(e)}",
            title="Internal Server Error"
        )


@router.put("/categories/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: str,
    category_data: UpdateCategoryRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """カテゴリ更新"""
    try:
        # カテゴリの存在確認
        existing_category = crud.get_category_by_id(db, category_id)
        if not existing_category:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたカテゴリが見つかりません",
                title="Not Found"
            )
        
        category = crud.update_category(db, category_id, category_data)
        return category
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"カテゴリの更新に失敗しました: {str(e)}",
            title="Internal Server Error"
        )


@router.delete("/categories/{category_id}")
async def delete_category(
    category_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """カテゴリ削除"""
    try:
        # カテゴリの存在確認
        existing_category = crud.get_category_by_id(db, category_id)
        if not existing_category:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたカテゴリが見つかりません",
                title="Not Found"
            )
        
        success = crud.delete_category(db, category_id)
        
        if not success:
            raise ProblemDetailException(
                status_code=500,
                detail="カテゴリの削除に失敗しました",
                title="Internal Server Error"
            )
        
        return {"message": "カテゴリが正常に削除されました"}
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"カテゴリの削除に失敗しました: {str(e)}",
            title="Internal Server Error"
        )