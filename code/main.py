# Strategy
from abc import ABC, abstractmethod

class Strategy(ABC):
    @abstractmethod
    def execute(self):...
    
class Normal(Strategy):
    def execute(self, x):
        return x
    
class Surge(Strategy):
    def execute(self, x):
        return 2 * x
    
class Context:
    def __init__(self, strategy):
        self.strategy = strategy

    def run(self, num):
        return self.strategy.execute(num)
        
        
c1 = Context(Normal())
print(c1.run(100))
c1.strategy = Surge()
print(c1.run(100))