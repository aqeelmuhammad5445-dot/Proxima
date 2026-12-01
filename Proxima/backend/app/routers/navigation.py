from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user
from app.models import ProfileSelection
from app.supabase import supabase_request

router = APIRouter(prefix="/api")


@router.get("/boards")
async def get_boards() -> list[dict[str, Any]]:
    return await supabase_request("GET", "boards", params={"select": "id,name", "order": "name"})


@router.get("/classes")
async def get_classes(board_id: int) -> list[dict[str, Any]]:
    return await supabase_request(
        "GET", "classes", params={"select": "id,board_id,name", "board_id": f"eq.{board_id}", "order": "name"}
    )


@router.get("/groups")
async def get_groups(class_id: int) -> list[dict[str, Any]]:
    links = await supabase_request(
        "GET",
        "group_subjects",
        params={"select": "group_id,subjects!inner(class_id)", "subjects.class_id": f"eq.{class_id}"},
    )
    group_ids = sorted({row["group_id"] for row in links})
    if not group_ids:
        return []
    return await supabase_request(
        "GET",
        "groups",
        params={"select": "id,name", "id": "in.(" + ",".join(map(str, group_ids)) + ")", "order": "name"},
    )


@router.get("/subjects")
async def get_subjects(class_id: int, group_id: int | None = None) -> list[dict[str, Any]]:
    subjects = await supabase_request(
        "GET",
        "subjects",
        params={"select": "id,name", "class_id": f"eq.{class_id}", "order": "name"},
    )
    links_params = {
        "select": "subject_id,is_compulsory,subjects!inner(class_id)",
        "subjects.class_id": f"eq.{class_id}",
    }
    if group_id is not None:
        links_params["group_id"] = f"eq.{group_id}"
    links = await supabase_request("GET", "group_subjects", params=links_params)
    link_by_subject: dict[int, bool] = {}
    for link in links:
        subject_id = int(link["subject_id"])
        link_by_subject[subject_id] = link_by_subject.get(subject_id, False) or bool(link["is_compulsory"])
    if group_id is not None:
        subjects = [subject for subject in subjects if int(subject["id"]) in link_by_subject]
    return [
        {"id": subject["id"], "name": subject["name"], "is_compulsory": link_by_subject.get(int(subject["id"]), False)}
        for subject in subjects
    ]


@router.get("/chapters")
async def get_chapters(subject_id: int) -> list[dict[str, Any]]:
    return await supabase_request(
        "GET",
        "chapters",
        params={"select": "id,number,title", "subject_id": f"eq.{subject_id}", "order": "number"},
    )


@router.get("/topics")
async def get_topics(chapter_id: int) -> list[dict[str, Any]]:
    return await supabase_request(
        "GET",
        "topics",
        params={"select": "id,number,section,title", "chapter_id": f"eq.{chapter_id}", "order": "position"},
    )


@router.get("/profile")
async def get_profile(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    profiles = await supabase_request(
        "GET",
        "user_profiles",
        params={"select": "board_id,class_id,group_id", "user_id": f"eq.{user['id']}", "limit": "1"},
    )
    if not profiles:
        raise HTTPException(status_code=404, detail="Student profile has not been created yet.")
    return profiles[0]


@router.put("/profile")
async def put_profile(
    selection: ProfileSelection,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    classes = await supabase_request(
        "GET",
        "classes",
        params={
            "select": "id,board_id",
            "id": f"eq.{selection.class_id}",
            "board_id": f"eq.{selection.board_id}",
            "limit": "1",
        },
    )
    if not classes:
        raise HTTPException(status_code=400, detail="The selected class does not belong to that board.")
    links = await supabase_request(
        "GET",
        "group_subjects",
        params={
            "select": "group_id,subjects!inner(class_id)",
            "subjects.class_id": f"eq.{selection.class_id}",
        },
    )
    group_ids = {row["group_id"] for row in links}
    if group_ids and selection.group_id is None:
        raise HTTPException(status_code=400, detail="A group is required for the selected class.")
    if not group_ids and selection.group_id is not None:
        raise HTTPException(status_code=400, detail="The selected class does not have groups.")
    if selection.group_id is not None and selection.group_id not in group_ids:
        raise HTTPException(status_code=400, detail="The selected group is not available for that class.")
    rows = await supabase_request(
        "POST",
        "user_profiles",
        params={"on_conflict": "user_id"},
        body={
            "user_id": user["id"],
            "board_id": selection.board_id,
            "class_id": selection.class_id,
            "group_id": selection.group_id,
        },
        prefer="resolution=merge-duplicates,return=representation",
    )
    return {key: rows[0][key] for key in ("board_id", "class_id", "group_id")}
