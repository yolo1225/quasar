import mimetypes
import os
import time
import uuid
import json
import math
import logging
from datetime import datetime
from sqlalchemy import text

from fastapi import APIRouter, Depends, UploadFile, HTTPException, Response, File, Query, Header, Request
from sqlalchemy.orm import Session

from auth.db import User
from auth.users import current_active_user, optional_active_user
from sql_app import schemas, crud, models
from sql_app.crud import get_db
from sql_app.events import notify, parse_cursor, record_event, stream
from sql_app.matching import RANKING_VERSION, rank_candidates, vision_scores
from pydantic import ValidationError




def haversine(lat1, lon1, lat2, lon2):
    a, b = math.radians(lat1), math.radians(lat2)
    h = math.sin((b-a)/2)**2 + math.cos(a)*math.cos(b)*math.sin(math.radians(lon2-lon1)/2)**2
    return 6371.0088 * 2 * math.asin(min(1, math.sqrt(h)))

app=APIRouter(tags=["items"])
logger = logging.getLogger(__name__)

@app.post("/comments/{comment_id}/images")
async def add_comment_image(comment_id:int, file:UploadFile=File(...), db:Session=Depends(get_db), auth_user:User=Depends(current_active_user)):
    comment=crud.get_comment_byid(db,comment_id)
    if not comment: raise HTTPException(404,"留言不存在")
    if comment.owner_id != str(auth_user.id): raise HTTPException(403,"只能为自己的留言添加图片")
    count=db.query(models.CommentImage).filter_by(comment_id=comment_id).count()
    if count>=3: raise HTTPException(422,"每条留言最多 3 张图片")
    url=await uploadImageFile(file)
    row=models.CommentImage(comment_id=comment_id,owner_id=str(auth_user.id),url=url,order=count)
    db.add(row)
    record_event(db, "comment.updated", "item", comment.item_id, id=comment.id, item_id=comment.item_id)
    db.commit()
    db.refresh(row)
    return row


@app.post("/items/", response_model=schemas.Item)
def create_item_for_user(
     item: schemas.ItemCreate,
        db: Session = Depends(get_db),
        auth_user: User = Depends(current_active_user)
        ):
    uuid=str(auth_user.id)
    if (item.latitude is None) != (item.longitude is None):
        raise HTTPException(422, "latitude 和 longitude 必须同时提供")
    if item.latitude is not None and (not -90 <= item.latitude <= 90 or not -180 <= item.longitude <= 180):
        raise HTTPException(422, "经纬度超出范围")
    return crud.create_user_item(db=db, item=item, uuid=uuid)


