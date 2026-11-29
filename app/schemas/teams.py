from typing import Optional
from pydantic import BaseModel

class GetAllResponse(BaseModel):
    id: str
    title: str

    model_config = {
        "from_attributes": True
    }

class GetMembersResponse(BaseModel):
    id: str
    surname: str
    name: str
    middle_name: Optional[str]

    model_config = {
        "from_attributes": True
    }