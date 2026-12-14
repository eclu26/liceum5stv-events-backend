from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database import client as database
from app.schemas.tournaments import *
from app.api_v1.funcs.user import is_admin

router = APIRouter(
    prefix="/api/v1/tournaments",
    tags=["Tournaments"]
)

security = HTTPBearer()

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

@router.post('/create', response_model=CreateResponse)
async def create(credentials: Annotated[HTTPAuthorizationCredentials, 
                                        Depends(security)], data: CreateRequest) -> CreateResponse:
    if await is_admin(credentials) == False:
        raise HTTPException(
            status_code=403
        )
    else:
        response = (
            database.table("tournaments")
            .insert({
                "title": data.title,
                "when": data.when
            })
            .execute()
        )

        return CreateResponse(
            id=response.data[0].get("id")
        )

@router.post('/{id}/add-member')
async def add_member(id: str, credentials: Annotated[HTTPAuthorizationCredentials, 
                                        Depends(security)], data: AddMemberRequest) -> AddMemberResponse:
    if await is_admin(credentials) == False:
        raise HTTPException(
            status_code=403
        )
    else:
        response = (
            database.table("tournament_members")
            .insert({
                "tournament_id": id,
                "team_id": data.team_id
            })
            .execute()
        )

        return AddMemberResponse(
            team_id=response.data[0].get("team_id")
        )

@router.delete('/{id}/members/{team_id}', status_code=204)
async def remove_member(id: str, team_id: str, credentials: Annotated[HTTPAuthorizationCredentials,
                                        Depends(security)]) -> None:
    if await is_admin(credentials) == False:
        raise HTTPException(status_code=403)

    database.table("tournament_members").delete().eq("tournament_id", id).eq("team_id", team_id).execute()

@router.delete('/{id}', status_code=204)
async def delete_tournament(id: str, credentials: Annotated[HTTPAuthorizationCredentials,
                                        Depends(security)]) -> None:
    if await is_admin(credentials) == False:
        raise HTTPException(status_code=403)

    database.table("tournament_members").delete().eq("tournament_id", id).execute()
    response = database.table("tournaments").delete().eq("id", id).select("id").execute()
    if not response.data:
        raise HTTPException(status_code=404)
