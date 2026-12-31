import torch
import transformers

print("PyTorch", torch.__version__)
print("Transformers", transformers.__version__)

a = torch.tensor([1, 2, 3])
print([a * 2])