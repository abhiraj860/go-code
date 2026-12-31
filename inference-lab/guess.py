import torch
from transformers import AutoModelForCausalLM, AutoTokenizer    

name = "Qwen/Qwen3-0.6B"

tokenizer = AutoTokenizer.from_pretrained(name)

model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16)

inputs = tokenizer("The capital of France is", return_tensors="pt")

with torch.no_grad():
    logits = model(**inputs).logits
    
print("Shape:", logits.shape)

last = logits[0, -1].float()
probs = torch.softmax(last, dim=-1)
top = torch.topk(probs, 5)

for p, i in zip(top.values, top.indices):
    print(f"{p.item():.1%}", repr(tokenizer.decode([i.item()])))