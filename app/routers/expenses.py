"""
支出管理API Router
APIRouterを使用した支出関連エンドポイントの分離
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from ..database import get_db
from ..schemas import (
    CreateExpenseRequest, UpdateExpenseRequest, ExpenseResponse, 
    PaginatedExpenseResponse
)
from .. import crud
from ..dependencies import get_current_user_dependency
from ..exceptions import ProblemDetailException

router = APIRouter(
    tags=["expenses"],
    responses={404: {"description": "Not found"}},
)

# === 支出管理API ===

@router.post("/groups/{group_id}/expenses", response_model=ExpenseResponse)
async def create_expense(
    group_id: str,
    expense_data: CreateExpenseRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """支出作成"""
    print(f"[SUCCESS] 支出作成API呼び出し成功!")
    print(f"   group_id: {group_id}")
    print(f"   expense_data: {expense_data}")
    
    try:
        # グループの存在確認
        group = crud.get_group_by_id(db, group_id)
        if not group:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたグループが見つかりません",
                title="Not Found"
            )
        
        # 支払者の存在確認
        payer = crud.get_member_by_id(db, expense_data.payer_id)
        if not payer or payer.group_id != group_id:
            raise ProblemDetailException(
                status_code=404,
                detail="指定された支払者が見つかりません",
                title="Not Found"
            )
        
        # 参加者の存在確認
        if expense_data.participant_ids:
            for participant_id in expense_data.participant_ids:
                participant = crud.get_member_by_id(db, participant_id)
                if not participant or participant.group_id != group_id:
                    raise ProblemDetailException(
                        status_code=404,
                        detail=f"参加者ID {participant_id} が見つかりません",
                        title="Not Found"
                    )
        
        expense = crud.create_expense(db, group_id, expense_data)
        print(f"[SUCCESS] 支出作成成功: {expense.id}")
        return expense
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"支出の作成に失敗しました: {str(e)}",
            title="Internal Server Error"
        )


@router.get("/groups/{group_id}/expenses", response_model=PaginatedExpenseResponse)
async def get_group_expenses(
    group_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """グループの支出一覧取得"""
    try:
        # グループの存在確認
        group = crud.get_group_by_id(db, group_id)
        if not group:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたグループが見つかりません",
                title="Not Found"
            )
        
        expenses, pagination = crud.get_expenses_by_group_paginated(db, group_id, page, page_size)
        
        return PaginatedExpenseResponse(
            expenses=expenses,
            pagination=pagination
        )
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"支出一覧の取得に失敗しました: {str(e)}",
            title="Internal Server Error"
        )


@router.get("/expenses/{expense_id}", response_model=ExpenseResponse)
async def get_expense(
    expense_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """支出詳細取得"""
    try:
        expense = crud.get_expense_by_id(db, expense_id)
        if not expense:
            raise ProblemDetailException(
                status_code=404,
                detail="指定された支出が見つかりません",
                title="Not Found"
            )
        
        return expense
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"支出の取得に失敗しました: {str(e)}",
            title="Internal Server Error"
        )


@router.put("/expenses/{expense_id}", response_model=ExpenseResponse)
async def update_expense(
    expense_id: str,
    expense_data: UpdateExpenseRequest,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """支出更新"""
    try:
        # 支出の存在確認
        existing_expense = crud.get_expense_by_id(db, expense_id)
        if not existing_expense:
            raise ProblemDetailException(
                status_code=404,
                detail="指定された支出が見つかりません",
                title="Not Found"
            )
        
        # 参加者の存在確認
        if expense_data.participant_ids:
            for participant_id in expense_data.participant_ids:
                participant = crud.get_member_by_id(db, participant_id)
                if not participant or participant.group_id != existing_expense.group_id:
                    raise ProblemDetailException(
                        status_code=404,
                        detail=f"参加者ID {participant_id} が見つかりません",
                        title="Not Found"
                    )
        
        expense = crud.update_expense(db, expense_id, expense_data)
        return expense
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"支出の更新に失敗しました: {str(e)}",
            title="Internal Server Error"
        )


@router.delete("/expenses/{expense_id}")
async def delete_expense(
    expense_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """支出削除"""
    try:
        # 支出の存在確認
        existing_expense = crud.get_expense_by_id(db, expense_id)
        if not existing_expense:
            raise ProblemDetailException(
                status_code=404,
                detail="指定された支出が見つかりません",
                title="Not Found"
            )
        
        success = crud.delete_expense(db, expense_id)
        
        if not success:
            raise ProblemDetailException(
                status_code=500,
                detail="支出の削除に失敗しました",
                title="Internal Server Error"
            )
        
        return {"message": "支出が正常に削除されました"}
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"支出の削除に失敗しました: {str(e)}",
            title="Internal Server Error"
        )