from decimal import Decimal
import pytest
from sqlalchemy import select

from app.database import SessionLocal
from app.models import Order, User
from app.repository import OrderRepository, UserRepository
from app.service import OrderService  # твой use case / сервис создания заказа


def test_create_order_rolls_back_on_injected_failure(monkeypatch):
    # 1. Подготавливаем исходное состояние: пользователь с балансом 100.00
    initial_balance = Decimal("100.00")
    order_amount = Decimal("40.00")
    email = "atomic_test@example.com"

    with SessionLocal() as setup_session:
        with setup_session.begin():
            user = User(email=email, balance=initial_balance)
            setup_session.add(user)
            setup_session.flush()
            user_id = user.id

    # 2. Внедряем намеренную ошибку перед/во время добавления заказа
    def failing_add(self, order):
        raise RuntimeError("Намеренный сбой при добавлении заказа")

    monkeypatch.setattr(OrderRepository, "create", failing_add)

    # 3. Запускаем use case в одной сессии и ожидаем исключение
    with pytest.raises(RuntimeError, match="Намеренный сбой"):
        with SessionLocal() as work_session:
            user_repo = UserRepository(work_session)
            order_repo = OrderRepository(work_session)
            service = OrderService(
                session=work_session,
                user_repo=user_repo,
                order_repo=order_repo,
            )
            service.create_order(user_id=user_id, amount=order_amount)

    # 4. Открываем НОВУЮ сессию и проверяем откат обоих изменений в БД
    with SessionLocal() as check_session:
        refreshed_user = check_session.scalars(
            select(User).where(User.id == user_id)
        ).one()
        orders = check_session.scalars(
            select(Order).where(Order.user_id == user_id)
        ).all()

        assert refreshed_user.balance == initial_balance
        assert orders == []