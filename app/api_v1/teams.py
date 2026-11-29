from fastapi import APIRouter, HTTPException

from app.database import client as database
from app.schemas.teams import GetAllResponse, GetMembersResponse

router = APIRouter(
    prefix="/api/v1/teams",
    tags=["Teams"]
)

@router.get('/get-all', response_model=list[GetAllResponse])
async def get_all() -> list[GetAllResponse]:
    response = (
        database.table("teams")
        .select("*")
        .execute()
    )

    return [
        GetAllResponse(
            id=item["id"],
            title=item["title"]
        )
        for item in response.data
    ]

@router.get('/{id}/get-members', response_model=list[GetMembersResponse])
async def get_members(id: str) -> list[GetMembersResponse]:
    response = (
        database.table("team_members")
        .select("*")
        .eq("team_id", id)
        .execute()
    )

    members = []

    for member in response.data:
        response = (
            database.table("users")
            .select("*")
            .eq("id", member.get("user_id"))
            .execute()
        )

        if len(response.data) < 1:
            raise HTTPException(
                status_code=500
            )

        members.append(GetMembersResponse(
            id=response.data[0].get("id"),
            surname=response.data[0].get("surname"),
            name=response.data[0].get("name"),
            middle_name=response.data[0].get("middle_name")
        ))

    return members