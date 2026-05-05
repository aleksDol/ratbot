"""Сервис расчёта базовых нутриентов."""


class NutritionService:
    """Класс содержит методы расчёта BMR и КБЖУ."""

    def calculate_bmr(self, weight: int, height: int, age: int, gender: str) -> float:
        """Метод рассчитывает базовый метаболизм по формуле Миффлина-Сан Жеора."""
        base = 10 * weight + 6.25 * height - 5 * age
        if gender == "male":
            return base + 5
        return base - 161

    def calculate_daily_calories(self, bmr: float, goal: str) -> int:
        """Метод рассчитывает дневную норму калорий в зависимости от цели пользователя."""
        multipliers = {
            "lose": 0.85,
            "gain": 1.15,
            "maintain": 1.0,
            "tasty": 1.0,
        }
        return int(round(bmr * multipliers.get(goal, 1.0)))
