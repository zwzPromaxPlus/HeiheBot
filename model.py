from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel


class LevelInfo(BaseModel):
    level: int
    status: int

class Medal(BaseModel):
    achieved: int
    color: str
    description: str
    id: int
    img_url: str
    name: str
    # 部分勋章有此字段
    is_auth_medal: Optional[int] = None
    level: Optional[int] = None
    wear: Optional[int] = None


class AvatarDecoration(BaseModel):
    src_type: str
    src_url: str


class User(BaseModel):
    userid: str
    username: str
    avartar: str
    avatar: str
    medals: List[Medal]
    level_info: Optional[LevelInfo] = None
    medal: List = field(default_factory=list)           # 原始空列表字段
    avatar_decoration: Optional[AvatarDecoration] = None  # 可选的装扮

class Topic(BaseModel):
    name: str
    pic_url: str
    topic_id: int

class Message(BaseModel):
    comment_a_has_img: Optional[int] = None
    comment_a_id: int
    comment_a_is_cy: int
    comment_a_text: str
    h_src: str
    has_video: int
    link_desc: str
    link_img: Optional[str] = None
    link_tag: int
    link_title: str
    link_user: str
    link_userid: int
    linkid: int
    message_id: int
    message_type: int
    root_comment_id: int
    state: int
    timestamp: float
    topic: Topic
    topic_name: str
    user_a: User
    user_b: User
    userid_a: int
    userid_b: int

class MessageUnreadNum(BaseModel):
    award: int
    comment: int


class Result(BaseModel):
    message_unread_num: Optional[MessageUnreadNum] = None
    messages: Optional[List[Message]] = None

class ApiResponse(BaseModel):
    msg: str
    result: Result
    status: str
    
#-----------------------------回复后的响应------------------------------------

class ReplyResult(BaseModel):
    commentid: Optional[int] = None
    msg: str
    result: Dict
    status: str
    
#------------编辑文章返回--------------
class Linkid(BaseModel):
    link_id: Optional[int] = None

class EditResult(BaseModel):
    msg: str
    result: Linkid
    status: str
    version: str
    

# ----------命令基础配置-------------
class Persuade(BaseModel):
    success: list[str]
        
class idiom(BaseModel):
    last: str
    history: list[str]
    
class soup(BaseModel):
    history: list[str]
    
class Xuxie(BaseModel):
    history: str

class CommandConfig(BaseModel):
    idiom: idiom
    soup: soup
    persuade: Persuade
    xuxie: Xuxie
