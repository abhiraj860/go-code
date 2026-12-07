# composite
from abc import ABC, abstractmethod

class Node(ABC):
    @abstractmethod
    def size(self):...
    
class File(Node):
    def __init__(self, size):
        self._size = size
        
    def size(self):
        return self._size
    
class Directory(Node):
    def __init__(self):
        self._children:dict[str, Node] = {}
        
    def add(self, name, node):
        self._children[name] = node

    def remove(self, name):
        self._children.pop(name, None)
        
    def size(self):
        return sum([v.size() for v in self._children.values()])
    
root = Directory()
docs = Directory()
docs.add("File1", File(10))
docs.add("File2", File(20))
root.add("docs", docs)
root.add("File3", File(5))
print("total:", root.size())
