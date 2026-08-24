from app.db.database import Base, engine
from app.db.models import ModelProviderConfig


def init_database():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_database()
    print("Database initialized successfully.")
