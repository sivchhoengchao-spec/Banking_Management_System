class BankSystem:
    def __init__(self, account_manager, transaction_manager,
                 report_manager, data_manager):
        self.account_manager = account_manager
        self.transaction_manager = transaction_manager
        self.report_manager = report_manager
        self.data_manager = data_manager
        self.running = True

    def show_menu(self):
        print("\n\n\n===== BANK MANAGEMENT SYSTEM =====")
        print("1. Create Account")
        print("2. Display All Accounts")
        print("3. Search Account")
        print("4. Update Customer Information")
        print("5. Close Account")
        print("6. Deposit")
        print("7. Withdraw")
        print("8. Transfer")
        print("9. Check Balance")
        print("10. Transaction History")
        print("11. Sort by Name")
        print("12. Sort by Balance")
        print("0. Exit")

    def _close_account_flow(self):
        """Guide the customer through confirmation and clearing the balance."""
        number = input("Enter account number: ").strip()
        account = self.account_manager.bank.find_account(number)
        if account is None:
            print("Account not found!")
            return False
        if account.is_closed:
            print("Account is already closed.")
            return False

        confirmation = input(
            f"Are you sure you want to close account {number}? (yes/no): "
        ).strip().lower()
        if confirmation not in ("yes", "y"):
            print("Account closure cancelled. No changes were made.")
            return False

        # A non-zero balance must be withdrawn or transferred before closure.
        while account.balance > 0:
            print(f"\nAccount balance: {account.balance}")
            print("This account still has money. It cannot be closed yet.")
            print("1. Withdraw money")
            print("2. Transfer money to another account")
            print("3. Cancel account closure")
            action = input("Choose an option (1/2/3): ").strip()

            if action == "1":
                amount = input("Amount to withdraw: ").strip()
                if self.transaction_manager.withdraw(number, amount):
                    print("Withdrawal completed and saved.")
            elif action == "2":
                receiver = input("Destination account number: ").strip()
                amount = input("Amount to transfer: ").strip()
                if self.transaction_manager.transfer(number, receiver, amount):
                    print("Transfer completed and saved.")
            elif action == "3":
                print("Account closure cancelled. The account remains active.")
                return False
            else:
                print("Invalid option. Please choose 1, 2, or 3.")

            # Failed or partial operations leave the account active and return
            # to this menu, allowing a retry or cancellation.

        final_confirmation = input(
            f"Balance is zero. Confirm closing account {number}? (yes/no): "
        ).strip().lower()
        if final_confirmation not in ("yes", "y"):
            print("Account closure cancelled. The account remains active.")
            return False

        return self.account_manager.delete_account(number, confirmed=True)

    def handle_user_choice(self, choice):
        if choice == "1":
            name = input("\nEnter Name: ").strip()
            phone = input("Enter Phone Number: ").strip()
            address = input("Enter Address: ").strip()
            print("\\nChoose Account Type:")
            print("1. Savings Account")
            print("2. Current Account")
            account_choice = input("\nEnter account type (1/2): ").strip()
            account_type = {"1": "savings", "2": "current"}.get(account_choice)
            if account_type is None:
                print("Invalid account type. Account was not created.")
                return
            try:
                account = self.account_manager.create_account(
                    name, phone, address, account_type
                )
                if account:
                    print(f"{account.account_type} Account created successfully!")
                    print("Account Number:", account.account_number)
            except ValueError as error:
                print("Could not create account:", error)

        elif choice == "2":
            self.account_manager.display_all_accounts()
        elif choice == "3":
            self.account_manager.search_by_account_number(
                input("Enter account number: ").strip()
            )
        elif choice == "4":
            number = input("Enter account number: ").strip()
            if self.account_manager.bank.find_account(number) is None:
                print("Account not found!")
                return
            account = self.account_manager.bank.find_account(number)
            print("Leave a field blank to keep its current value.")
            print(f"Current name: {account.customer.name}")
            name = input("Enter new name: ").strip()
            print(f"Current phone: {account.customer.phone}")
            phone = input("Enter new phone (9-10 digits): ").strip()
            print(f"Current address: {account.customer.address}")
            address = input("Enter new address: ").strip()
            self.account_manager.update_customer_info(number, name, phone, address)
        elif choice == "5":
            self._close_account_flow()
        elif choice == "6":
            number = input("Account number: ").strip()
            amount = input("Amount: ").strip()
            self.transaction_manager.deposit(number, amount)
        elif choice == "7":
            number = input("Account number: ").strip()
            amount = input("Amount: ").strip()
            self.transaction_manager.withdraw(number, amount)
        elif choice == "8":
            sender = input("From account: ").strip()
            receiver = input("To account: ").strip()
            amount = input("Amount: ").strip()
            self.transaction_manager.transfer(sender, receiver, amount)
        elif choice == "9":
            self.transaction_manager.check_balance(
                input("Account number: ").strip()
            )
        elif choice == "10":
            self.report_manager.view_transaction_history(
                input("Account number: ").strip()
            )
        elif choice == "11":
            self.report_manager.display_sorted_accounts(
                self.report_manager.sort_by_name()
            )
        elif choice == "12":
            self.report_manager.display_sorted_accounts(
                self.report_manager.sort_by_balance(descending=True)
            )
        elif choice == "0":
            self.running = False
            print("Thank you for using our Bank System!")
        else:
            print("Invalid choice! Please try again.")

    def run(self):
        while self.running:
            self.show_menu()
            try:
                self.handle_user_choice(input("Choose operation: ").strip())
            except (ValueError, TypeError) as error:
                print(f"Invalid input: {error}")
            except (EOFError, KeyboardInterrupt):
                print("\nInput interrupted. Saving before exit...")
                self.running = False
