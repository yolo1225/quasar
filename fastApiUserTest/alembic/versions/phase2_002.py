from alembic import op
import sqlalchemy as sa
revision='phase2_002'
down_revision='phase2_001'
branch_labels=None
depends_on=None

def upgrade():
    additions={'match_sessions':[sa.Column('latitude',sa.Float),sa.Column('longitude',sa.Float)],
               'match_candidates':[sa.Column('components',sa.String,server_default='{}')],
               'match_feedback':[sa.Column('modify_time',sa.DateTime)]}
    for table,columns in additions.items():
        existing={c['name'] for c in sa.inspect(op.get_bind()).get_columns(table)}
        for column in columns:
            if column.name not in existing:op.add_column(table,column)

def downgrade():
    raise RuntimeError('请使用备份恢复')
