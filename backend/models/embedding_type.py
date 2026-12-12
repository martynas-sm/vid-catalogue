import json

from pgvector.sqlalchemy import Vector
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator


class EmbeddingVector(TypeDecorator):
    """Cross-dialect vector column storing pgvector Vector(dim) on Postgres and JSON Text on SQLite."""

    impl = Text
    cache_ok = True
    comparator_factory = Vector.comparator_factory

    def __init__(self, dim: int = 768):
        super().__init__()
        self.dim = dim

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(Vector(self.dim))
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        floats = [float(x) for x in value]
        if dialect.name == "postgresql":
            return floats
        return json.dumps(floats)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if dialect.name == "postgresql":
            return list(value)
        return json.loads(value)
