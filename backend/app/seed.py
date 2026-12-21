import json
from pathlib import Path

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from app.database import Base, engine, SessionLocal
from app.models import Restaurant, Dish, User


DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def seed_database():

    Base.metadata.create_all(bind=engine)

    with open(
        DATA_DIR / "restaurants.json",
        encoding="utf-8-sig"
    ) as file:
        restaurants = json.load(file)

    with open(
        DATA_DIR / "dishes.json",
        encoding="utf-8-sig"
    ) as file:
        dishes = json.load(file)

    with SessionLocal.begin() as db:

        restaurant_stmt = insert(
            Restaurant.__table__
        ).on_conflict_do_nothing(
            index_elements=["id"]
        )

        db.execute(restaurant_stmt, restaurants)

        dish_stmt = insert(
            Dish.__table__
        ).on_conflict_do_nothing(
            index_elements=["id"]
        )

        db.execute(dish_stmt, dishes)

    with SessionLocal() as db:

        restaurant_count = db.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = db.scalar(
            select(func.count()).select_from(Dish)
        )

        print("Database seeding completed.")
        print(f"Restaurants: {restaurant_count}")
        print(f"Dishes: {dish_count}")


if __name__ == "__main__":
    seed_database()