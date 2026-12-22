"""Validated JSON persistence with staged, rollback-capable writes."""
import json
import os
import tempfile
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from models.customer import Customer
from models.savings_account import SavingsAccount
from models.current_account import CurrentAccount
from models.transaction import Transaction


class data_manager:
    def __init__(self, bank, transaction_manager):
        self.bank = bank
        self.transaction_manager = transaction_manager
        self.base_dir = Path(__file__).resolve().parent.parent
        self.accounts_file = self.base_dir / "data" / "accounts.json"
        self.transactions_file = self.base_dir / "data" / "transactions.json"
        self.deletion_history_file = self.base_dir / "data" / "deletion_history.json"
        self.deletion_history = []
        self.accounts_file.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _read_array(path):
        if not path.exists():
            return []
        try:
            with path.open("r", encoding="utf-8") as stream:
                value = json.load(stream)
        except (json.JSONDecodeError, UnicodeDecodeError, OSError) as error:
            raise ValueError(f"Cannot safely load {path.name}: {error}") from error
        if not isinstance(value, list):
            raise ValueError(f"{path.name} must contain a JSON array.")
        return value

    def DataManager_load_data(self):
        # Parse and validate both datasets completely before mutating live objects.
        account_data = self._read_array(self.accounts_file)
        transaction_data = self._read_array(self.transactions_file)
        deletion_data = self._read_array(self.deletion_history_file)
        for record in deletion_data:
            if not isinstance(record, dict) or not record.get("account_number") or not record.get("closed_at"):
                raise ValueError("Invalid account deletion history record.")
        accounts, numbers = [], set()
        for item in account_data:
            if not isinstance(item, dict): raise ValueError("Invalid account record.")
            number = str(item["account_number"])
            if not number or number in numbers: raise ValueError("Duplicate or empty account number in JSON.")
            numbers.add(number)
            customer_data = item["customer"]
            customer = Customer(customer_data["customer_id"], customer_data["name"],
                                customer_data["phone"], customer_data["address"])
            kind = str(item.get("account_type", "Savings")).lower()
            if kind == "current":
                account = CurrentAccount(number, customer, item.get("balance", 0))
            elif kind == "savings":
                account = SavingsAccount(number, customer, item.get("balance", 0),
                                          item.get("interest_rate", "0.00"))
            else:
                raise ValueError(f"Unsupported account type: {kind}")
            if item.get("is_closed", False):
                account.restore_closed_status(True)
            accounts.append(account)

        transactions, ids = [], set()
        for item in transaction_data:
            if not isinstance(item, dict): raise ValueError("Invalid transaction record.")
            tid = str(item["transaction_id"])
            if tid in ids: raise ValueError("Duplicate transaction ID in JSON.")
            ids.add(tid)
            try:
                amount = Decimal(str(item["amount"]))
            except (InvalidOperation, TypeError, ValueError) as error:
                raise ValueError("Invalid transaction amount in JSON.") from error
            if not amount.is_finite() or amount <= 0:
                raise ValueError("Invalid transaction amount in JSON.")
            if not isinstance(item.get("date"), str) or not isinstance(item.get("transaction_type"), str):
                raise ValueError("Invalid transaction metadata in JSON.")
            transactions.append(Transaction(item["transaction_id"], item["account_number"],
                                            item["transaction_type"], amount,
                                            item["date"], item.get("description", "")))

        # Commit only after all records passed validation.
        for account in accounts:
            if not self.bank.add_account(account): raise ValueError("Duplicate account number.")
        self.transaction_manager.transactions = transactions
        self.deletion_history = deletion_data
        numeric_ids = [int(t.transaction_id) for t in transactions
                       if str(t.transaction_id).isdigit()]
        self.transaction_manager.transaction_id = max(numeric_ids, default=0) + 1
        print(f"Loaded {len(accounts)} account(s) and {len(transactions)} transaction(s).")

    @staticmethod
    def _atomic_write(path, payload):
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(payload, stream, indent=4, ensure_ascii=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        except Exception:
            try: os.unlink(temporary)
            except FileNotFoundError: pass
            raise

    def DataManager_save_data(self):
        accounts_data = []
        for account in self.bank.get_all_accounts():
            item = {"account_number": account.account_number, "balance": str(account.balance),
                    "account_type": account.account_type, "is_closed": account.is_closed,
                    "customer": {"customer_id": account.customer.customer_id,
                                 "name": account.customer.name, "phone": account.customer.phone,
                                 "address": account.customer.address}}
            if account.account_type == "Savings": item["interest_rate"] = str(account.interest_rate)
            accounts_data.append(item)
        transactions_data = [{"transaction_id": t.transaction_id,
                              "account_number": t.account_number,
                              "transaction_type": t.transaction_type,
                              "amount": str(t.amount), "date": t.date,
                              "description": t.description}
                             for t in self.transaction_manager.transactions]

        # Stage both documents before replacing either; retain backups for rollback.
        paths = (self.accounts_file, self.transactions_file, self.deletion_history_file)
        payloads = (accounts_data, transactions_data, self.deletion_history)
        originals = {path: path.read_bytes() if path.exists() else None for path in paths}
        staged = []
        try:
            for path, payload in zip(paths, payloads):
                path.parent.mkdir(parents=True, exist_ok=True)
                fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump(payload, stream, indent=4, ensure_ascii=False)
                    stream.flush(); os.fsync(stream.fileno())
                staged.append((path, tmp))
            replaced = []
            try:
                for path, tmp in staged:
                    os.replace(tmp, path); replaced.append(path)
            except Exception:
                for path in replaced:
                    old = originals[path]
                    if old is None: path.unlink(missing_ok=True)
                    else:
                        fd, tmp = tempfile.mkstemp(prefix=path.name + ".restore.", dir=path.parent)
                        with os.fdopen(fd, "wb") as stream: stream.write(old)
                        os.replace(tmp, path)
                raise
        finally:
            for _, tmp in staged:
                try: os.unlink(tmp)
                except FileNotFoundError: pass
        print("Account, transaction, and deletion history data saved successfully.")
