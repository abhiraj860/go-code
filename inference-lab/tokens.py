from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-0.6B")

text = "पायलेंस, वीएस कोड के लिए माइक्रोसॉफ्ट का"
ids = tokenizer.encode(text)

print("IDs: ", ids)
print("Number of tokens:", len(ids))

for i in ids: 
    print(i, repr(tokenizer.decode([i])))

