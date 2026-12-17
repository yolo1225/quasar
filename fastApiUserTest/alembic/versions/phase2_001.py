from alembic import op
import sqlalchemy as sa
revision = 'phase2_001'
down_revision = 'phase1_base'
branch_labels = None
depends_on = None

def upgrade():
    bind=op.get_bind()
    inspector=sa.inspect(bind)
    cols={c['name'] for c in inspector.get_columns('items')}
    additions=[('category',sa.String(),False,'other'),('status',sa.Integer(),False,'0'),('location_text',sa.String(),True,None),('latitude',sa.Float(),True,None),('longitude',sa.Float(),True,None)]
    for name,typ,nullable,default in additions:
        if name not in cols:
            kwargs={'nullable':nullable}
            if default is not None: kwargs['server_default']=default
            op.add_column('items',sa.Column(name,typ,**kwargs))
    if 'comment_images' not in inspector.get_table_names(): op.create_table('comment_images', sa.Column('id',sa.Integer(),primary_key=True),sa.Column('comment_id',sa.Integer(),sa.ForeignKey('comments.id'),nullable=False),sa.Column('owner_id',sa.String(),sa.ForeignKey('users.uuid'),nullable=False),sa.Column('url',sa.String(),nullable=False),sa.Column('order',sa.Integer(),server_default='0'))
    if 'match_sessions' not in inspector.get_table_names(): op.create_table('match_sessions',sa.Column('id',sa.String(),primary_key=True),sa.Column('owner_id',sa.String(),nullable=False),sa.Column('query_type',sa.Integer(),nullable=False),sa.Column('description',sa.String(),nullable=False),sa.Column('engine',sa.String(),server_default='rules'),sa.Column('create_time',sa.DateTime()))
    if 'match_candidates' not in inspector.get_table_names(): op.create_table('match_candidates',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('session_id',sa.String(),sa.ForeignKey('match_sessions.id'),nullable=False),sa.Column('item_id',sa.Integer(),sa.ForeignKey('items.id'),nullable=False),sa.Column('score',sa.Float(),server_default='0'),sa.Column('reasons',sa.String(),server_default=''),sa.Column('rank',sa.Integer(),server_default='0'))
    if 'match_feedback' not in inspector.get_table_names(): op.create_table('match_feedback',sa.Column('id',sa.Integer(),primary_key=True),sa.Column('session_id',sa.String(),sa.ForeignKey('match_sessions.id'),nullable=False),sa.Column('candidate_id',sa.Integer(),sa.ForeignKey('match_candidates.id'),nullable=False),sa.Column('owner_id',sa.String(),nullable=False),sa.Column('feedback',sa.String(),nullable=False),sa.Column('note',sa.String(),server_default=''),sa.Column('create_time',sa.DateTime()))

def downgrade():
    bind=op.get_bind(); inspector=sa.inspect(bind); tables=set(inspector.get_table_names())
    for table in ('match_feedback','match_candidates','match_sessions','comment_images'):
        if table in tables: op.drop_table(table)
    cols={c['name'] for c in sa.inspect(bind).get_columns('items')}
    for name in ('longitude','latitude','location_text','status','category'):
        if name in cols: op.drop_column('items',name)
