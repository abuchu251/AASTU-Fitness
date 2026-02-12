"""add event_category and ranking fields

Revision ID: 007
Revises: 006
Create Date: 2024-12-17 20:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '007'
down_revision = '006'
branch_labels = None
depends_on = None


def upgrade():
    # Add event_category column to events table
    op.add_column('events', sa.Column('event_category', sa.String(length=20), server_default='challenge', nullable=True))
    op.create_index(op.f('ix_events_event_category'), 'events', ['event_category'], unique=False)
    
    # Add ranking fields to event_participants table
    op.add_column('event_participants', sa.Column('position', sa.Integer(), nullable=True))
    op.add_column('event_participants', sa.Column('points', sa.Integer(), nullable=True))
    op.add_column('event_participants', sa.Column('ranked_at', sa.DateTime(timezone=True), nullable=True))


def downgrade():
    # Remove ranking fields from event_participants table
    op.drop_column('event_participants', 'ranked_at')
    op.drop_column('event_participants', 'points')
    op.drop_column('event_participants', 'position')
    
    # Remove event_category from events table
    op.drop_index(op.f('ix_events_event_category'), table_name='events')
    op.drop_column('events', 'event_category')

