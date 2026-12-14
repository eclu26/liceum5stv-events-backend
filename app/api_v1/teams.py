from typing import Annotated

from fastapi import APIRouter, HTTPException
from fastapi.params import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database import client as database
from app.schemas.teams import *
from app.api_v1.funcs.user import is_admin

router = APIRouter(
    prefix="/api/v1/teams",
    tags=["Teams"]
)

security = HTTPBearer()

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

@router.post('/create', response_model=CreateResponse)
async def create(credentials: Annotated[HTTPAuthorizationCredentials, 
                                        Depends(security)], data: CreateRequest) -> CreateResponse:
    if await is_admin(credentials) == False:
        raise HTTPException(
            status_code=403
        )
    else:
        response = (
            database.table("teams")
            .insert({
                "title": data.title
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
            database.table("team_members")
            .insert({
                "team_id": id,
                "user_id": data.user_id
            })
            .execute()
        )

        return AddMemberResponse(
            user_id=response.data[0].get("user_id")
        )

@router.delete('/{id}/members/{user_id}', status_code=204)
async def remove_member(id: str, user_id: str, credentials: Annotated[HTTPAuthorizationCredentials,
                                        Depends(security)]) -> None:
    if await is_admin(credentials) == False:
        raise HTTPException(status_code=403)

    database.table("team_members").delete().eq("team_id", id).eq("user_id", user_id).execute()

@router.delete('/{id}', status_code=204)
async def delete_team(id: str, credentials: Annotated[HTTPAuthorizationCredentials,
                                        Depends(security)]) -> None:
    if await is_admin(credentials) == False:
        raise HTTPException(status_code=403)

    database.table("tournament_members").delete().eq("team_id", id).execute()
    database.table("team_members").delete().eq("team_id", id).execute()
    response = database.table("teams").delete().eq("id", id).select("id").execute()
    if not response.data:
        raise HTTPException(status_code=404)
