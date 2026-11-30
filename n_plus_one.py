from decimal import Decimal
from sqlalchemy import event, select
from sqlalchemy.orm import selectinload

from app.database import SessionLocal, engine
from app.models import Order, User


class QueryCounter:
    def __init__(self, target_engine):
        self.engine = target_engine
        self.count = 0
        self.statements: list[str] = []
        event.listen(self.engine, "before_cursor_execute", self._on_before_cursor_execute)

    def _on_before_cursor_execute(self, conn, cursor, statement, parameters, context, executemany):
        self.count += 1
        self.statements.append(statement.strip())

    def reset(self):
        self.count = 0
        self.statements.clear()

    def detach(self):
        event.remove(self.engine, "before_cursor_execute", self._on_before_cursor_execute)


def seed_users_and_orders(num_users: int = 3, orders_per_user: int = 2) -> list[int]:
    """Создаёт несколько пользователей с заказами (если ещё не созданы) и возвращает их id."""
    created_ids: list[int] = []
    with SessionLocal() as session:
        with session.begin():
            for i in range(num_users):
                email = f"n_plus_1_user_{i}@example.com"
                existing = session.scalars(select(User).where(User.email == email)).one_or_none()
                if existing is None:
                    user = User(email=email, balance=Decimal("500.00"))
                    session.add(user)
                    session.flush()
                    for j in range(orders_per_user):
                        session.add(
                            Order(
                                user_id=user.id,
                                amount=Decimal("10.00") + Decimal(j),
                                status="pending",
                            )
                        )
                    created_ids.append(user.id)
                else:
                    created_ids.append(existing.id)
    return created_ids


def run_naive_query(user_ids: list[int], counter: QueryCounter) -> list[tuple[str, list[Decimal]]]:
    counter.reset()
    results: list[tuple[str, list[Decimal]]] = []

    with SessionLocal() as session:  # свежая сессия
        stmt = select(User).where(User.id.in_(user_ids)).order_by(User.id)
        users = session.scalars(stmt).all()
        for user in users:
            amounts = [order.amount for order in user.orders]  # ленивый дозагруз на каждого user
            results.append((user.email, amounts))

    return results


def run_selectinload_query(user_ids: list[int], counter: QueryCounter) -> list[tuple[str, list[Decimal]]]:
    counter.reset()
    results: list[tuple[str, list[Decimal]]] = []

    with SessionLocal() as session:  # свежая сессия
        stmt = (
            select(User)
            .where(User.id.in_(user_ids))
            .options(selectinload(User.orders))
            .order_by(User.id)
        )
        users = session.scalars(stmt).all()
        for user in users:
            amounts = [order.amount for order in user.orders]  # уже загружено пакетным запросом
            results.append((user.email, amounts))

    return results


def main():
    user_ids = seed_users_and_orders(num_users=3, orders_per_user=2)
    counter = QueryCounter(engine)

    try:
        naive_res = run_naive_query(user_ids, counter)
        print(f"Naive query count (for {len(user_ids)} users): {counter.count}")
        for idx, sql in enumerate(counter.statements, start=1):
            print(f"  [Naive #{idx}] {sql}")

        print("-" * 60)

        batched_res = run_selectinload_query(user_ids, counter)
        print(f"selectinload query count (for {len(user_ids)} users): {counter.count}")
        for idx, sql in enumerate(counter.statements, start=1):
            print(f"  [selectinload #{idx}] {sql}")

        assert naive_res == batched_res
    finally:
        counter.detach()


if __name__ == "__main__":
    main()