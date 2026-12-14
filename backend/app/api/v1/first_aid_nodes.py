from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.core.database import get_db
from app.models.first_aid_node import FirstAidNode
from app.schemas.first_aid_node import FirstAidNodeResponse, FirstAidNodeListResponse

router = APIRouter()


@router.get("", response_model=FirstAidNodeListResponse)
async def list_first_aid_nodes(
    node_type: Optional[str] = Query(None),
    is_active: bool = Query(True),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    stmt = select(FirstAidNode).where(FirstAidNode.is_active == is_active)
    if node_type:
        stmt = stmt.where(FirstAidNode.node_type == node_type)
    stmt = stmt.limit(limit).offset(offset)

    result = await db.execute(stmt)
    nodes = result.scalars().all()

    count_stmt = select(func.count()).select_from(FirstAidNode).where(FirstAidNode.is_active == is_active)
    if node_type:
        count_stmt = count_stmt.where(FirstAidNode.node_type == node_type)
    total = (await db.execute(count_stmt)).scalar() or 0

    return FirstAidNodeListResponse(
        first_aid_nodes=[FirstAidNodeResponse.model_validate(n) for n in nodes],
        total=total
    )


@router.get("/{node_id}", response_model=FirstAidNodeResponse)
async def get_first_aid_node(node_id: UUID, db: AsyncSession = Depends(get_db)):
    node = await db.get(FirstAidNode, node_id)
    if not node:
        raise HTTPException(status_code=404, detail="First aid node not found")
    return FirstAidNodeResponse.model_validate(node)