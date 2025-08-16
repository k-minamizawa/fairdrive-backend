"""
清算管理API Router
APIRouterを使用した清算関連エンドポイントの分離
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import SettlementCalculationResponse
from .. import crud
from ..dependencies import get_current_user_dependency
from ..exceptions import ProblemDetailException

router = APIRouter(
    tags=["settlements"],
    responses={404: {"description": "Not found"}},
)

# === 清算計算API ===

@router.get("/groups/{group_id}/settlement", response_model=SettlementCalculationResponse)
async def get_group_settlements(
    group_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """グループの清算計算"""
    try:
        # グループの存在確認
        group = crud.get_group_by_id(db, group_id)
        if not group:
            raise ProblemDetailException(
                status_code=404,
                detail="指定されたグループが見つかりません",
                title="Not Found"
            )
        
        settlement_data = crud.calculate_settlement(db, group_id)
        return settlement_data
        
    except ProblemDetailException:
        raise
    except Exception as e:
        raise ProblemDetailException(
            status_code=500,
            detail=f"清算計算に失敗しました: {str(e)}",
            title="Internal Server Error"
        )