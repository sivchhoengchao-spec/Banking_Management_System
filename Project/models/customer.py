import re


class Customer:
    """Customer profile with basic input validation."""
    def __init__(self, customer_id, name, phone, address):
        self.__customer_id = str(customer_id)
        self.__name = self.validate_name(name)
        self.__phone = self.validate_phone(phone)
        self.__address = self.validate_address(address)

    @staticmethod
    def validate_name(value):
        if not isinstance(value, str):
            raise ValueError("Customer name must be text.")
        value = " ".join(value.split())
        if (not 2 <= len(value) <= 100
                or not any(char.isalpha() for char in value)
                or any(not (char.isalpha() or char in " .'-") for char in value)):
            raise ValueError("Enter a valid customer name (letters and normal name punctuation only).")
        return value

    @staticmethod
    def validate_phone(value):
        if not isinstance(value, str):
            raise ValueError("Phone number must be text.")
        value = value.strip()
        # Accept digits only: Cambodian customer phone numbers must contain
        # exactly 9 or 10 digits. Do not silently strip punctuation or letters.
        if not re.fullmatch(r"[0-9]{9,10}", value):
            raise ValueError("Phone number must contain exactly 9 to 10 digits (numbers only).")
        return value

    @staticmethod
    def validate_address(value):
        if not isinstance(value, str):
            raise ValueError("Address must be text.")
        value = " ".join(value.split())
        if not value or len(value) > 250:
            raise ValueError("Address is required and must be at most 250 characters.")
        return value

    @property
    def customer_id(self): return self.__customer_id
    @property
    def name(self): return self.__name
    @property
    def phone(self): return self.__phone
    @property
    def address(self): return self.__address

    def update_information(self, name=None, phone=None, address=None):
        # Validate all supplied values before changing any field.
        new_name = self.__name if name is None else self.validate_name(name)
        new_phone = self.__phone if phone is None else self.validate_phone(phone)
        new_address = self.__address if address is None else self.validate_address(address)
        self.__name, self.__phone, self.__address = new_name, new_phone, new_address

    def display_information(self):
        return (f"Customer ID: {self.customer_id}\nName: {self.name}\n"
                f"Phone: {self.phone}\nAddress: {self.address}")
