from datetime import datetime
from decimal import Decimal, InvalidOperation
from models.transaction import Transaction


class TransactionManager:
    def __init__(self, bank):
        self.bank = bank
        self.transactions = []
        self.transaction_id = 1
        # Injected by main.py after the JSON data manager is initialized.
        self.save_callback = None

    def _save(self):
        if self.save_callback is not None:
            self.save_callback()

    @staticmethod
    def _amount(value):
        try:
            amount = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Amount must be a number.")
        if not amount.is_finite() or amount <= 0 or amount.as_tuple().exponent < -2:
            raise ValueError("Amount must be greater than zero and have at most two decimal places.")
        return amount

    def _record(self, account_number, kind, amount, description):
        # Monotonic ID plus collision guard protects the persisted ledger from duplicates.
        used = {str(t.transaction_id) for t in self.transactions}
        while str(self.transaction_id) in used:
            self.transaction_id += 1
        transaction = Transaction(
            self.transaction_id, account_number, kind, amount,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"), description
        )
        self.transactions.append(transaction)
        self.transaction_id += 1
        return transaction

    def _active_account(self, account_number):
        account = self.bank.find_account(account_number)
        if account is None or account.is_closed:
            print("Active account not found!")
            return None
        return account

    def deposit(self, account_number, amount):
        account = self._active_account(account_number)
        if account is None: return False
        try:
            amount = self._amount(amount)
            account.deposit(amount)
            old_transaction_count = len(self.transactions)
            try:
                self._record(account_number, "Deposit", amount, "Money deposited")
                self._save()
            except Exception:
                account.withdraw(amount)
                del self.transactions[old_transaction_count:]
                raise
        except Exception as error:
            print(f"Deposit failed: {error}")
            return False
        print("Deposit successful and saved!")
        return True

    def withdraw(self, account_number, amount):
        account = self._active_account(account_number)
        if account is None: return False
        try:
            amount = self._amount(amount)
            account.withdraw(amount)
            old_transaction_count = len(self.transactions)
            try:
                self._record(account_number, "Withdraw", amount, "Money withdrawn")
                self._save()
            except Exception:
                account.deposit(amount)
                del self.transactions[old_transaction_count:]
                raise
        except Exception as error:
            print(f"Withdrawal failed: {error}")
            return False
        print("Withdrawal successful and saved!")
        return True

    def transfer(self, from_account, to_account, amount):
        sender = self._active_account(from_account)
        receiver = self._active_account(to_account)
        if sender is None or receiver is None: return False
        if sender is receiver:
            print("Cannot transfer to the same account.")
            return False
        try:
            amount = self._amount(amount)
            old_transaction_count = len(self.transactions)
            sender.withdraw(amount)
            receiver_credited = False
            try:
                receiver.deposit(amount)
                receiver_credited = True
                self._record(from_account, "Transfer Out", amount,
                             f"Transferred to account {to_account}")
                self._record(to_account, "Transfer In", amount,
                             f"Received from account {from_account}")
                self._save()
            except Exception:
                # Roll back both balances and every ledger row created by this transfer.
                del self.transactions[old_transaction_count:]
                if receiver_credited:
                    receiver.withdraw(amount)
                sender.deposit(amount)
                raise
        except Exception as error:
            print(f"Transfer failed; no funds were moved: {error}")
            return False
        print("Transfer successful and saved!")
        return True

    def check_balance(self, account_number):
        account = self._active_account(account_number)
        if account is None: return None
        print(f"Account Number: {account.account_number}")
        print(f"Account Type: {account.account_type}")
        print(f"Current Balance: {account.balance}")
        return account.balance

    def get_transaction_history(self, account_number):
        # Historical ledger remains accessible for closed accounts.
        if self.bank.find_account(account_number) is None:
            return None
        return [t for t in self.transactions if t.account_number == str(account_number)]
