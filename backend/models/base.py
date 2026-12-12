from sqlalchemy import inspect
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    def to_dict(self) -> dict:
        """Safely serialize loaded column values without triggering deferred lazy-loads."""
        state = inspect(self)
        return {
            c.key: getattr(self, c.key)
            for c in state.mapper.column_attrs
            if not (c.deferred and c.key in state.unloaded)
        }
