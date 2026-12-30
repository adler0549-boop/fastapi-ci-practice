from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Path, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import Base, engine, get_db
from app.models import Ingredient, Recipe
from app.schemas import ErrorResponse, RecipeCreate, RecipeDetail, RecipeListItem

FRONTEND_GUIDE = """
### Руководство для фронтенда

Сервис предоставляет REST API для двух основных экранов приложения кулинарной книги:

1. **Первый экран (таблица всех рецептов)** — `GET /recipes`
   - Возвращает массив объектов с полями: `id`, `title`, `views`, `cooking_time_minutes`.
   - Сортировка выполняется на стороне сервера: сначала по убыванию `views` (популярные выше), при совпадении `views` — по возрастанию `cooking_time_minutes` (более быстрые блюда выше).
   - Используйте `id` из строки таблицы для навигации на второй экран.

2. **Второй экран (детальная страница рецепта)** — `GET /recipes/{recipe_id}`
   - Каждый успешный запрос увеличивает счётчик `views` на `1` на стороне сервера и возвращает актуальное значение `views` в ответе.
   - Возвращает `title`, `cooking_time_minutes`, `ingredients` (`id`, `name`, `amount`) и `description`.
   - При несуществующем `recipe_id` возвращает `404 Not Found`.

3. **Создание рецепта** — `POST /recipes`
   - Принимает `title`, `cooking_time_minutes`, `description` и непустой массив `ingredients`.
   - Создаёт рецепт с начальным значением `views = 0` и возвращает статус `201 Created` с созданной сущностью.
"""


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    """Создаёт таблицы при старте приложения и корректно закрывает пул соединений."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.app_title,
    version=settings.app_version,
    description=FRONTEND_GUIDE,
    lifespan=lifespan,
)


@app.get(
    "/recipes",
    response_model=list[RecipeListItem],
    status_code=status.HTTP_200_OK,
    summary="Получить список всех рецептов (первый экран)",
    description=(
        "Возвращает все рецепты для отображения в таблице на первом экране. "
        "Сортировка: сначала по убыванию количества просмотров (`views` DESC), "
        "затем по возрастанию времени приготовления (`cooking_time_minutes` ASC)."
    ),
)
async def list_recipes(
    db: AsyncSession = Depends(get_db),
) -> list[RecipeListItem]:
    """Возвращает отсортированный список рецептов для таблицы."""
    stmt = (
        select(Recipe)
        .order_by(Recipe.views.desc(), Recipe.cooking_time_minutes.asc(), Recipe.id.asc())
    )
    result = await db.execute(stmt)
    recipes = result.scalars().all()
    return [RecipeListItem.model_validate(recipe) for recipe in recipes]


@app.get(
    "/recipes/{recipe_id}",
    response_model=RecipeDetail,
    status_code=status.HTTP_200_OK,
    summary="Получить детальную информацию о рецепте (второй экран)",
    description=(
        "Возвращает полную информацию о рецепте по его `recipe_id` и увеличивает "
        "счётчик просмотров (`views`) на `1`."
    ),
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Рецепт с указанным ID не найден",
        }
    },
)
async def get_recipe_detail(
    recipe_id: int = Path(..., ge=1, description="ID рецепта", examples=[1]),
    db: AsyncSession = Depends(get_db),
) -> RecipeDetail:
    """Увеличивает счётчик просмотров и возвращает детали рецепта."""
    stmt = (
        update(Recipe)
        .where(Recipe.id == recipe_id)
        .values(views=Recipe.views + 1)
        .returning(Recipe.id)
    )
    updated_row = await db.execute(stmt)
    updated_id = updated_row.scalar_one_or_none()

    if updated_id is None:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Рецепт с указанным ID не найден",
        )

    await db.commit()

    recipe = await db.get(Recipe, recipe_id)
    if recipe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Рецепт с указанным ID не найден",
        )

    return RecipeDetail.model_validate(recipe)


@app.post(
    "/recipes",
    response_model=RecipeDetail,
    status_code=status.HTTP_201_CREATED,
    summary="Создать новый рецепт",
    description=(
        "Создаёт новый рецепт вместе со списком ингредиентов. "
        "Начальное значение просмотров (`views`) устанавливается равным `0`."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных",
        }
    },
)
async def create_recipe(
    payload: RecipeCreate,
    db: AsyncSession = Depends(get_db),
) -> RecipeDetail:
    """Создаёт рецепт и связанные ингредиенты в базе данных."""
    recipe = Recipe(
        title=payload.title,
        cooking_time_minutes=payload.cooking_time_minutes,
        description=payload.description,
        views=0,
        ingredients=[
            Ingredient(name=item.name, amount=item.amount)
            for item in payload.ingredients
        ],
    )
    db.add(recipe)
    await db.commit()
    await db.refresh(recipe)
    return RecipeDetail.model_validate(recipe)