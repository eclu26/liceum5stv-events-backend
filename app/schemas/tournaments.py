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