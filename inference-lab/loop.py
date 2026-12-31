import time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

name = "Qwen/Qwen3-0.6B"
tokenizer = AutoTokenizer.from_pretrained(name)
model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16)
stop_ids = model.generation_config.eos_token_id
ids = tokenizer("The capital of France is", return_tensors="pt").input_ids

for step in range(30):
    start = time.time()
    with torch.no_grad():
        logits = model(ids, use_cache=False).logits
    
    next_id = logits[0, -1].argmax().item()
    if next_id in stop_ids:
        break
    
    ids = torch.cat([ids, torch.tensor([[next_id]])], dim=1)
    seconds = time.time() - start
    print(step + 1, f"{seconds:.2f}s", repr(tokenizer.decode([next_id])))
    
print(tokenizer.decode(ids[0]))