from core.bank import Bank
from core.bank_system import BankSystem
from services.account_manager import AccountManager
from services.Data_manager import data_manager
from services.transaction_manager import TransactionManager
from services.report_manager import ReportManager


def main():
    bank = Bank()
    transaction_manager = TransactionManager(bank)
    account_manager = AccountManager(bank)
    report_manager = ReportManager(bank, transaction_manager)
    storage = data_manager(bank, transaction_manager)
    loaded_safely = False
    try:
        storage.DataManager_load_data()
        loaded_safely = True
        # Persist every successful create/edit/close/deposit/withdraw/transfer.
        account_manager.deletion_history = storage.deletion_history
        account_manager.save_callback = storage.DataManager_save_data
        transaction_manager.save_callback = storage.DataManager_save_data
        BankSystem(account_manager, transaction_manager, report_manager, storage).run()
    except (ValueError, OSError) as error:
        print(f"Bank data error: {error}")
    except KeyboardInterrupt:
        print("\\nProgram interrupted.")
    finally:
        if loaded_safely:
            try:
                storage.DataManager_save_data()
            except OSError as error:
                print(f"CRITICAL: Could not save bank data: {error}")
        else:
            print("Data was not saved because loading did not complete safely.")


if __name__ == "__main__":
    main()
