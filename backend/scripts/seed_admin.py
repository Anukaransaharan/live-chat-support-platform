import asyncio

from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.core.security import hash_password
from app.models.user import User, UserRole


async def seed_admin():

    async with AsyncSessionLocal() as db:

        # Check if an admin already exists
        result = await db.execute(
            select(User).where(User.role == UserRole.ADMIN).limit(1)
        )

        existing_admin = result.scalar_one_or_none()

        if existing_admin:
            print("Admin already exists. Skipping.")
            return

        # Hash admin password
        password_hash = await run_in_threadpool(
            hash_password,
            settings.ADMIN_PASSWORD
        )

        # Create admin
        admin = User(
            name=settings.ADMIN_NAME,
            email=settings.ADMIN_EMAIL.strip().lower(),
            password_hash=password_hash,
            role=UserRole.ADMIN,
            is_active=True,
            all_inbox_access=True
        )

        db.add(admin)

        await db.commit()

        print("Admin created successfully.")


async def main():

    try:
        await seed_admin()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())