import copy

class Product:
    def __init__(self, name):
        self.name = name
        self.tags = []
        
    def copy(self):
        return copy.deepcopy(self)
    
    
p1 = Product("Abhiraj")
p1.tags.append("X")
p2 = p1.copy()
p2.tags.append("Y")
print(p1.tags, p2.tags)
p3 = p2.copy()
p3.tags.append("Abhiraj")
print(p3.tags)