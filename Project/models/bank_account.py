from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation


class BankAccount(ABC):
    """Abstract parent class for all account types."""

    def __init__(self, account_number, customer, balance=0):
        self.__account_number = str(account_number)
        self.__customer = customer
        self.__balance = self._to_amount_or_zero(balance)
        self.__is_closed = False

    @staticmethod
    def _to_amount(amount):
        try:
            value = Decimal(str(amount))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Amount must be a number.")
        if not value.is_finite() or value <= 0:
            raise ValueError("Amount must be greater than zero.")
        return value

    @staticmethod
    def _to_amount_or_zero(amount):
        try:
            value = Decimal(str(amount))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Balance must be a number.")
        if not value.is_finite() or value < 0:
            raise ValueError("Balance cannot be negative.")
        return value

    @property
    def account_number(self):
        return self.__account_number

    @property
    def customer(self):
        return self.__customer

    @property
    def balance(self):
        return self.__balance

    def deposit(self, amount):
        self.__balance += self._to_amount(amount)
        return self.__balance

    def withdraw(self, amount):
        amount = self._to_amount(amount)
        if amount > self.__balance:
            raise ValueError("Insufficient funds.")
        self.__balance -= amount
        return self.__balance

    @property
    def is_closed(self):
        return self.__is_closed

    def close(self):
        if self.__balance != 0:
            raise ValueError("An account can only be closed when its balance is zero.")
        self.__is_closed = True

    def restore_closed_status(self, value):
        self.__is_closed = bool(value)

    def check_balance(self):
        return self.__balance

    @property
    @abstractmethod
    def account_type(self):
        """Return the account type."""
        raise NotImplementedError

    @abstractmethod
    def calculate_interest(self):
        """Calculate interest according to the account type."""
        raise NotImplementedError
