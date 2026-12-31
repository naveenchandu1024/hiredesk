from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from db.database import get_db
from db.Models import Project, Task, Milestone, User, CaseEvent
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

router = APIRouter(tags=["projects"])


class ProjectFilter(BaseModel):
    project: Optional[str] = Field(None, max_length=200)
    milestone: Optional[str] = Field(None, max_length=200)
    owner: Optional[str] = Field(None, max_length=128)
    status: Optional[str] = Field(None, max_length=50)


class ProjectSummary(BaseModel):
    id: int
    name: str
    description: Optional[str]
    owner_name: Optional[str]
    status: str
    created_at: str


class TaskSummary(BaseModel):
    id: int
    title: str
    assignee_name: Optional[str]
    status: str
    priority: str


@router.post("/filter", response_model=dict)
async def filter_projects(
    filter: ProjectFilter,
    db: Session = Depends(get_db),
):
    """Filter projects by project name, milestone, owner, and status."""
    query = db.query(Project)
    
    if filter.project:
        query = query.filter(Project.name.contains(filter.project))
    if filter.milestone:
        query = query.filter(Project.milestones.any(Milestone.name.contains(filter.milestone)))
    if filter.owner:
        query = query.filter(Project.owner_id.contains(filter.owner))
    if filter.status:
        query = query.filter(Project.status == filter.status)
    
    projects = query.distinct().all()
    
    project_summaries = []
    for project in projects:
        owner_name = project.owner_id
        if project.owner_id:
            owner_user = db.query(User).filter(User.username == project.owner_id).first()
            if owner_user:
                owner_name = owner_user.full_name or owner_user.username

        tasks = db.query(Task).filter(Task.project_id == project.id).all()
        task_summaries = []
        for task in tasks:
            assignee_name = None
            if task.assignee_id:
                assignee = db.query(User).filter(User.username == task.assignee_id).first()
                if assignee:
                    assignee_name = assignee.full_name or assignee.username
            task_summaries.append({
                "id": task.id,
                "title": task.title,
                "assignee_name": assignee_name,
                "status": task.status,
                "priority": task.priority,
            })

        project_summaries.append({
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "owner_name": owner_name,
            "status": project.status,
            "created_at": project.created_at.isoformat() if project.created_at else "",
            "tasks": task_summaries,
        })
    
    return {
        "projects": project_summaries,
        "total": len(project_summaries),
    }


@router.get("/{project_id}/tasks", response_model=List[TaskSummary])
async def get_project_tasks(
    project_id: int,
    db: Session = Depends(get_db),
):
    """Get all tasks for a specific project."""
    tasks = db.query(Task).filter(Task.project_id == project_id).all()
    
    task_summaries = []
    for task in tasks:
        assignee_name = None
        if task.assignee_id:
            assignee = db.query(User).filter(User.username == task.assignee_id).first()
            if assignee:
                assignee_name = assignee.full_name or assignee.username
        task_summaries.append({
            "id": task.id,
            "title": task.title,
            "assignee_name": assignee_name,
            "status": task.status,
            "priority": task.priority,
        })

    return task_summaries


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    owner_id: str = Field(..., min_length=1, max_length=128)
    status: str = Field("ACTIVE", max_length=30)


class MilestoneCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=500)
    target_date: Optional[str] = None
    status: str = Field("PENDING", max_length=30)


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    assignee_id: Optional[str] = Field(None, max_length=128)
    status: str = Field("TODO", max_length=30)
    priority: str = Field("medium", max_length=20)
    due_date: Optional[str] = None
    depends_on: Optional[int] = None
    parent_ticket_id: Optional[str] = None
    blocking_reason: Optional[str] = Field(None, max_length=500)


def _build_project_dict(project: Project, db: Session) -> dict:
    owner_name = project.owner_id
    owner_user = db.query(User).filter(User.username == project.owner_id).first()
    if owner_user:
        owner_name = owner_user.full_name or owner_user.username

    tasks = db.query(Task).filter(Task.project_id == project.id).all()
    task_list = []
    for t in tasks:
        assignee_name = t.assignee_id
        if t.assignee_id:
            au = db.query(User).filter(User.username == t.assignee_id).first()
            if au:
                assignee_name = au.full_name or au.username
        task_list.append({
            "id": t.id, "title": t.title, "description": t.description,
            "assignee_id": t.assignee_id, "assignee_name": assignee_name,
            "status": t.status, "priority": t.priority,
            "due_date": t.due_date.isoformat() if t.due_date else None,
            "depends_on": t.depends_on, "blocking_reason": t.blocking_reason,
            "parent_ticket_id": t.parent_ticket_id,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        })

    milestones = project.milestones
    ms_list = [{
        "id": m.id, "name": m.name, "description": m.description,
        "status": m.status,
        "target_date": m.target_date.isoformat() if m.target_date else None,
        "created_at": m.created_at.isoformat() if m.created_at else None,
    } for m in milestones]

    total_tasks = len(task_list)
    done_tasks = len([t for t in task_list if t["status"] in ("DONE", "COMPLETED")])
    progress = round((done_tasks / total_tasks * 100) if total_tasks else 0)

    return {
        "id": project.id, "name": project.name, "description": project.description,
        "owner_id": project.owner_id, "owner_name": owner_name,
        "status": project.status,
        "created_at": project.created_at.isoformat() if project.created_at else "",
        "updated_at": project.updated_at.isoformat() if project.updated_at else "",
        "tasks": task_list, "milestones": ms_list,
        "task_count": total_tasks, "done_count": done_tasks, "progress": progress,
        "overdue_tasks": len([t for t in task_list if t["due_date"] and t["due_date"] < datetime.utcnow().isoformat() and t["status"] not in ("DONE", "COMPLETED")]),
    }


