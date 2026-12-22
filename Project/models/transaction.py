class Transaction:
    def __init__(self, transaction_id, account_number, transaction_type,
                 amount, date, description=""):
        self.transaction_id = transaction_id
        self.account_number = str(account_number)
        self.transaction_type = transaction_type
        self.amount = amount
        self.date = date
        self.description = description

    def display(self):
        print(self)

    def __str__(self):
        return (
            f"Transaction ID: {self.transaction_id}\n"
            f"Account Number: {self.account_number}\n"
            f"Type: {self.transaction_type}\n"
            f"Amount: {self.amount}\n"
            f"Date: {self.date}\n"
            f"Description: {self.description}"
        )
