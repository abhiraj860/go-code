import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

name = "Qwen/Qwen3-0.6B"
tokenizer = AutoTokenizer.from_pretrained(name)
model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.bfloat16)


config = model.config
print("Layers:", config.num_hidden_layers)
print("Numbers per token:", config.hidden_size)
print("Tokens it knows:", config.vocab_size)

total = sum(piece.numel() for piece in model.parameters())
print(f"Total weights: {total:,}")

print("\nPieces of the model:")
for piece_name, piece in model.named_parameters():
    if "layers." not in piece_name or "layers.0." in piece_name:
        print(piece_name, list(piece.shape))

ids = tokenizer("The capital of France is", return_tensors="pt").input_ids
with torch.no_grad():
    vectors = model.get_input_embeddings()(ids)
    
print("\nAfter embedding:", list(vectors.shape))
print("Start of 'The':", vectors[0, 0, :5].tolist())