from fastapi import APIRouter, HTTPException

from app.database import client as database
from app.schemas.tournaments import GetAllResponse, GetMembersResponse

router = APIRouter(
    prefix="/api/v1/tournaments",
    tags=["Tournaments"]
)

@router.get('/get-all', response_model=list[GetAllResponse])
async def get_all() -> list[GetAllResponse]:
    response = (
        database.table("tournaments")
        .select("*")
        .execute()
    )

    return [
        GetAllResponse(
            id=item["id"],
            title=item["title"],
            when=item["when"]
        )
        for item in response.data
    ]

@router.get('/{id}/get-members', response_model=list[GetMembersResponse])
async def get_members(id: str) -> list[GetMembersResponse]:
    response = (
        database.table("tournament_members")
        .select("*")
        .eq("tournament_id", id)
        .execute()
    )

    members = []

    for member in response.data:
        response = (
            database.table("teams")
            .select("*")
            .eq("id", member.get("team_id"))
            .execute()
        )

        if len(response.data) < 1:
            raise HTTPException(
                status_code=500
            )

        members.append(GetMembersResponse(
            id=response.data[0].get("id"),
            title=response.data[0].get("title")
        ))

    return members