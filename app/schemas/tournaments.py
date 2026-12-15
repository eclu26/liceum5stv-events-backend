from typing import Optional
from pydantic import BaseModel

class GetAllResponse(BaseModel):
    id: str
    title: str
    when: str

    model_config = {
        "from_attributes": True
    }

class GetMembersResponse(BaseModel):
    id: str
    title: str

    model_config = {
        "from_attributes": True
    }

class CreateRequest(BaseModel):
    title: str
    when: str

class CreateResponse(BaseModel):
    id: str

    model_config = {
        "from_attributes": True
    }

class AddMemberRequest(BaseModel):
    team_id: str

class AddMemberResponse(BaseModel):
    team_id: str    

    model_config = {
        "from_attributes": True
    }

class BracketResponse(BaseModel):
    url: str