@app.post("/items/put/{item_id}", response_model=schemas.ItemDetail)
def modify_item_for_user(
        item_id: int,
        item: schemas.ItemModify,
        db: Session = Depends(get_db),
        auth_user: User = Depends(current_active_user)
):
    uuid = str(auth_user.id)
    db_item = crud.get_items_by_id(db, item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    if db_item.owner_id != uuid:
        raise HTTPException(status_code=403, detail="只能修改自己的线索")
    data = item.model_dump(exclude_unset=True)
    lat = data.get("latitude", db_item.latitude)
    lon = data.get("longitude", db_item.longitude)
    if (lat is None) != (lon is None):
        raise HTTPException(422, "经纬度必须同时提供或同时清空")
    return crud.modify_user_item(db=db, item=item, item_id=item_id)



@app.post("/items/put/addstar/{item_id}", response_model=schemas.Item)
def add_item_star(
        item_id: int,
        db: Session = Depends(get_db),
        auth_user: User = Depends(current_active_user)
):
    uuid = str(auth_user.id)
    db_item= crud.get_items_by_id(db, item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    return crud.modify_item_star(db, item_id, 1)


@app.post("/items/put/decreasestar/{item_id}", response_model=schemas.Item)
def decrease_item_star(
        item_id: int,
        db: Session = Depends(get_db),
        auth_user: User = Depends(current_active_user)
):
    uuid = str(auth_user.id)
    db_item= crud.get_items_by_id(db, item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    return crud.modify_item_star(db, item_id, -1)





@app.get("/items/", response_model=list[schemas.Item])
def public_items(type: int = 0, skip: int = 0, limit: int = 20, keyword: str = '',
                 status: int | None = None, category: str | None = None,
                 latitude: float | None = None, longitude: float | None = None,
                 radius_km: float = 5, db: Session = Depends(get_db)):
    return read_items(type, skip, limit, keyword, status, category, latitude, longitude, radius_km, db)


def read_items(type, skip, limit, keyword, status, category, latitude, longitude, radius_km, db, owner_uuid=None):
    if (latitude is None) != (longitude is None): raise HTTPException(422,"经纬度必须同时提供")
    if type not in (0, 1) or status not in (None, 0, 1, 2) or skip < 0 or not 1 <= limit <= 100:
        raise HTTPException(422, "类型、状态或分页参数无效")
    if latitude is not None and (not -90 <= latitude <= 90 or not -180 <= longitude <= 180 or not 0.1 <= radius_km <= 50):
        raise HTTPException(422, "位置或半径无效")
    query=db.query(models.Item).filter(models.Item.type==type, models.Item.hidden.is_(False))
    if owner_uuid: query=query.filter(models.Item.owner_id==owner_uuid)
    if status is not None: query=query.filter(models.Item.status==status)
    if category: query=query.filter(models.Item.category==category)
    if keyword:
        q=f"%{keyword}%"
        query=query.filter((models.Item.title.like(q)) | (models.Item.description.like(q)) | (models.Item.content.like(q)) | (models.Item.location_text.like(q)) | (models.Item.category.like(q)))
    query = query.order_by(models.Item.modify_time.desc(), models.Item.id.desc())
    if latitude is None:
        return query.offset(skip).limit(limit).all()
    results = query.all()
    if latitude is not None:
        located=[]
        for item in results:
            if item.latitude is None or item.longitude is None: continue
            distance=haversine(latitude, longitude, item.latitude, item.longitude)
            if distance <= radius_km:
                item.distance_km=round(distance,2); located.append(item)
        results=located
    return results[skip:skip+limit]

def owned_item(db, item_id, auth_user):
    item = crud.get_items_by_id(db, item_id)
    if not item:
        raise HTTPException(404, "线索不存在")
    if item.owner_id != str(auth_user.id):
        raise HTTPException(403, "只能修改自己的线索")
    return item


@app.get("/items/users/{user_uuid}", response_model=list[schemas.Item])
def read_my_items(user_uuid: str, type: int = 0, keyword: str = '',
                  status: int | None = None, category: str | None = None,
                  skip: int = 0, limit: int = 100, latitude:float|None=None, longitude:float|None=None, radius_km:float=5,
                  db: Session = Depends(get_db), auth_user=Depends(current_active_user)):
    if user_uuid != str(auth_user.id) and not auth_user.is_superuser:
        raise HTTPException(403, "无权查看他人的发布管理列表")
    return read_items(type, skip, limit, keyword, status, category, latitude, longitude, radius_km, db, user_uuid)


@app.get("/items/{item_id}", response_model=schemas.ItemDetail)
def item_detail(item_id: int, db: Session = Depends(get_db)):
    item = crud.get_items_by_id(db, item_id)
    if not item:
        raise HTTPException(404, "线索已删除或不可见")
    return item


@app.post("/items/{item_id}/status", response_model=schemas.ItemDetail)
def update_status(item_id: int, payload: schemas.ItemStatusUpdate,
                  db: Session = Depends(get_db), auth_user=Depends(current_active_user)):
    db.execute(text('BEGIN IMMEDIATE'))
    item = owned_item(db, item_id, auth_user)
    if item.status == payload.status:
        return item
    item.status = payload.status
    item.modify_time = datetime.now()
    key = record_event(db, 'item.status_changed', 'item', item.id, item_id=item.id)
    recipients = db.query(models.Comment.owner_id).filter_by(item_id=item.id, hidden=False).distinct()
    for (recipient,) in recipients:
        notify(db, key, 'item.status_changed', recipient, str(auth_user.id), '你留言的线索更新了处理状态', item.id)
    db.commit()
    db.refresh(item)
    return item


@app.post("/items/{item_id}/images", response_model=schemas.ImageDetail)
async def add_item_image(item_id: int, file: UploadFile = File(...),
                         db: Session = Depends(get_db), auth_user=Depends(current_active_user)):
    item = owned_item(db, item_id, auth_user)
    if len(item.images) >= 5:
        raise HTTPException(422, "每条线索最多 5 张附加图片")
    url = await uploadImageFile(file)
    return crud.create_image_detail(db, schemas.ImageModify(name=file.filename or '', url=url,
                                    order=max([i.order or 0 for i in item.images], default=-1)+1),
                                    str(auth_user.id), item_id)


@app.delete("/items/{item_id}/images/{image_id}", response_model=schemas.DeleteAck)
def remove_item_image(item_id: int, image_id: int, db: Session = Depends(get_db),
                      auth_user=Depends(current_active_user)):
    owned_item(db, item_id, auth_user)
    image = crud.get_image(db, image_id)
    if not image or image.item_id != item_id:
        raise HTTPException(404, "图片不存在")
    db.delete(image)
    db.commit()
    return {"ack": "图片关联已移除"}


@app.post("/uploadimage/",dependencies=[Depends(current_active_user)], response_model=schemas.ImageUploadAck)
async def upload_simple_image(file: UploadFile = File(...)):
    try:
        src=await uploadImageFile(file)
        return {"src":src,"name":file.filename}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, "暂时无法完成操作") from e




@app.post("/uploadimage/{item_id}",response_model=schemas.Image)
async def upload_image(item_id:int,
                       file: UploadFile,
                       db: Session = Depends(get_db),
                       auth_user=Depends(current_active_user)):
    # 上传的时候，使用multipart/form-data格式，file是一个文件对象，可以直接保存，key采用file，即本函数的变量名称，value是文件对象
    uuid:str=str(auth_user.id)
    item = crud.get_items_by_id(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.owner_id!=uuid:
        raise HTTPException(status_code=403, detail="只能修改自己的线索")
    try:
        image_url = await uploadImageFile(file)
        return crud.create_image(db=db, image=schemas.ImageCreate(name=file.filename,url=image_url), uuid=uuid, item_id=item_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, "暂时无法完成操作") from e


@app.post("/modifyimage/{image_id}",response_model=schemas.Image)
async def modify_image(image_id:int,image_modify: schemas.ImageModify,
                       db: Session = Depends(get_db),
                       auth_user=Depends(current_active_user)):
    uuid:str=str(auth_user.id)
    item = crud.get_image(db, image_id)
    if not item:
        raise HTTPException(status_code=404, detail="Image not found")
    if item.owner_id!=uuid:
        raise HTTPException(status_code=404, detail="The Image owner is not you")
    try:
        return crud.modify_img_by_id(db=db, image=image_modify, img_id=image_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, "暂时无法完成操作") from e

@app.post("/modifyimage/{item_id}/{image_id}",response_model=schemas.Image)
async def add_modify_image(item_id:int,image_id:int,image_modify: schemas.ImageModify,
                       db: Session = Depends(get_db),
                       auth_user=Depends(current_active_user)):
    uuid:str=str(auth_user.id)
    item = crud.get_items_by_id(db, id=item_id)
    # item = crud.get_image(db, image_id)
    if not item:
        raise HTTPException(status_code=404, detail="Image not found")
    if item.owner_id!=uuid:
        raise HTTPException(status_code=404, detail="The Image owner is not you")
    try:
        if image_id==0:
            return crud.create_image_detail(db=db,image=image_modify,uuid=uuid, item_id=item_id)
        else:
            image_item = crud.get_image(db, image_id)
            if not image_item:
                return crud.create_image_detail(db=db, image=image_modify, uuid=uuid, item_id=item_id)
            if image_item.item_id != item_id or image_item.owner_id != uuid:
                raise HTTPException(404, "图片不存在")
            return crud.modify_img_by_id(db=db, image=image_modify, img_id=image_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, "暂时无法完成操作") from e


@app.delete("/deleteimage-byid/{image_id}",response_model=schemas.Image)
async def delete_image(image_id:int,
                       db: Session = Depends(get_db),
                       auth_user=Depends(current_active_user)):
    uuid:str=str(auth_user.id)
    item = crud.get_image(db, image_id)
    if not item:
        raise HTTPException(status_code=404, detail="Image not found")
    if item.owner_id!=uuid:
        raise HTTPException(status_code=404, detail="The Image owner is not you")
    try:
        return crud.delete_img_by_id(db=db, img_id=image_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, "暂时无法完成操作") from e


@app.delete("/deleteimage-bypath/images/{path}",response_model=schemas.DeleteAck)
async def delete_image(path: str, auth_user=Depends(current_active_user)):
    raise HTTPException(405, "请从所属线索移除图片关联")


@app.delete("/deleteitem-byid/{item_id}", response_model=schemas.DeleteAck)
async def delete_item(item_id:int,
                       db: Session = Depends(get_db),
                       auth_user=Depends(current_active_user)):
    uuid:str=str(auth_user.id)
    item = crud.get_items_by_id(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    # 超级用户可以删除item
    if item.owner_id!=uuid and not auth_user.is_superuser:
        raise HTTPException(status_code=403, detail="只能修改自己的线索")
    try:
        s= crud.delete_item_by_item(db=db, db_item=item)
        return {'ack':s}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, "暂时无法完成操作") from e


def validate_image(data, mime):
    allowed = {'image/jpeg': lambda b:b.startswith(b'\xff\xd8\xff'),
               'image/png': lambda b:b.startswith(b'\x89PNG\r\n\x1a\n'),
               'image/gif': lambda b:b.startswith((b'GIF87a',b'GIF89a')),
               'image/webp': lambda b:b.startswith(b'RIFF') and b[8:12]==b'WEBP'}
    if len(data) > 5*1024*1024: raise HTTPException(413, "图片不能超过 5 MB")
    if mime not in allowed or not allowed[mime](data): raise HTTPException(422, "请选择有效的 JPEG、PNG、WebP 或 GIF 图片")

async def uploadImageFile(file):
    if file.content_type not in {"image/jpeg", "image/png", "image/webp", "image/gif"}:
        raise HTTPException(status_code=422, detail="请选择 JPEG、PNG、WebP 或 GIF 图片")
    contents = await file.read(5 * 1024 * 1024 + 1)
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="图片不能超过 5 MB")
    validate_image(contents, file.content_type)
    image_directory = os.getenv("IMAGE_DIRECTORY", "images")
    os.makedirs(image_directory, exist_ok=True)
    # 给出1970年1月1日到现在的秒数，作为文件名
    current_time = int(time.time() * 1000)
    unique_id = uuid.uuid4().hex[:4]
    _, file_extension = os.path.splitext(file.filename or "image")
    file_extension = file_extension.lower()
    if file_extension not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        file_extension = mimetypes.guess_extension(file.content_type) or ".img"
    new_file_name = f"{current_time}_{unique_id}{file_extension}"
    with open(os.path.join(image_directory, new_file_name), "wb") as f:
        # with as 可以自动处理异常，会调用对象的__enter__和__exit__方法，在__exit__方法里关闭文件，并处理可能存在的异常
        f.write(contents)
    image_url = f"/images/{new_file_name}"
    return image_url


#显示images文件夹下的图片
@app.get("/images/{image_path}")
def get_image(image_path: str, db: Session = Depends(get_db)):
    url = f'/images/{image_path}'
    covers = db.query(models.Item.hidden).filter(models.Item.src == url)
    images = db.query(models.Item.hidden).join(models.Image).filter(models.Image.url == url)
    comments = db.query(models.Item.hidden, models.Comment.hidden).join(models.Comment).join(
        models.CommentImage,
    ).filter(models.CommentImage.url == url)
    linked = covers.all() + images.all() + comments.all()
    if linked and all(any(row) for row in linked):
        if not db.query(models.User.id).filter_by(avatar=url).first():
            raise HTTPException(404, "图片不可用")
    try:
        if os.path.basename(image_path) != image_path or image_path in ('.', '..'):
            raise FileNotFoundError
        with open(os.path.join(os.getenv("IMAGE_DIRECTORY", "images"), image_path), "rb") as file:
            contents = file.read()
        mime_type, _ = mimetypes.guess_type(image_path)
        return Response(content=contents, media_type=mime_type, headers={
            'Cache-Control': 'no-cache', 'X-Content-Type-Options': 'nosniff',
        })
    except OSError:
        raise HTTPException(404, "图片不可用") from None


@app.post("/comments/{item_id}", response_model=list[schemas.CommentDetail])
async def create_comment_for_item(
        item_id: int,
        comment: schemas.CommentCreate,
        response: Response,
        db: Session = Depends(get_db),
        auth_user: User = Depends(current_active_user)
):
    db.execute(text('BEGIN IMMEDIATE'))
    uuid = str(auth_user.id)
    db_item = crud.get_items_by_id(db, item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    created = crud.create_comment(db,item_id=item_id,uuid=uuid,comment=comment)
    response.headers["X-Comment-ID"] = str(created.id)
    rows = crud.get_comment_by_itemId(db,item_id)
    return [created] + [row for row in rows if row.id != created.id]




@app.get("/comments/by-user/{uuid}", response_model=list[schemas.CommentDetail])
def get_comment_by_uuid(
        uuid: str,
        db: Session = Depends(get_db),
        auth_user: User = Depends(current_active_user)
):
    if str(auth_user.id) != uuid and not auth_user.is_superuser:
        raise HTTPException(status_code=403, detail="无权查看其他用户的留言")
    db_item = crud.get_comment_by_ownerId(db, uuid=uuid)
    return db_item

@app.get("/comments/by-itemid/{item_id}", response_model=list[schemas.CommentDetail])
def get_comment_by_itemId(
        item_id: int,
        skip:int=Query(default=0, ge=0),
        limit:int=Query(default=20, ge=1, le=100),
        db: Session = Depends(get_db),
):
    if not crud.get_items_by_id(db, item_id):
        raise HTTPException(404, "线索不存在")
    comments = crud.visible_comments(db).filter(models.Comment.item_id == item_id).offset(skip).limit(limit).all()
    for comment in comments:
        comment.images.sort(key=lambda image:image.order or 0)
    return comments

@app.get("/comments/stream/{item_id}")
async def comment_stream(
    item_id: int, request: Request,
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    after_id: int | None = Query(default=None, ge=0, le=2**63 - 1),
    db: Session = Depends(get_db), user=Depends(optional_active_user),
):
    if not crud.get_items_by_id(db, item_id):
        raise HTTPException(404, "线索不存在")
    host = request.client.host if request.client else 'unknown'
    actor = str(user.id) if user else f'guest:{host}'
    return stream(db, 'item', item_id, actor, parse_cursor(after_id, last_event_id))


@app.post("/matches/")
async def create_match(request: Request, db: Session = Depends(get_db), auth_user: User = Depends(current_active_user)):
    started = time.perf_counter()
    images = []
    try:
        if request.headers.get('content-type', '').startswith('multipart/form-data'):
            form = await request.form()
            payload = schemas.MatchRequest.model_validate({k:v for k,v in form.items() if k != 'images' and v != ''})
            files = form.getlist('images')
            if len(files) > 3: raise HTTPException(422, "最多上传 3 张查询图片")
            for file in files:
                if not hasattr(file, 'read'): raise HTTPException(422, "图片字段无效")
                data = await file.read(5*1024*1024+1)
                validate_image(data, file.content_type)
                images.append((file.content_type, data))
        else:
            payload = schemas.MatchRequest.model_validate(await request.json())
    except (ValidationError, ValueError, TypeError):
        raise HTTPException(422, "请检查描述、类型、经纬度和半径")
    if (payload.latitude is None) != (payload.longitude is None):
        raise HTTPException(422, "经纬度必须成对提供")
    candidates = db.query(models.Item).filter(models.Item.type == 1-payload.query_type, models.Item.status.in_([0,1]), models.Item.hidden.is_(False)).order_by(models.Item.modify_time.desc()).all()
    now = datetime.now()
    preliminary = rank_candidates(payload, candidates, now=now)
    candidates = [item for _,item in preliminary[:20]]
    visual = await vision_scores(payload.description, images, candidates)
    session_id = uuid.uuid4().hex
    session = models.MatchSession(id=session_id, owner_id=str(auth_user.id), query_type=payload.query_type,
        description=payload.description, latitude=payload.latitude, longitude=payload.longitude,
        engine='hybrid' if visual else 'rules', create_time=datetime.now())
    db.add(session); db.flush()
    scored = rank_candidates(payload, candidates, visual, now=now)
    result=[]
    for rank,((score,components,reasons),item) in enumerate(scored,1):
        candidate=models.MatchCandidate(session_id=session_id,item_id=item.id,score=score,
            components=json.dumps(components),reasons=json.dumps(reasons,ensure_ascii=False),rank=rank)
        db.add(candidate); db.flush()
        result.append({'candidate_id':candidate.id,'item':schemas.Item.model_validate(item).model_dump(mode='json'),
                       'score':score,'components':components,'reasons':reasons})
    db.commit()
    fallback = None if visual else ('no_query_images' if not images else 'vision_unavailable')
    logger.info('match request_id=%s duration_ms=%.1f results=%d engine=%s fallback=%s',
                session_id, (time.perf_counter() - started) * 1000, len(result), session.engine, fallback)
    return {'session_id':session_id,'engine':session.engine,'candidates':result,
            'ranking_version': RANKING_VERSION, 'fallback_reason': fallback,
            'notice': '基础规则匹配：未使用图像模型' if not visual else '图文增强匹配；分数仅用于推荐排序'}

@app.post("/matches/{session_id}/feedback")
def match_feedback(session_id:str, payload: schemas.MatchFeedback, db:Session=Depends(get_db), auth_user:User=Depends(current_active_user)):
    db.execute(text('BEGIN IMMEDIATE'))
    session=db.query(models.MatchSession).filter_by(id=session_id, owner_id=str(auth_user.id)).first()
    if not session: raise HTTPException(404,"匹配会话不存在")
    if payload.feedback not in {"same","not_same","not_relevant"}: raise HTTPException(422,"反馈值无效")
    candidate=db.query(models.MatchCandidate).filter_by(id=payload.candidate_id,session_id=session_id,target_deleted=False).first()
    if not candidate: raise HTTPException(404,"候选记录不存在")
    item = crud.get_items_by_id(db, candidate.item_id)
    if not item: raise HTTPException(404, "候选线索已不可用")
    old=db.query(models.MatchFeedback).filter_by(session_id=session_id,candidate_id=payload.candidate_id,owner_id=str(auth_user.id)).first()
    if old: old.feedback=payload.feedback; old.note=payload.note; old.modify_time=datetime.now()
    else: db.add(models.MatchFeedback(session_id=session_id,candidate_id=payload.candidate_id,owner_id=str(auth_user.id),feedback=payload.feedback,note=payload.note,create_time=datetime.now(),modify_time=datetime.now()))
    if not old:
        notify(db, f'match:{session_id}:{candidate.id}', 'match.feedback_received', item.owner_id,
               str(auth_user.id), '你的线索收到了一条匹配反馈', item.id)
    db.commit()
    return {"ack": "saved", "feedback": payload.feedback}


@app.delete('/matches/{session_id}/feedback/{candidate_id}')
def withdraw_match_feedback(session_id: str, candidate_id: int, db: Session = Depends(get_db),
                            auth_user: User = Depends(current_active_user)):
    user_id = str(auth_user.id)
    if not db.query(models.MatchSession.id).filter_by(id=session_id, owner_id=user_id).first():
        raise HTTPException(404, "匹配会话不存在")
    db.query(models.MatchFeedback).filter_by(
        session_id=session_id, candidate_id=candidate_id, owner_id=user_id,
    ).delete(synchronize_session=False)
    db.commit()
    return {'ack': 'withdrawn'}


@app.get("/comments/auto-refresh/by-itemid/{item_id}/{time_tag}", response_model=list[schemas.CommentDetail])
# refresh by time_tag
def get_comment_by_itemId_tag(
        item_id: int,
        time_tag:str,
        db: Session = Depends(get_db),
):
    db_item = crud.get_comment_by_itemId(db, item_id=item_id)
    print(f'tag:{time_tag}')
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    return db_item



@app.get("/comments/mine/", response_model=list[schemas.CommentDetail])
def get_comment_by_mine(
        skip:int=Query(default=0, ge=0),
        limit:int=Query(default=20, ge=1, le=100),
        db: Session = Depends(get_db),
        auth_user: User = Depends(current_active_user)
):
    uuid:str=str(auth_user.id)
    db_item = crud.get_comment_by_ownerId(db, uuid=uuid)
    return db_item[skip:skip+min(limit,100)]

@app.get("/comments/mine/{uuid}", response_model=list[schemas.CommentDetail], include_in_schema=False)
def get_my_comments_compat(uuid:str, db:Session=Depends(get_db), auth_user:User=Depends(current_active_user)):
    if uuid != str(auth_user.id) and not auth_user.is_superuser: raise HTTPException(403,"无权查看")
    return crud.get_comment_by_ownerId(db, uuid=uuid)



@app.delete("/delete-comment/{comment_id}", response_model=schemas.DeleteAck)
async def delete_comment(comment_id:int,
                       db: Session = Depends(get_db),
                       auth_user=Depends(current_active_user)):
    uuid:str=str(auth_user.id)
    item = crud.get_comment_byid(db, comment_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    #超级用户可以删除评论
    if item.owner_id!=uuid and not auth_user.is_superuser:
        raise HTTPException(status_code=403, detail="无权删除该留言")
    try:
        item_id=item.item_id
        comment_id=item.id
        crud.invalidate_references(db, 'comment', comment_id)
        db.delete(item)
        record_event(db, "comment.deleted", "item", item_id, id=comment_id, item_id=item_id)
        db.commit()
        return {'ack':f'Comment {comment_id} deleted'}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, "暂时无法完成操作") from e
