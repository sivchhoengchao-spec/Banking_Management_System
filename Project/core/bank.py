class Bank:
    """In-memory account registry. Closed records remain in the registry."""
    def __init__(self):
        self.__accounts = {}

    def add_account(self, account):
        number = str(account.account_number)
        if number in self.__accounts:
            return False
        self.__accounts[number] = account
        return True

    def get_all_accounts(self, include_closed=True):
        accounts = list(self.__accounts.values())
        return accounts if include_closed else [a for a in accounts if not a.is_closed]

    def find_account(self, account_number):
        return self.__accounts.get(str(account_number))

    def remove_account(self, account_number):
        # Kept for compatibility; account managers should use soft closure.
        return self.__accounts.pop(str(account_number), None) is not None
