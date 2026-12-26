"""Case-insensitive title matching for SQLite with Cyrillic text."""

from django.db.models.lookups import IContains


# Django's Combinable deliberately rejects Python bitwise operators on lookups.
class UnicodeIContains(IContains):  # pylint: disable=abstract-method
    """Apply Python's Unicode case folding to both sides of SQLite LIKE."""

    def as_sqlite(self, compiler, connection):
        """Reuse Django's parameter handling and literal wildcard escaping."""
        left, left_params = self.process_lhs(compiler, connection)
        right, right_params = self.process_rhs(compiler, connection)
        pattern = self.get_rhs_op(connection, f"CASEFOLD({right})")
        return f"CASEFOLD({left}) {pattern}", (*left_params, *right_params)


def register_sqlite_casefold(connection, **kwargs):
    """Provide CASEFOLD to ORM queries on every SQLite connection."""
    if connection.vendor == "sqlite":
        connection.connection.create_function("CASEFOLD", 1, str.casefold, deterministic=True)
