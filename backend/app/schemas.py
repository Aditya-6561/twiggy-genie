from typing import Literal

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    field_validator,
    model_validator
)


DietType = Literal[
    "veg", "jain", "eggetarian", "nonveg"
]

CityType = Literal[
    "Bengaluru",
    "Mumbai",
    "Delhi",
    "Hyderabad",
    "Chennai",
    "Pune"
]


class ProfileBase(BaseModel):

    city: CityType
    diet: DietType

    allergens: list[str] = Field(
        default_factory=list,
        max_length=30
    )

    budget: int = Field(default=500, gt=0)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values):

        aliases = {
            "peanuts": "peanut",
            "tree nuts": "tree_nut",
            "tree_nuts": "tree_nut",
            "eggs": "egg",
            "milk": "dairy"
        }

        supported = {
            "dairy", "gluten", "soy", "peanut",
            "tree_nut", "egg", "shellfish"
        }

        normalized = []

        for value in values:
            value = value.strip().lower()
            value = aliases.get(value, value)

            if value not in supported:
                raise ValueError(
                    f"Unsupported allergen: {value}"
                )

            if value not in normalized:
                normalized.append(value)

        return normalized


class UserSignup(ProfileBase):

    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    address: str = Field(min_length=1, max_length=500)

    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def validate_coordinates(self):

        if (self.lat is None) != (self.lng is None):
            raise ValueError(
                "Latitude and longitude must be provided together"
            )

        return self


class UserLogin(BaseModel):

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(ProfileBase):

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str
    address: str | None
    lat: float | None
    lng: float | None


class EvalProfile(ProfileBase):
    pass


class TokenResponse(BaseModel):
    token: str