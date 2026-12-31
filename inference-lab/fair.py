import time
from statistics import median
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

name = "Qwen/Qwen3-0.6B"

tokenizer = AutoTokenizer.from_pretrained(name)
model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16)
stop_ids = model.generation_config.eos_token_id
inputs = tokenizer("The capital of France is", return_tensors="pt")

def my_loop():
    ids = inputs.input_ids
    for step in range(30):
        with torch.no_grad():
            logits = model(ids, use_cache=False).logits
        next_id = logits[0, -1].argmax().item()
        if next_id in stop_ids:
            break
        ids = torch.cat([ids, torch.tensor([[next_id]])], dim=1)
    return ids

def no_memory():
    return model.generate(**inputs, max_new_tokens=30, do_sample=False, use_cache=False)

def with_memory():
    return model.generate(**inputs, max_new_tokens=30, do_sample=False, use_cache=True)

tests = [my_loop, no_memory, with_memory]
times = {test.__name__: [] for test in tests}
results = {}

with_memory()
for round_number in range(3):
    for test in tests:
        # Run the test and save its time
        start = time.time()
        results[test.__name__] = test()
        seconds = time.time() - start
        times[test.__name__].append(seconds)
        print(f"Round {round_number + 1} {test.__name__}: {seconds:.2f}s")

    # Move the first test to the end, so the order changes
    tests = tests[1:] + tests[:1]

print("\nMiddle times:")
for test_name, values in times.items():
    print(f"{test_name}: {median(values):.2f}s")
    
print("\nNo memory:  ", tokenizer.decode(results["no_memory"][0]))
print("With memory:", tokenizer.decode(results["with_memory"][0]))
