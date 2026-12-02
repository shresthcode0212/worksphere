from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from worksphere.db.dependencies import get_db
from worksphere.models.organization_membership import OrganizationMembership
from worksphere.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from worksphere.security.dependencies import (
    get_active_organization_membership,
)
from worksphere.services.tasks import (
    create_task,
    delete_task,
    get_task,
    list_project_tasks,
    update_task,
)

router = APIRouter(prefix="/projects", tags=["Tasks"])


@router.post(
    "/{project_id}/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task_endpoint(
    project_id: UUID,
    data: TaskCreate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    try:
        task = create_task(db, project_id, data, membership)

        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        return task

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/{project_id}/tasks",
    response_model=list[TaskResponse],
)
def list_project_tasks_endpoint(
    project_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    try:
        tasks = list_project_tasks(db, project_id, membership)

        if tasks is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )

        return tasks

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.get(
    "/tasks/{task_id}",
    response_model=TaskResponse,
)
def get_task_endpoint(
    task_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    task = get_task(db, task_id, membership)

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found.",
        )

    return task


@router.patch(
    "/tasks/{task_id}",
    response_model=TaskResponse,
)
def update_task_endpoint(
    task_id: UUID,
    data: TaskUpdate,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    try:
        task = update_task(db, task_id, data, membership)

        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found.",
            )

        return task

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_task_endpoint(
    task_id: UUID,
    db: Session = Depends(get_db),
    membership: OrganizationMembership = Depends(get_active_organization_membership),
):
    try:
        result = delete_task(db, task_id, membership)

        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found.",
            )

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
