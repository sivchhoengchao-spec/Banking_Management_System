class ReportManager:
    def __init__(self, bank, transaction_manager):
        self.bank = bank
        self.transaction_manager = transaction_manager

    def view_transaction_history(self, account_number):
        transactions = self.transaction_manager.get_transaction_history(account_number)
        if transactions is None:
            print("Account not found.")
            return
        if not transactions:
            print("No transactions found for this account.")
            return
        for transaction in transactions:
            print("-" * 35)
            transaction.display()

    def sort_by_name(self):
        return sorted(self.bank.get_all_accounts(include_closed=False),
                      key=lambda account: account.customer.name.lower())

    def sort_by_balance(self, descending=False):
        return sorted(self.bank.get_all_accounts(include_closed=False),
                      key=lambda account: account.balance, reverse=descending)

    def display_sorted_accounts(self, accounts):
        if not accounts:
            print("No accounts found.")
            return
        print("-" * 105)
        print(f"{'Account Number':<16}{'Customer Name':<22}{'Phone':<16}"
        f"{'Account Type':<16}{'Balance':>18}")
        print("-" * 105)
        for account in accounts:
             print(f"{account.account_number:<16}{account.customer.name:<22}"
                    f"{account.customer.phone:<16}{account.account_type:<16}"
                    f"{account.balance:>18,.2f}")
        print("-" * 105)

