from decimal import Decimal
from models.bank_account import BankAccount


class SavingsAccount(BankAccount):
    def __init__(self, account_number, customer, balance=0, interest_rate="0.00"):
        super().__init__(account_number, customer, balance)
        self.interest_rate = Decimal(str(interest_rate))
        if not self.interest_rate.is_finite() or self.interest_rate < 0:
            raise ValueError("Interest rate cannot be negative.")

    @property
    def account_type(self):
        return "Savings"

    def calculate_interest(self):
        return self.balance * self.interest_rate
