from decimal import Decimal
from sqlalchemy import select
from app.database import SessionLocal
from app.models import Order, User

with SessionLocal() as session:
    with session.begin():
        user = User(email="test@example.com", balance=Decimal("100.00"))
        session.add(user)
        session.flush()  # получаем сгенерированный user.id

        order = Order(user_id=user.id, amount=Decimal("25.50"))
        session.add(order)

# В новой сессии проверяем, что данные реально сохранились в БД и связи работают
with SessionLocal() as session:
    saved_user = session.scalars(
        select(User).where(User.email == "test@example.com")
    ).one()
    saved_order = session.scalars(
        select(Order).where(Order.user_id == saved_user.id)
    ).one()

    assert saved_user.id is not None
    assert saved_order.user_id == saved_user.id
    assert saved_order.user.email == "test@example.com"
    assert any(o.id == saved_order.id for o in saved_user.orders)
    print("OK:", saved_user.id, saved_order.id, saved_order.amount)