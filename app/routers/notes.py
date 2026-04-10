import logging
from typing import Annotated

from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy import select, insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.schemas import NoteCreate, NoteRead, NoteUpdate
from app.models import Note

router = APIRouter(prefix="/notes", tags=["notes"])
logger = logging.getLogger("app.routers.note")

DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=list[NoteRead])
async def get_notes(db: DbSession):
    try:
        note_stmt = select(Note)
        res = await db.execute(note_stmt)
        notes = res.scalars().all()
        logger.info("Notes listed count=%s", len(notes))
        return notes
    except Exception as e:
        raise HTTPException(
            detail=f"Произошла ошибка при получении данных, {str(e)}")


@router.get("/{note_id}", response_model=NoteRead)
async def get_note(note_id: int, db: DbSession):
    res = await db.execute(select(Note).where(Note.id == note_id))
    note = res.scalar_one_or_none()

    if note is None:
        logger.warning("Note not found note_id=%s", note_id)
        raise HTTPException(status_code=404, detail="Запись не найдена")

    logger.info("Note fetched note_id=%s", note_id)
    return note


@router.post("/", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
async def create_note(payload: NoteCreate, db: DbSession):
    add_note_stmt = insert(Note).values(**payload.model_dump()).returning(Note)
    try:
        res = await db.execute(add_note_stmt)
        await db.commit()
        note = res.scalar_one()
        logger.info("Note created note_id=%s title=%s", note.id, note.title)
        return note
    except Exception as e:
        raise HTTPException(
            detail=f"Произошла ошибка при добавлении, {str(e)}")


@router.patch("/{note_id}", response_model=NoteRead)
async def update_note(note_id: int, payload: NoteUpdate, db: DbSession):
    res = await db.execute(select(Note).where(Note.id == note_id))
    note = res.scalar_one_or_none()

    if note is None:
        logger.info("Note created note_id=%s title=%s", note.id, note.title)
        raise HTTPException(status_code=404, detail="Запись не найдена")

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(note, key, value)

    await db.commit()
    await db.refresh(note)

    logger.info("Note updated note_id=%s fields=%s",
                note.id, list(update_data.keys()))
    return note


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(note_id: int, db: DbSession):
    res = await db.execute(select(Note).where(Note.id == note_id))
    note = res.scalar_one_or_none()

    if note is None:
        logger.warning("Note delete failed: not found note_id=%s", note_id)
        raise HTTPException(status_code=404, detail="Запись не найдена")

    await db.delete(note)
    await db.commit()

    logger.warning("Note delete failed: not found note_id=%s", note_id)
