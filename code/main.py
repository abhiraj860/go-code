# State Pattern

from abc import ABC, abstractmethod

class StateX(ABC):
    @abstractmethod
    def action_a(self, ctx):...
    
    @abstractmethod
    def action_b(self, ctx):...
    
class StateA(StateX):
    def action_a(self, ctx):
        ctx.state = StateB()
        print("State A to State B")
        
    def action_b(self, ctx):
        raise Exception("Invalid State")
    
class StateB(StateX):
    def action_a(self, ctx):
        raise Exception("Invalid State")
    
    def action_b(self, ctx):
        ctx.state = StateA()
        print("State B to State A")
        
class Context:
    def __init__(self):
        self.state = StateA()
        
    def action_a(self):
        self.state.action_a(self)
        
    def action_b(self):
        self.state.action_b(self)
        
a = Context()
a.action_a()
a.action_b()
a.action_a()
a.action_b()