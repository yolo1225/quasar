import datetime

from pydantic import AliasChoices, BaseModel, Field
from sqlalchemy import DateTime



class ImageUploadAck(BaseModel):
    src:str

class DeleteAck(BaseModel):
    ack:str


class ImageBase(BaseModel):
    name:str=""
    url:str=""




class ImageCreate(ImageBase):
    pass


class ImageModify(ImageBase):
    img_content:str|None=None
    order:int|None=None


class ImageSimple(ImageModify):
    id:int
    model_config = {"from_attributes": True}




class Image(ImageBase):
    id:int
    item_id:int
    owner_id:str
    class Config:
        from_attributes=True

class ImageDetail(Image):
    img_content:str|None=None
    order:int|None=None



class ItemBase(BaseModel):
    model_config = {"from_attributes": True}
    title: str|None=None
    description: str | None = None
    src:str|None=None
    price:float|None=None
    type:int|None=None
    vipPrice:float|None=None
    content: str | None = None
    category: str = "other"
    status: int = 0
    location_text: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    distance_km: float | None = None



class ItemCreate(ItemBase):
    title: str = Field(min_length=1, max_length=100, pattern=r".*\S.*")
    description: str = Field(default="", max_length=1000)
    content: str = Field(default="", max_length=10000)
    type: int = Field(default=0, ge=0, le=1)
    category: str = Field(default="other", max_length=40)
    status: int = Field(default=0, ge=0, le=2)


class ItemModify(ItemBase):
    title: str | None = Field(default=None, min_length=1, max_length=100, pattern=r".*\S.*")
    description: str | None = Field(default=None, max_length=1000)
    content: str | None = Field(default=None, max_length=10000)
    type: int | None = Field(default=None, ge=0, le=1)
    category: str | None = Field(default=None, max_length=40)
    location_text: str | None = Field(default=None, max_length=200)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class UserItem(BaseModel):
    name: str = Field(min_length=2, max_length=64, pattern=r"^\S(?:.*\S)?$")

class UserBase(UserItem):
    model_config = {"from_attributes": True}
    avatar: str | None = None




class Item(ItemBase):
    id: int
    owner_id: str
    star: int=0
    modify_time:datetime.datetime
    create_time:datetime.datetime
    owner:UserBase
    comment_count:int=0
    class Config:
        from_attributes = True





class UserUpdate(UserBase):
    pass


class UserCreate(UserBase):#创建用户是不知道id和items的，所以不需要id和items
    pass


class User(UserBase):#读用户数据
    id: int
    uuid: str
    class Config:
        from_attributes = True
    # Pydantic's orm_mode will tell the Pydantic model to read the data even if it is not a dict,
    # but an ORM model (or any other arbitrary object with attributes). like
    # 　user.id


class CommentBase(BaseModel):
    content:str = Field(default="", max_length=1000)
    order:int = 0
    hint:str = ""




class CommentCreate(CommentBase):
    pass


class CommentShow(CommentCreate):

    id:int
    create_time:datetime.datetime
    owner_id: str
    owner: UserBase
    class Config:
        from_attributes = True


class CommentDetail(CommentShow):
    item_id:int
    item: ItemBase
    images: list["CommentImage"] = Field(default_factory=list)

class CommentImage(BaseModel):
    id: int
    comment_id: int
    owner_id: str
    url: str
    order: int = 0
    class Config:
        from_attributes = True

class ItemStatusUpdate(BaseModel):
    status: int = Field(ge=0, le=2)

class MatchRequest(BaseModel):
    query_type: int = Field(ge=0, le=1)
    description: str = Field(min_length=1, max_length=2000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    radius_km: float = Field(default=5, gt=0, le=50)

class MatchFeedback(BaseModel):
    candidate_id: int
    feedback: str
    note: str = Field(default="", max_length=1000)




class UserDetail(User):#读用户数据
    items: list[Item] = Field(default_factory=list, validation_alias=AliasChoices('visible_items', 'items'))
    comments: list[CommentShow] = Field(default_factory=list, validation_alias=AliasChoices('visible_comments', 'comments'))
    item_count:int=0
    comment_count:int=0
    class Config:
        from_attributes = True


class UserProfile(UserDetail):#读取“我的”页面的用户数据
    email:str
    class Config:
        from_attributes = True


class UserSimpleProfile(User):  # 读取用户简略数据，除去items和comments列表
    email: str
    item_count:int=0
    comment_count:int=0
    class Config:
        from_attributes = True


class ItemDetail(Item):
    content: str|None=None
    images: list[ImageSimple] = Field(default_factory=list)
    comments: list[CommentShow] = Field(default_factory=list, validation_alias=AliasChoices('visible_comments', 'comments'))
    class Config:
        from_attributes = True
