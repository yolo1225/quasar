import uuid
from typing import Optional

from fastapi import Depends, Request
from fastapi_users import BaseUserManager, FastAPIUsers, UUIDIDMixin, InvalidPasswordException, schemas
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy,
)
from fastapi_users.db import SQLAlchemyUserDatabase

from auth.db import User, get_user_db
from config import jwt_secret

SECRET = jwt_secret()


class UserManager(UUIDIDMixin, BaseUserManager[User, uuid.UUID]):
    async def validate_password(self, password, user):
        if len(password) < 6:
            raise InvalidPasswordException(reason="密码至少 6 位")

    async def create(self, user_create, safe=False, request=None):
        from fastapi import HTTPException
        from sql_app.database import SessionLocal
        from sql_app import crud, schemas as business_schemas
        name = user_create.name
        with SessionLocal() as db:
            if name and crud.get_user_by_name(db, name):
                raise HTTPException(status_code=400, detail="昵称已被使用")
        # 认证库不新增昵称字段，昵称只保存到业务库。
        auth_data = schemas.BaseUserCreate(**user_create.model_dump(exclude={"name"}))
        user = await super().create(auth_data, safe=safe, request=request)
        try:
            with SessionLocal() as db:
                crud.create_user(db, str(user.id), user.email,
                                 business_schemas.UserCreate(name=name or f"用户{user.id.hex}", avatar=""))
        except Exception:
            await self.user_db.delete(user)
            raise
        return user

    reset_password_token_secret = SECRET
    verification_token_secret = SECRET

    async def on_after_register(self, user: User, request: Optional[Request] = None):
        print(f"User {user.id} has registered.")

    async def on_after_forgot_password(
        self, user: User, token: str, request: Optional[Request] = None
    ):
        print(f"User {user.id} has forgot their password. Reset token: {token}")
    #     这里可以做改进，使用短信接口或者邮件接口将token发送给用户的手机或者email，这个token就是/auth/reset-password路由中，需要修改密码时的token
    # 用户通过/auth/reset-password路由，使用该token可以修改密码，不是auth2中的token

    async def on_after_request_verify(
        self, user: User, token: str, request: Optional[Request] = None
    ):
        print(f"Verification requested for user {user.id}. Verification token: {token}")
#         验证用户时，发送出来的token，可以通过/auth/verify路由进行验证用户，同理，该token可通过邮件发送给用户
#         需要使用/auth/request-verify-token路由中传过来的token进行验证，不是auth2中的token


async def get_user_manager(user_db: SQLAlchemyUserDatabase = Depends(get_user_db)):
    return UserManager(user_db)


bearer_transport = BearerTransport(tokenUrl="auth/jwt/login")


def get_jwt_strategy() -> JWTStrategy:
    return JWTStrategy(secret=SECRET, lifetime_seconds=3600*24*30)


auth_backend = AuthenticationBackend(
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy,
)

fastapi_users = FastAPIUsers[User, uuid.UUID](get_user_manager, [auth_backend])

current_active_user = fastapi_users.current_user(active=True)
optional_active_user = fastapi_users.current_user(active=True, optional=True)
