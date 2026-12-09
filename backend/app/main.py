import uvicorn
from fastapi import FastAPI
from config import settings
from contextlib import asynccontextmanager

from models import db_helper, Base, Recipe, User
from api import router as api_router

from fastapi_pagination import add_pagination
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, update
from authentication.user_manager import ensure_deleted_user


@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup
    async with db_helper.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with db_helper.session_factory() as session:
        deleted_user = await ensure_deleted_user(session)
        recipes_result = await session.execute(select(Recipe))
        users_result = await session.execute(select(User.id))
        existing_user_ids = {row[0] for row in users_result.all()}

        orphan_ids = [
            recipe.id
            for recipe in recipes_result.scalars().all()
            if recipe.author_id not in existing_user_ids
        ]
        if orphan_ids:
            await session.execute(
                update(Recipe)
                .where(Recipe.id.in_(orphan_ids))
                .values(author_id=deleted_user.id)
            )
            await session.commit()

    yield
    # shutdown
    await db_helper.dispose()


main_app = FastAPI(
    lifespan=lifespan,
)

main_app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.app.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

main_app.include_router(
    api_router,
)

# Add pagination support
add_pagination(main_app)


if __name__ == "__main__":
    uvicorn.run(
        "main:main_app",
        host=settings.run.host,
        port=settings.run.port,
        reload=settings.run.reload,
    )
