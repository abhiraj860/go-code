class Inventory:
    def reserve(self, item):
        print("Reserved for ", item)
        
class Payment:
    def pay(self, item):
        print("Paid for ", item)
        
class Ship:
    def ship(self, item):
        print("Ship for ", item)
        
class OrderFacade:
    def __init__(self):
        self.inventory = Inventory()
        self.payment = Payment()
        self.ship = Ship()
        
    def order(self, item):
        self.inventory.reserve(item)
        self.payment.pay(item)
        self.ship.ship(item)        

OrderFacade().order("Book")