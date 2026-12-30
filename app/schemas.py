from pydantic import BaseModel, ConfigDict, Field


class IngredientBase(BaseModel):
    """Описание ингредиента для рецепта."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=120,
        description="Название ингредиента",
        examples=["Куриное филе"],
    )
    amount: str = Field(
        ...,
        min_length=1,
        max_length=60,
        description="Количество и единица измерения",
        examples=["500 г"],
    )


class IngredientCreate(IngredientBase):
    """Схема создания ингредиента при добавлении рецепта."""


class IngredientResponse(IngredientBase):
    """Схема ингредиента в ответе API."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(
        ..., description="Уникальный идентификатор ингредиента", examples=[101]
    )


class RecipeCreate(BaseModel):
    """Тело запроса для создания нового рецепта (POST /recipes)."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Название блюда",
        examples=["Паста Карбонара"],
    )
    cooking_time_minutes: int = Field(
        ...,
        ge=1,
        le=10080,
        description="Время приготовления в минутах (от 1 до 10080)",
        examples=[25],
    )
    description: str = Field(
        ...,
        min_length=1,
        description="Пошаговое текстовое описание приготовления",
        examples=[
            (
                "???????? ???????? al dente. ???????? ?????????, "
                "???????? ?????? ? ???????? ? ???????? ? ?????."
            )
        ],
    )
    ingredients: list[IngredientCreate] = Field(
        ...,
        min_length=1,
        description="Список ингредиентов (минимум 1 элемент)",
        examples=[
            [
                {"name": "Спагетти", "amount": "200 г"},
                {"name": "Желтки", "amount": "3 шт."},
                {"name": "Сыр пекорино", "amount": "80 г"},
                {"name": "Гуанчиале", "amount": "120 г"},
            ]
        ],
    )


class RecipeListItem(BaseModel):
    """Элемент списка рецептов для первого экрана (таблицы)."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(
        ..., description="ID рецепта для перехода на детальный экран", examples=[1]
    )
    title: str = Field(..., description="Название блюда", examples=["Паста Карбонара"])
    views: int = Field(
        ...,
        ge=0,
        description="Количество просмотров детальной страницы рецепта",
        examples=[42],
    )
    cooking_time_minutes: int = Field(
        ...,
        ge=1,
        description="Время приготовления в минутах",
        examples=[25],
    )


class RecipeDetail(BaseModel):
    """Детальная информация о рецепте для второго экрана."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="Уникальный идентификатор рецепта", examples=[1])
    title: str = Field(..., description="Название блюда", examples=["Паста Карбонара"])
    cooking_time_minutes: int = Field(
        ...,
        ge=1,
        description="Время приготовления в минутах",
        examples=[25],
    )
    views: int = Field(
        ...,
        ge=0,
        description=(
            "?????????? ?????????? " "(????????????? ?? 1 ??? GET /recipes/{recipe_id})"
        ),
        examples=[43],
    )
    ingredients: list[IngredientResponse] = Field(
        ...,
        description="Список ингредиентов блюда",
    )
    description: str = Field(
        ...,
        description="Текстовое описание рецепта",
        examples=[
            (
                "???????? ???????? al dente. ???????? ?????????, "
                "???????? ?????? ? ???????? ? ???????? ? ?????."
            )
        ],
    )


class ErrorResponse(BaseModel):
    """Стандартная схема ошибки API."""

    detail: str = Field(
        ...,
        description="Описание причины ошибки",
        examples=["Рецепт с указанным ID не найден"],
    )
