import torch

words = ["red", "cat", "it"]

# First number = animal, second number = colour
Q = torch.tensor([[0.0, 1.0],   
                  [1.0, 0.0],   
                  [2.0, 0.0]]) 

K = torch.tensor([[0.0, 1.0],    
                  [1.0, 0.0],    
                  [0.0, 0.0]]) 

V = torch.tensor([[0.0, 10.0],   
                  [10.0, 0.0],   
                  [0.0, 0.0]])  

scores = Q @ K.T
scores = scores / 2 ** 0.5
allowed = torch.tril(torch.ones(3, 3)).bool()
scores = scores.masked_fill(~allowed, float("-inf"))    
weights = torch.softmax(scores, dim=-1)
output = weights @ V

for i, word in enumerate(words):
    print(f"\n{word} looks at:")
    for j, other in enumerate(words):
        print(f"   {other}: {weights[i, j].item():.0%}")
    print("   collects:", [round(x, 1) for x in output[i].tolist()])
