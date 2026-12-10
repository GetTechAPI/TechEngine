"""Hardware standard endpoints (§6.9). List + detail; standards are unscored."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Query
from sqlalchemy import func
from sqlmodel import select
from sqlmodel.sql.expression import SelectOfScalar

from app.dependencies import PaginationDep, SessionDep
from app.errors import APIError, not_found
from app.models.standard import Standard
from app.routers.utils import build_ref_page
from app.schemas.common import Page, ResourceRef
from app.schemas.serializers import resource_ref, standard_read
from app.schemas.standard import StandardRead

router = APIRouter(prefix="/standards", tags=["standards"])

_SORT_FIELDS: dict[str, Any] = {
    "name": Standard.name,
    "kind": Standard.kind,
}


def _apply_sort(stmt: SelectOfScalar[Any], sort: str | None) -> SelectOfScalar[Any]:
    if not sort:
        return stmt.order_by(Standard.name, Standard.slug)
    descending = sort.startswith("-")
    field = sort[1:] if descending else sort
    column = _SORT_FIELDS.get(field)
    if column is None:
        raise APIError(400, "INVALID_REQUEST", f"Cannot sort by '{field}'")
    # The slug breaks ties, so entries of one kind keep a stable order.
    return stmt.order_by(column.desc() if descending else column.asc(), Standard.slug)


@router.get("", summary="List standards")
def list_standards(
    session: SessionDep,
    pagination: PaginationDep,
    kind: Annotated[str | None, Query()] = None,
    sort: Annotated[str | None, Query()] = None,
) -> Page[ResourceRef]:
    count_stmt = select(func.count()).select_from(Standard)
    list_stmt = select(Standard)
    if kind is not None:
        count_stmt = count_stmt.where(Standard.kind == kind)
        list_stmt = list_stmt.where(Standard.kind == kind)

    count = session.exec(count_stmt).one()
    list_stmt = _apply_sort(list_stmt, sort).offset(pagination.offset).limit(pagination.limit)
    rows = session.exec(list_stmt).all()

    refs = [resource_ref("standards", row.slug, row.name) for row in rows]
    applied = {k: v for k, v in (("kind", kind), ("sort", sort)) if v}
    return build_ref_page(
        refs, count=count, path="/v1/standards", pagination=pagination, filters=applied
    )


@router.get("/{slug}", summary="Get a standard")
def get_standard(slug: str, session: SessionDep) -> StandardRead:
    standard = session.exec(select(Standard).where(Standard.slug == slug)).first()
    if standard is None:
        raise not_found("Standard", slug)
    return standard_read(standard)
