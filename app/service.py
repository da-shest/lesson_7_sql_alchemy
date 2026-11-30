from .exceptions import UserNotFoundException, NotEnoughBalanceException

class OrderService:
    def __init__(self,session,user_repo,order_repo):
        self.session = session
        self.user_repo = user_repo
        self.order_repo = order_repo

    def create_order(self,user_id,amount):
        with self.session.begin():
            if amount <= 0:
                raise ValueError("Сумма не может быть отрицательной")
            user = self.user_repo.get_by_id(user_id)
            if user is None:
                raise UserNotFoundException(user_id)
            if user.balance < amount:
                raise NotEnoughBalanceException(user.id)
            user.balance -= amount
            return self.order_repo.create(user_id=user.id,amount=amount,status="pending")
