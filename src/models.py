# models.py

class Product:
    def __init__(self, product_id, name, serial_number, category, quantity, buy_price, sell_price, reorder_level):
        self.product_id = product_id
        self.name = name
        self.serial_number = serial_number    # شماره سریال یا پارت‌نامبر تجهیزات مخابراتی
        self.category = category
        self.quantity = quantity
        self.buy_price = buy_price
        self.sell_price = sell_price
        self.reorder_level = reorder_level

    def is_low_stock(self):
        return self.quantity <= self.reorder_level

    def calculate_value(self):
        return self.quantity * self.buy_price