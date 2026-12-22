from models.bank_account import BankAccount


class CurrentAccount(BankAccount):
    @property
    def account_type(self):
        return "Current"

    def calculate_interest(self):
        return self.balance * 0