@router.get("/")
async def list_projects(
    status: Optional[str] = Query(None),
    owner_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List all projects with full detail including tasks and milestones."""
    query = db.query(Project)
    if status:
        query = query.filter(Project.status == status)
    if owner_id:
        query = query.filter(Project.owner_id == owner_id)
    projects = query.order_by(Project.created_at.desc()).all()
    return [_build_project_dict(p, db) for p in projects]


@router.post("/")
async def create_project(body: ProjectCreate, db: Session = Depends(get_db)):
    """Create a new project."""
    p = Project(
        name=body.name, description=body.description,
        owner_id=body.owner_id, status=body.status,
        created_at=datetime.utcnow(), updated_at=datetime.utcnow(),
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return _build_project_dict(p, db)


@router.get("/{project_id}")
async def get_project(project_id: int, db: Session = Depends(get_db)):
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    return _build_project_dict(p, db)


@router.patch("/{project_id}")
async def update_project(project_id: int, body: dict, db: Session = Depends(get_db)):
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    for field in ("name", "description", "status"):
        if field in body:
            setattr(p, field, body[field])
    p.updated_at = datetime.utcnow()
    db.commit()
    return _build_project_dict(p, db)


@router.delete("/{project_id}")
async def delete_project(project_id: int, db: Session = Depends(get_db)):
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(p)
    db.commit()
    return {"message": f"Project {project_id} deleted"}


@router.post("/{project_id}/milestones")
async def add_milestone(project_id: int, body: MilestoneCreate, db: Session = Depends(get_db)):
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    target = None
    if body.target_date:
        try:
            target = datetime.fromisoformat(body.target_date)
        except ValueError:
            pass
    m = Milestone(
        project_id=project_id, name=body.name, description=body.description,
        status=body.status, target_date=target, created_at=datetime.utcnow(),
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"id": m.id, "name": m.name, "status": m.status,
            "target_date": m.target_date.isoformat() if m.target_date else None}


@router.patch("/{project_id}/milestones/{milestone_id}")
async def update_milestone(project_id: int, milestone_id: int, body: dict, db: Session = Depends(get_db)):
    m = db.query(Milestone).filter(Milestone.id == milestone_id, Milestone.project_id == project_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Milestone not found")
    for field in ("name", "description", "status", "target_date"):
        if field in body:
            setattr(m, field, body[field])
    db.commit()
    return {"id": m.id, "name": m.name, "status": m.status}


@router.post("/{project_id}/tasks")
async def add_task(project_id: int, body: TaskCreate, db: Session = Depends(get_db)):
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    due = None
    if body.due_date:
        try:
            due = datetime.fromisoformat(body.due_date)
        except ValueError:
            pass
    t = Task(
        project_id=project_id, title=body.title, description=body.description,
        assignee_id=body.assignee_id, status=body.status, priority=body.priority,
        due_date=due, depends_on=body.depends_on, parent_ticket_id=body.parent_ticket_id,
        blocking_reason=body.blocking_reason, created_at=datetime.utcnow(),
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"id": t.id, "title": t.title, "status": t.status, "priority": t.priority}


@router.patch("/tasks/{task_id}")
async def update_task(task_id: int, body: dict, db: Session = Depends(get_db)):
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Task not found")
    for field in ("title", "description", "status", "priority", "assignee_id", "blocking_reason"):
        if field in body:
            setattr(t, field, body[field])
    if "due_date" in body and body["due_date"]:
        try:
            t.due_date = datetime.fromisoformat(body["due_date"])
        except ValueError:
            pass
    db.commit()
    return {"id": t.id, "title": t.title, "status": t.status}


@router.delete("/tasks/{task_id}")
async def delete_task(task_id: int, db: Session = Depends(get_db)):
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(t)
    db.commit()
    return {"message": f"Task {task_id} deleted"}