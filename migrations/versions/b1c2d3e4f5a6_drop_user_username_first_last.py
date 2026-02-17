"""Drop username, first_name, last_name from users (anonymity)

Revision ID: b1c2d3e4f5a6
Revises: aa0b8bf63344
Create Date: 2026-02-17

"""
from alembic import op
import sqlalchemy as sa


revision = 'b1c2d3e4f5a6'
down_revision = 'aa0b8bf63344'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column('users', 'username')
    op.drop_column('users', 'first_name')
    op.drop_column('users', 'last_name')


def downgrade() -> None:
    op.add_column('users', sa.Column('username', sa.String(length=255), nullable=True))
    op.add_column('users', sa.Column('first_name', sa.String(length=255), nullable=True))
    op.add_column('users', sa.Column('last_name', sa.String(length=255), nullable=True))
