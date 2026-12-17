from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Float, DateTime, Index, desc, false
from sqlalchemy.orm import relationship, DeclarativeBase



# from .database import Base

class Base(DeclarativeBase):
    pass

def my_model_dump(self,data:Base,exclude:tuple=()):
    return {c.name: getattr(self, c.name) for c in data.__table__.columns if c.name not in exclude}

class User(Base):# 所有对象表都要继承Base类
    __tablename__ = "users"#表名

    id = Column(Integer, primary_key=True)#主键字段
    uuid= Column(String, unique=True, index=True)
    name= Column(String, unique=True)
    email= Column(String, unique=True)
    avatar= Column(String)
    create_time=Column(DateTime)
    modify_time=Column(DateTime)
    items = relationship("Item", back_populates="owner")
    comments=relationship("Comment",back_populates="owner")
    @property
    def visible_items(self):
        return [item for item in self.items if not item.hidden]

    @property
    def visible_comments(self):
        return [comment for comment in self.comments if not comment.hidden and comment.item and not comment.item.hidden]

    @property
    def comment_count(self):
        return len(self.visible_comments)
    @property
    def item_count(self):
        return len(self.visible_items)

    def to_my_dict(self):
        # return my_model_dump(self,self,exclude=("items"))
        return my_model_dump(self,self) #数据字段里的relation字段不在__table__.columns里，所以不会被返回，因此不需要exclude参数

    def updateData(self,data:dict):
        for key in data:
            setattr(self,key,data[key])
        return self


class Image(Base):
    __tablename__ = "images"

    id = Column(Integer, primary_key=True)
    url = Column(String, index=True)
    name = Column(String)
    order = Column(Integer)
    img_content = Column(String)
    item_id = Column(Integer, ForeignKey("items.id"))
    item = relationship("Item", back_populates="images")
    owner_id = Column(String, ForeignKey("users.uuid"))

    def to_my_dict(self):
        # return my_model_dump(self, self, exclude=("item"))
        return my_model_dump(self, self)  # 数据字段里的relation字段不在__table__.columns里，所以不会被返回，因此不需要exclude参数

    def updateData(self, data: dict):
        for key in data:
            setattr(self, key, data[key])
        return self


    # Item的列表对象
    #关联Item表，back_populates="owner"表示在Item表中也有一个owner字段，用于关联User表，这样就可以通过User表找到Item表，也可以通过Item表找到User表
    #User表对item是一对多的关系，一个用户可以有多个item，所以在User表中有一个items字段，用于关联Item表
    #而Item表对user是多对一的关系，一个item只能属于一个用户，所以在Item表中有一个owner字段，用于关联User表，并且有ForeignKey("users.id")字段，表示外键关联User表


class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True)
    title = Column(String, index=True)
    description = Column(String, index=True)
    price=Column(Float)
    vipPrice=Column(Float)
    src= Column(String)
    type=Column(Integer,default=0)
    category=Column(String,default="other",nullable=False)
    status=Column(Integer,default=0,nullable=False)
    hidden = Column(Boolean, nullable=False, server_default=false())
    location_text=Column(String,nullable=True)
    latitude=Column(Float,nullable=True)
    longitude=Column(Float,nullable=True)
    content= Column(String)
    star=Column(Integer)
    create_time = Column(DateTime)
    modify_time=Column(DateTime)
    owner_id = Column(String, ForeignKey("users.uuid"))#外键字段，关联users表的uuid字段
    owner = relationship("User", back_populates="items")
    images= relationship("Image", back_populates="item",order_by="Image.order")
    comments=relationship("Comment",back_populates="item")
    @property
    def visible_comments(self):
        return [comment for comment in self.comments if not comment.hidden]

    @property
    def comment_count(self):
        return len(self.visible_comments)
    # 该属性不作为原始的列表字段，而是一个计算属性，返回评论的数量

    def to_my_dict(self):
        # return my_model_dump(self, self, exclude=("owner","images"))
        return my_model_dump(self, self)#数据字段里的relation字段不在__table__.columns里，所以不会被返回，因此不需要exclude参数

    def updateData(self, data: dict):
        for key in data:
            setattr(self, key, data[key])
        return self





class Comment(Base):
    __tablename__ = "comments"
    id = Column(Integer, primary_key=True)
    content= Column(String)
    hidden = Column(Boolean, nullable=False, server_default=false())
    order=Column(Integer)
    hint=Column(String)
    item_id = Column(Integer, ForeignKey("items.id"))
    item=relationship("Item",back_populates="comments")
    owner_id = Column(String, ForeignKey("users.uuid"))
    owner=relationship("User",back_populates="comments")
    create_time=Column(DateTime)
    images=relationship("CommentImage", back_populates="comment", cascade="all, delete-orphan")
    def to_my_dict(self):
        # return my_model_dump(self, self, exclude=("item"))
        return my_model_dump(self, self)#数据字段里的relation字段不在__table__.columns里，所以不会被返回，因此不需要exclude参数

    def updateData(self, data: dict):
        for key in data:
            setattr(self, key, data[key])
        return self


