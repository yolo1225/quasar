"""Frozen phase-one business schema. Existing installations are validated, never cleared."""
from alembic import op
import sqlalchemy as sa
revision='phase1_base'
down_revision=None
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind(); tables=set(sa.inspect(bind).get_table_names())
    if tables & {'users','items','images','comments'}:
        required={'users':{'id','uuid','name','email','avatar','create_time','modify_time'},
                  'items':{'id','title','description','price','vipPrice','src','type','content','star','create_time','modify_time','owner_id'},
                  'images':{'id','url','name','order','img_content','item_id','owner_id'},
                  'comments':{'id','content','order','hint','item_id','owner_id','create_time'}}
        for table, columns in required.items():
            if table not in tables or not columns <= {c['name'] for c in sa.inspect(bind).get_columns(table)}:
                raise RuntimeError('业务库不符合阶段一基线，请先备份并核对结构：'+table)
        return
    op.create_table('users',sa.Column('id',sa.Integer,primary_key=True),sa.Column('uuid',sa.String,unique=True),sa.Column('name',sa.String,unique=True),sa.Column('email',sa.String,unique=True),sa.Column('avatar',sa.String),sa.Column('create_time',sa.DateTime),sa.Column('modify_time',sa.DateTime))
    op.create_index('ix_users_uuid','users',['uuid'],unique=True)
    op.create_table('items',sa.Column('id',sa.Integer,primary_key=True),sa.Column('title',sa.String),sa.Column('description',sa.String),sa.Column('price',sa.Float),sa.Column('vipPrice',sa.Float),sa.Column('src',sa.String),sa.Column('type',sa.Integer),sa.Column('content',sa.String),sa.Column('star',sa.Integer),sa.Column('create_time',sa.DateTime),sa.Column('modify_time',sa.DateTime),sa.Column('owner_id',sa.String,sa.ForeignKey('users.uuid')))
    op.create_index('ix_items_title','items',['title']);op.create_index('ix_items_description','items',['description'])
    op.create_table('images',sa.Column('id',sa.Integer,primary_key=True),sa.Column('url',sa.String),sa.Column('name',sa.String),sa.Column('order',sa.Integer),sa.Column('img_content',sa.String),sa.Column('item_id',sa.Integer,sa.ForeignKey('items.id')),sa.Column('owner_id',sa.String,sa.ForeignKey('users.uuid')))
    op.create_index('ix_images_url','images',['url'])
    op.create_table('comments',sa.Column('id',sa.Integer,primary_key=True),sa.Column('content',sa.String),sa.Column('order',sa.Integer),sa.Column('hint',sa.String),sa.Column('item_id',sa.Integer,sa.ForeignKey('items.id')),sa.Column('owner_id',sa.String,sa.ForeignKey('users.uuid')),sa.Column('create_time',sa.DateTime))

def downgrade():
    raise RuntimeError('请使用备份恢复业务库，禁止自动删除阶段一数据')
