# chain_of_responsibility
from abc import ABC, abstractmethod

class Handle(ABC):
    def __init__(self):
        self.next = None

    def set_next(self, handler):
        self.next = handler
        return handler
    
    @abstractmethod
    def handle(self):...
    
    def pass_on(self, amount):
        if self.next:
            self.next.handle(amount)
        elif amount > 0:
            print(f"{amount} cannot be handled")
    
class NoteHandler(Handle):
    def __init__(self, note):
        self.note = note
        super().__init__()
        
    def handle(self, amount):
        count, remain = divmod(amount, self.note)
        if count:
            print(f"{self.note} X {count}")
        self.pass_on(remain)
            
h = NoteHandler(500)
h.set_next(NoteHandler(200)).set_next(NoteHandler(100))
h.handle(1800)