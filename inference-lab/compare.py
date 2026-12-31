import time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

name = "Qwen/Qwen3-0.6B"
tokenizer = AutoTokenizer.from_pretrained(name)
model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16)
stop_ids = model.generation_config.eos_token_id
inputs = tokenizer("The capital of France is", return_tensors="pt")

def my_generate(ids, count):
    for step in range(count):
        with torch.no_grad():
            logits = model(ids, use_cache=False).logits
        next_id = logits[0, -1].argmax().item()
        if next_id in stop_ids:
            break
        ids = torch.cat([ids, torch.tensor([[next_id]])], dim=1)
    return ids


def library_generate(use_cache):
    return model.generate(**inputs, max_new_tokens=30, do_sample=False, use_cache=use_cache)
    
start = time.time()
mine = my_generate(inputs.input_ids, 30)
print(f"My loop:              {time.time() - start:.2f}s")

start = time.time()
slow = library_generate(False)
print(f"Library, no memory:   {time.time() - start:.2f}s")

start = time.time()
fast = library_generate(True)
print(f"Library, with memory: {time.time() - start:.2f}s")

print("Same as no memory:  ", torch.equal(mine, slow))
print("Same as with memory:", torch.equal(mine, fast))