class CommentImage(Base):
    __tablename__ = "comment_images"
    id = Column(Integer, primary_key=True)
    comment_id = Column(Integer, ForeignKey("comments.id"), nullable=False)
    owner_id = Column(String, ForeignKey("users.uuid"), nullable=False)
    url = Column(String, nullable=False)
    order = Column(Integer, default=0)
    comment = relationship("Comment", back_populates="images")

class MatchSession(Base):
    __tablename__ = "match_sessions"
    id = Column(String, primary_key=True)
    owner_id = Column(String, nullable=False)
    query_type = Column(Integer, nullable=False)
    description = Column(String, nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    engine = Column(String, default="rules")
    create_time = Column(DateTime)

class MatchCandidate(Base):
    __tablename__ = "match_candidates"
    id = Column(Integer, primary_key=True)
    session_id = Column(String, ForeignKey("match_sessions.id"), nullable=False)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False)
    score = Column(Float, default=0)
    components = Column(String, default="{}")
    reasons = Column(String, default="")
    rank = Column(Integer, default=0)
    target_deleted = Column(Boolean, nullable=False, server_default=false())

class MatchFeedback(Base):
    __tablename__ = "match_feedback"
    id = Column(Integer, primary_key=True)
    session_id = Column(String, nullable=False)
    candidate_id = Column(Integer, nullable=False)
    owner_id = Column(String, nullable=False)
    feedback = Column(String, nullable=False)
    modify_time = Column(DateTime)
    note = Column(String, default="")
    create_time = Column(DateTime)


class OutboxEvent(Base):
    __tablename__ = 'outbox_events'
    __table_args__ = (
        Index('ix_outbox_aggregate_cursor', 'scope', 'aggregate_id', 'id'),
        {'sqlite_autoincrement': True},
    )
    id = Column(Integer, primary_key=True)
    event_id = Column(String, nullable=False, unique=True)
    scope = Column(String, nullable=False)
    aggregate_id = Column(String, nullable=False)
    topic = Column(String, nullable=False)
    payload_json = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)


class OutboxCheckpoint(Base):
    __tablename__ = 'outbox_checkpoint'
    id = Column(Integer, primary_key=True)
    expired_through = Column(Integer, nullable=False)


class ContentSequence(Base):
    __tablename__ = 'content_sequences'
    kind = Column(String, primary_key=True)
    last_id = Column(Integer, nullable=False)


class Notification(Base):
    __tablename__ = 'notifications'
    __table_args__ = (
        Index('ix_notifications_recipient_read', 'recipient_id', 'read_at', 'id'),
        {'sqlite_autoincrement': True},
    )
    id = Column(Integer, primary_key=True)
    recipient_id = Column(String, nullable=False, index=True)
    actor_id = Column(String)
    event_type = Column(String, nullable=False)
    item_id = Column(Integer, index=True)
    comment_id = Column(Integer, index=True)
    title = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)
    read_at = Column(DateTime, index=True)
    dedupe_key = Column(String, nullable=False, unique=True)
    invalidated = Column(Boolean, nullable=False, server_default=false())


class Report(Base):
    __tablename__ = 'reports'
    __table_args__ = (
        Index('ix_reports_reporter_created', 'reporter_id', 'created_at'),
        Index('ix_reports_target', 'target_type', 'target_id'),
        {'sqlite_autoincrement': True},
    )
    id = Column(Integer, primary_key=True)
    reporter_id = Column(String, nullable=False)
    target_type = Column(String, nullable=False)
    target_id = Column(Integer, nullable=False)
    reason = Column(String, nullable=False)
    description = Column(String, nullable=False)
    status = Column(String, nullable=False, index=True)
    created_at = Column(DateTime, nullable=False)
    processed_by = Column(String)
    processed_at = Column(DateTime)
    resolution = Column(String)
    note = Column(String)
    target_deleted = Column(Boolean, nullable=False, server_default=false())


class ModerationAudit(Base):
    __tablename__ = 'moderation_audit'
    id = Column(Integer, primary_key=True)
    actor_id = Column(String, nullable=False)
    target_type = Column(String, nullable=False)
    target_id = Column(Integer, nullable=False)
    report_id = Column(Integer)
    action = Column(String, nullable=False)
    reason = Column(String, nullable=False)
    created_at = Column(DateTime, nullable=False)


class MatchEvaluation(Base):
    __tablename__ = 'match_evaluations'
    mode = Column(String, primary_key=True)
    summary_json = Column(String, nullable=False)


