from models.customer import Customer
from models.savings_account import SavingsAccount
from models.current_account import CurrentAccount
from datetime import datetime, timezone
import re


class AccountManager:
    def __init__(self, bank):
        self.bank = bank
        self.__account_counter = 1
        # Injected by main.py; each successful account mutation is persisted immediately.
        self.save_callback = None
        # Shared with DataManager so deletion history is persisted with every save.
        self.deletion_history = []

    def _save(self):
        if self.save_callback is not None:
            self.save_callback()

    @staticmethod
    def _normalized_customer_profile(name, phone, address):
        return (
            " ".join(str(name).split()).casefold(),
            re.sub(r"\s+", "", str(phone)),
            " ".join(str(address).split()).casefold(),
        )

    def _has_duplicate_profile(self, name, phone, address, account_type, exclude_account_number=None):
        profile = self._normalized_customer_profile(name, phone, address)
        normalized_type = str(account_type).strip().casefold()
        for existing in self.bank.get_all_accounts(include_closed=True):
            if exclude_account_number is not None and str(existing.account_number) == str(exclude_account_number):
                continue
            existing_profile = self._normalized_customer_profile(
                existing.customer.name, existing.customer.phone, existing.customer.address
            )
            if existing_profile == profile and existing.account_type.casefold() == normalized_type:
                return True
        return False

    def generate_account_number(self):
        # Derive the next number from every retained record, including closed ones.
        # This prevents reuse after restart and after account closure.
        issued = [int(a.account_number) for a in self.bank.get_all_accounts()
                  if str(a.account_number).isdigit()]
        self.__account_counter = max([self.__account_counter, *(n + 1 for n in issued)])
        number = str(self.__account_counter).zfill(9)
        self.__account_counter += 1
        return number

    def create_account(self, name, phone, address, account_type="savings"):
        account_type = str(account_type).strip().lower()
        customer = Customer("pending", name, phone, address)
        if account_type not in ("savings", "current"):
            raise ValueError("Account type must be Savings or Current.")
        if self._has_duplicate_profile(customer.name, customer.phone, customer.address, account_type):
            raise ValueError(
                "Duplicate customer profile: this customer already has an account of this type."
            )
        account_number = self.generate_account_number()
        customer = Customer("CUS" + account_number, customer.name, customer.phone, customer.address)

        if account_type == "savings":
            account = SavingsAccount(account_number, customer)
        elif account_type == "current":
            account = CurrentAccount(account_number, customer)
        else:
            raise ValueError("Account type must be Savings or Current.")

        if not self.bank.add_account(account):
            return None
        try:
            self._save()
        except Exception as error:
            self.bank.remove_account(account_number)
            print(f"Account creation was rolled back because saving failed: {error}")
            return None
        return account

    def display_all_accounts(self):
        accounts = self.bank.get_all_accounts(include_closed=False)
        if not accounts:
            print("No accounts found.")
            return
        print("-" * 105)
        print(f"{'Account Number':<18}{'Customer Name':<18}{'Phone':<15}"
              f"{'Address':<20}{'Account Type':<16}{'Balance':>18}")
        print("-" * 105)
        for account in accounts:
            print(f"{account.account_number:<18}{account.customer.name:<18}"
                  f"{account.customer.phone:<15}{account.customer.address:<20}"
                  f"{account.account_type:<16}{account.balance:>18.2f}")
        print("-" * 105)

    def search_by_account_number(self, account_number):
        account = self.bank.find_account(account_number)
        if account is None or account.is_closed:
            print("Active account not found!")
            return None
        
        print(f"Account Number: {account.account_number}")
        print(f"Account Type: {account.account_type}")
        print(f"Customer Name: {account.customer.name}")
        print(f"Phone: {account.customer.phone}")
        print(f"Address: {account.customer.address}")
        print(f"Balance: {account.balance}")
        return account

    def search_by_customer_name(self, name):
        return [a for a in self.bank.get_all_accounts(include_closed=False)
                if name.lower() in a.customer.name.lower()]

    def update_customer_info(self, account_number, name=None, phone=None, address=None):
        account = self.bank.find_account(account_number)
        if account is None or account.is_closed:
            print("Active account not found!")
            return False
        # Blank fields mean "keep the current value"; customer data cannot be
        # cleared accidentally through the CLI or a partially filled edit form.
        name = name.strip() if isinstance(name, str) else name
        phone = phone.strip() if isinstance(phone, str) else phone
        address = address.strip() if isinstance(address, str) else address
        name = name or None
        phone = phone or None
        address = address or None
        if name is None and phone is None and address is None:
            print("No changes were made. Empty fields cannot erase customer information.")
            return False

        proposed = (
            name if name is not None else account.customer.name,
            phone if phone is not None else account.customer.phone,
            address if address is not None else account.customer.address,
        )
        if self._has_duplicate_profile(*proposed, account.account_type,
                                       exclude_account_number=account.account_number):
            print("Duplicate customer profile: another account of this type already exists.")
            return False

        old_values = (account.customer.name, account.customer.phone, account.customer.address)
        try:
            account.customer.update_information(name, phone, address)
            self._save()
        except Exception as error:
            account.customer.update_information(*old_values)
            print(f"Customer update was rolled back because saving failed: {error}")
            return False
        print("Customer information updated and saved successfully.")
        return True

    def delete_account(self, account_number, confirmed=False):
        """Soft-close an account only after explicit confirmation and zero balance."""
        account = self.bank.find_account(account_number)
        if account is None:
            print("Account not found!")
            return False
        if account.is_closed:
            print("Account is already closed.")
            return False
        if not confirmed:
            print("Account closure requires customer confirmation.")
            return False
        if account.balance != 0:
            print("Account cannot be closed: withdraw or transfer the remaining balance first.")
            return False
        account.close()
        deletion_record = {
            "account_number": account.account_number,
            "customer_id": account.customer.customer_id,
            "customer_name": account.customer.name,
            "account_type": account.account_type,
            "final_balance": str(account.balance),
            "closed_at": datetime.now(timezone.utc).isoformat(),
            "status": "closed",
        }
        self.deletion_history.append(deletion_record)
        try:
            # The account record, transactions, and deletion audit are saved together.
            self._save()
        except Exception as error:
            self.deletion_history.pop()
            account.restore_closed_status(False)
            print(f"Account closure was rolled back because saving failed: {error}")
            return False
        print("Account closed successfully. Deletion history was recorded and saved.")
        return True
