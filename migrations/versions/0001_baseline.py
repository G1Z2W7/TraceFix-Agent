"""Start migration history before adding the order schema."""

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Record the baseline revision."""


def downgrade() -> None:
    """Return to an unversioned database."""
