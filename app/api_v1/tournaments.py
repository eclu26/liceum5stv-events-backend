from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from storage3.exceptions import StorageApiError

from app.database import client as database
from app.schemas.tournaments import *
from app.api_v1.funcs.user import is_admin
from app.settings import settings

router = APIRouter(
    prefix="/api/v1/tournaments",
    tags=["Tournaments"]
)

security = HTTPBearer()
MAX_BRACKET_SIZE = 10 * 1024 * 1024
BRACKET_CONTENT_TYPES = {"image/png", "image/jpeg", "image/webp"}


def get_bracket_path(tournament_id: str) -> str:
    try:
        normalized_id = str(UUID(tournament_id))
    except ValueError:
        raise HTTPException(status_code=404, detail="Tournament not found")
    return f"{normalized_id}/bracket"


def validate_image(content: bytes, content_type: str) -> bool:
    if content_type == "image/png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if content_type == "image/jpeg":
        return content.startswith(b"\xff\xd8\xff")
    if content_type == "image/webp":
        return content.startswith(b"RIFF") and content[8:12] == b"WEBP"
    return False


async def read_bracket_body(request: Request) -> bytes:
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_BRACKET_SIZE:
                raise HTTPException(status_code=413, detail="Image must be 10 MB or smaller")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid content length")

    chunks = bytearray()
    async for chunk in request.stream():
        chunks.extend(chunk)
        if len(chunks) > MAX_BRACKET_SIZE:
            raise HTTPException(status_code=413, detail="Image must be 10 MB or smaller")
    return bytes(chunks)


def create_bracket_url(path: str) -> str:
    folder, filename = path.rsplit("/", maxsplit=1)
    bucket = database.storage.from_(settings.tournament_bracket_bucket)
    try:
        files = bucket.list(folder, {"limit": 10})
    except StorageApiError as error:
        if error.status == 404:
            raise HTTPException(status_code=502, detail="Tournament bracket bucket is not configured")
        raise HTTPException(status_code=502, detail="Could not access tournament bracket storage")

    if not any(item.get("name") == filename for item in files):
        raise HTTPException(status_code=404, detail="Bracket not found")

    try:
        result = bucket.create_signed_url(path, 3600)
    except StorageApiError:
        raise HTTPException(status_code=502, detail="Could not create a bracket URL")

    signed_url = result.get("signedURL") or result.get("signedUrl")
    if not signed_url:
        raise HTTPException(status_code=502, detail="Could not create a bracket URL")
    return signed_url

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

@router.get('/{id}/bracket', response_model=BracketResponse)
async def get_bracket(id: str) -> BracketResponse:
    return BracketResponse(url=create_bracket_url(get_bracket_path(id)))

@router.post('/{id}/bracket', response_model=BracketResponse)
async def upload_bracket(
    id: str,
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> BracketResponse:
    if not await is_admin(credentials):
        raise HTTPException(status_code=403)

    path = get_bracket_path(id)
    tournament = database.table("tournaments").select("id").eq("id", id).execute()
    if not tournament.data:
        raise HTTPException(status_code=404, detail="Tournament not found")

    content_type = request.headers.get("content-type", "").split(";", maxsplit=1)[0].strip().lower()
    if content_type not in BRACKET_CONTENT_TYPES:
        raise HTTPException(status_code=415, detail="Use a PNG, JPEG, or WebP image")

    image = await read_bracket_body(request)
    if not image or not validate_image(image, content_type):
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid image")

    try:
        database.storage.from_(settings.tournament_bracket_bucket).upload(
            path,
            image,
            file_options={
                "content-type": content_type,
                "cache-control": "0",
                "upsert": "true",
            },
        )
    except StorageApiError:
        raise HTTPException(status_code=502, detail="Could not upload tournament bracket")

    return BracketResponse(url=create_bracket_url(path))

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

    tournament = database.table("tournaments").select("id").eq("id", id).execute()
    if not tournament.data:
        raise HTTPException(status_code=404)

    try:
        database.storage.from_(settings.tournament_bracket_bucket).remove([get_bracket_path(id)])
    except StorageApiError:
        raise HTTPException(status_code=502, detail="Could not delete tournament bracket")

    database.table("tournament_members").delete().eq("tournament_id", id).execute()
    response = database.table("tournaments").delete().eq("id", id).select("id").execute()
    if not response.data:
        raise HTTPException(status_code=404)
