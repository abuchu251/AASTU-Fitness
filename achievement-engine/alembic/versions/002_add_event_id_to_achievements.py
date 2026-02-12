"""Add event_id to achievements table

Revision ID: 002_event_id
Revises: 001_initial
Create Date: 2025-01-XX 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '002_event_id'
down_revision = '001_initial'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add event_id column to achievements table
    op.add_column('achievements', sa.Column('event_id', sa.String(255), nullable=True))
    op.create_index(op.f('ix_achievements_event_id'), 'achievements', ['event_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_achievements_event_id'), table_name='achievements')
    op.drop_column('achievements', 'event_id')








Revision ID: 002_event_id
Revises: 001_initial
Create Date: 2025-01-XX 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '002_event_id'
down_revision = '001_initial'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add event_id column to achievements table
    op.add_column('achievements', sa.Column('event_id', sa.String(255), nullable=True))
    op.create_index(op.f('ix_achievements_event_id'), 'achievements', ['event_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_achievements_event_id'), table_name='achievements')
    op.drop_column('achievements', 'event_id')






