"""Persistent events, notifications, and moderation."""
from alembic import op
import sqlalchemy as sa

revision = 'phase3_001'
down_revision = 'phase2_002'
branch_labels = None
depends_on = None


def upgrade():
    for table in ('items', 'comments'):
        op.add_column(table, sa.Column('hidden', sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column('match_candidates', sa.Column('target_deleted', sa.Boolean, nullable=False, server_default=sa.false()))
    op.create_table(
        'content_sequences',
        sa.Column('kind', sa.String, primary_key=True),
        sa.Column('last_id', sa.Integer, nullable=False),
    )
    op.execute("INSERT INTO content_sequences SELECT 'items', COALESCE(MAX(id), 0) FROM items")
    op.execute("INSERT INTO content_sequences SELECT 'comments', COALESCE(MAX(id), 0) FROM comments")
    op.create_table(
        'outbox_events',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('event_id', sa.String, nullable=False, unique=True),
        sa.Column('scope', sa.String, nullable=False),
        sa.Column('aggregate_id', sa.String, nullable=False),
        sa.Column('topic', sa.String, nullable=False),
        sa.Column('payload_json', sa.String, nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('expires_at', sa.DateTime, nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_index('ix_outbox_aggregate_cursor', 'outbox_events', ['scope', 'aggregate_id', 'id'])
    op.create_index('ix_outbox_events_expires_at', 'outbox_events', ['expires_at'])
    op.create_table(
        'outbox_checkpoint',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('expired_through', sa.Integer, nullable=False),
    )
    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('recipient_id', sa.String, nullable=False),
        sa.Column('actor_id', sa.String),
        sa.Column('event_type', sa.String, nullable=False),
        sa.Column('item_id', sa.Integer),
        sa.Column('comment_id', sa.Integer),
        sa.Column('title', sa.String, nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('read_at', sa.DateTime),
        sa.Column('dedupe_key', sa.String, nullable=False, unique=True),
        sa.Column('invalidated', sa.Boolean, nullable=False, server_default=sa.false()),
        sqlite_autoincrement=True,
    )
    op.create_index('ix_notifications_recipient_read', 'notifications', ['recipient_id', 'read_at', 'id'])
    for column in ('recipient_id', 'item_id', 'comment_id', 'read_at'):
        op.create_index(f'ix_notifications_{column}', 'notifications', [column])
    op.create_table(
        'reports',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('reporter_id', sa.String, nullable=False),
        sa.Column('target_type', sa.String, nullable=False),
        sa.Column('target_id', sa.Integer, nullable=False),
        sa.Column('reason', sa.String, nullable=False),
        sa.Column('description', sa.String, nullable=False),
        sa.Column('status', sa.String, nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('processed_by', sa.String),
        sa.Column('processed_at', sa.DateTime),
        sa.Column('resolution', sa.String),
        sa.Column('note', sa.String),
        sa.Column('target_deleted', sa.Boolean, nullable=False, server_default=sa.false()),
        sqlite_autoincrement=True,
    )
    op.create_index('ix_reports_status', 'reports', ['status'])
    op.create_index('ix_reports_reporter_created', 'reports', ['reporter_id', 'created_at'])
    op.create_index('ix_reports_target', 'reports', ['target_type', 'target_id'])
    op.create_table(
        'moderation_audit',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('actor_id', sa.String, nullable=False),
        sa.Column('target_type', sa.String, nullable=False),
        sa.Column('target_id', sa.Integer, nullable=False),
        sa.Column('report_id', sa.Integer),
        sa.Column('action', sa.String, nullable=False),
        sa.Column('reason', sa.String, nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False),
    )
    op.create_table(
        'match_evaluations',
        sa.Column('mode', sa.String, primary_key=True),
        sa.Column('summary_json', sa.String, nullable=False),
    )


def downgrade():
    raise RuntimeError('请使用迁移前的备份恢复业务库')
