"""Template CRUD endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.auth import require_api_key
from app.db import DbSession
from app.models import Template
from app.schemas import TemplateCreate, TemplateRead

router = APIRouter(
    prefix="/templates",
    tags=["templates"],
    dependencies=[Depends(require_api_key)],
)


@router.post("", response_model=TemplateRead, status_code=status.HTTP_201_CREATED)
def create_template(payload: TemplateCreate, db: DbSession) -> Template:
    """Create a template; rejects duplicate names with 409."""
    if db.scalar(select(Template).where(Template.name == payload.name)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Template '{payload.name}' already exists",
        )
    template = Template(
        name=payload.name,
        channel=payload.channel.value,
        subject=payload.subject,
        body=payload.body,
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


@router.get("", response_model=list[TemplateRead])
def list_templates(db: DbSession) -> list[Template]:
    """Return all templates ordered by name."""
    return list(db.scalars(select(Template).order_by(Template.name)).all())


@router.get("/{template_id}", response_model=TemplateRead)
def get_template(template_id: int, db: DbSession) -> Template:
    """Fetch a template by id; 404 when absent."""
    template = db.get(Template, template_id)
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    return template
